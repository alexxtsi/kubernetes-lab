# Kubernetes Jobs and CronJobs

A Job runs Pods until a task finishes successfully, such as a database migration, backup or report. A CronJob creates Jobs on a schedule. A Deployment, by contrast, keeps Pods running all the time. [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) · [CronJobs](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)

All commands use the `work` namespace.

```bash
kubectl create namespace work --dry-run=client -o yaml | kubectl apply -f -
```

## Basic Job

`kubernetes/jobs/job.yaml`

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: myjob
spec:
  backoffLimit: 6
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: task
          image: busybox:1.37
          command: ["sh", "-c", "echo working; sleep 10; echo done"]
```

- `selector` and the matching Pod labels are generated automatically. Don't set them.
- `restartPolicy` must be `Never` or `OnFailure`.
- Finished Pods are kept, so you can read their logs.

```bash
kubectl -n work apply -f kubernetes/jobs/job.yaml
kubectl -n work get jobs
kubectl -n work get pods
kubectl -n work logs job/myjob
kubectl -n work get job myjob -o yaml | nl    # see the generated selector and labels
```

A Job's Pod template can't be changed. To change it, delete the Job and apply again.

## Failures and backoffLimit

`backoffLimit` is the number of **retries**. The default is `6`.

> [!note]
> With `restartPolicy: Never`: **1 first run + 6 retries = up to 7 Pods**, then the Job is `Failed`.

| restartPolicy | On failure | What you see |
| --- | --- | --- |
| `Never` | The Job creates a new Pod. | Several `Error` Pods, `RESTARTS` is `0`. Logs are easy to read. |
| `OnFailure` | The container restarts in the same Pod. | `RESTARTS` goes up. The Pod is terminated when the limit is reached, so logs can be lost. |

The delay between retries grows (10s, 20s, 40s and so on), so reaching the limit takes several minutes.

`kubernetes/jobs/job-fail.yaml`

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: myjob-fail
spec:
  backoffLimit: 6
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: task
          image: busybox:1.37
          command: ["sh", "-c", "echo failing; exit 1"]
```

```bash
kubectl -n work apply -f kubernetes/jobs/job-fail.yaml
watch kubectl -n work get pods
kubectl -n work describe job myjob-fail
```

## Automatic cleanup

`ttlSecondsAfterFinished` deletes the Job **and its Pods** that many seconds after it becomes `Complete` or `Failed`. Without it, a Job you create yourself stays until you delete it. [TTL after finished](https://kubernetes.io/docs/concepts/workloads/controllers/ttlafterfinished/)

`kubernetes/jobs/job-fail.yaml`

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: myjob-autoclean
spec:
  ttlSecondsAfterFinished: 180
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: task
          image: busybox:1.37
          command: ["sh", "-c", "echo done"]
```

```bash
kubectl -n work apply -f kubernetes/jobs/job-fail.yaml
watch kubectl -n work get jobs,pods
```

## Other useful fields

| Field | Meaning | Default |
| --- | --- | --- |
| `completions` | successful Pods needed | `1` |
| `parallelism` | Pods running at the same time | `1` |
| `activeDeadlineSeconds` | time limit for the whole Job; overrides `backoffLimit` | no limit |

## CronJob

`kubernetes/jobs/cronjob.yaml`

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: my-cronjob
spec:
  schedule: "*/2 * * * *"          # every 2 minutes
  timeZone: "Asia/Jerusalem"
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: Never
          containers:
            - name: task
              image: busybox:1.37
              command: ["sh", "-c", "date; echo done"]
```

Schedule format:

```text
minute  hour  day-of-month  month  day-of-week
*/2     *     *             *      *
```

| Field | Meaning | Default |
| --- | --- | --- |
| `timeZone` | time zone of the schedule | controller manager's local zone |
| `concurrencyPolicy` | `Allow`, `Forbid` (skip) or `Replace` the running Job | `Allow` |
| `successfulJobsHistoryLimit` | successful Jobs to keep | `3` |
| `failedJobsHistoryLimit` | failed Jobs to keep | `1` |
| `startingDeadlineSeconds` | how late a run may start | no deadline |
| `suspend` | pause future runs | `false` |

> [!note]
> `TIMEZONE <none>` means `timeZone` isn't set. The schedule then follows the local zone of `kube-controller-manager`, which is usually **UTC**. In December, 09:00 UTC is 11:00 in Israel.

```bash
kubectl -n work apply -f kubernetes/jobs/cronjob.yaml
kubectl -n work get cronjobs
watch kubectl -n work get jobs

# Run it now, without waiting for the schedule
kubectl -n work create job manual-run --from=cronjob/my-cronjob

# Pause and resume
kubectl -n work patch cronjob my-cronjob -p '{"spec":{"suspend":true}}'
kubectl -n work patch cronjob my-cronjob -p '{"spec":{"suspend":false}}'
```

A CronJob can occasionally run twice or miss a run, so the task should be safe to repeat.

## Real-world use

### RKE2

RKE2 installs its add-ons with Jobs. These are the `helm-install-*` Pods in `kube-system`. [RKE2 Helm integration](https://docs.rke2.io/add-ons/helm)

```bash
kubectl -n kube-system get jobs
```

### Helm hook

A chart can run a Job at a certain point of a release, for example a migration before an upgrade. [Helm chart hooks](https://helm.sh/docs/topics/charts_hooks)

`templates/migrate-job.yaml`

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: "{{ .Release.Name }}-migrate"
  annotations:
    "helm.sh/hook": pre-upgrade
    "helm.sh/hook-delete-policy": before-hook-creation,hook-succeeded
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: busybox:1.37
          command: ["sh", "-c", "echo migrating"]
```

### Argo CD hook

Argo CD can run a Job before it syncs the application. [Sync phases and hooks](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/)

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migrate
  annotations:
    argocd.argoproj.io/hook: PreSync
    argocd.argoproj.io/hook-delete-policy: HookSucceeded
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: busybox:1.37
          command: ["sh", "-c", "echo migrating"]
```

## Cleanup

```bash
kubectl -n work delete cronjob my-cronjob      # also deletes the Jobs it created
kubectl -n work delete job myjob myjob-fail myjob-autoclean --ignore-not-found
```
# 02 · Deployment Templates and Values

[Helm introduction](../README.md) · [Previous step · Chart basics](../01-chart-basics/README.md)

In step 01, Helm generated the resource names and labels. The [Deployment](../01-chart-basics/openresty-alex/templates/deployment.yaml) still runs two replicas of `openresty/openresty:centos-rpm`, even though [values.yaml](../01-chart-basics/openresty-alex/values.yaml) says one replica of NGINX.

In this step, make the Deployment read its settings from `values.yaml`. The first check is simple. Rendering with `--set replicaCount=3` should produce three replicas, while the default stays at two.

## 1. Start from step 01

Run this once in Bash when you’re ready to start. The copy keeps step 01 intact. If the destination already exists, the copy command skips it.

```bash
cd ~/projects/k8s/helm/02-deployment
test -e openresty-alex || cp -R ../01-chart-basics/openresty-alex .
helm lint ./openresty-alex
helm template app ./openresty-alex --set replicaCount=3 --show-only templates/deployment.yaml
```

Before editing, find `replicas: 2` in the output. The override has no effect yet. Keep your shell in `02-deployment/` and edit only the copy under `openresty-alex/`.

## 2. Set the OpenResty defaults

Open `openresty-alex/values.yaml`. Replace the corresponding top-level entries with the values below and add `revisionHistoryLimit`. Keep the other chart settings, including `application.reloader`, `service`, `ingress`, and `httpRoute`. Avoid duplicate keys.

```yaml
replicaCount: 2
revisionHistoryLimit: 3

image:
  repository: openresty/openresty
  tag: "centos-rpm"
  pullPolicy: IfNotPresent

podAnnotations: {}
imagePullSecrets: []

readinessProbe:
  httpGet:
    path: /index.html
    port: http
  initialDelaySeconds: 5
  periodSeconds: 15

livenessProbe:
  httpGet:
    path: /index.html
    port: http
  initialDelaySeconds: 5
  periodSeconds: 15
  timeoutSeconds: 5

resources:
  requests:
    cpu: "100m"
    memory: "200Mi"
  limits:
    cpu: "200m"
    memory: "400Mi"
```

These defaults preserve the settings in the [base Deployment](../base-application/deployment.yaml). CPU quantities of `100m` and `200m` mean 0.1 and 0.2 CPU. The image tag comes from `image.tag` because the chart’s generated `appVersion` still describes the starter image.

## 3. Connect replicas and Pod labels

In `templates/deployment.yaml`, keep the existing Deployment metadata and Reloader condition. Replace the section from the top-level `spec:` through the Pod labels with this block. Stop before the existing Pod `spec:`.

```gotemplate
spec:
  replicas: {{ .Values.replicaCount }}
  revisionHistoryLimit: {{ .Values.revisionHistoryLimit }}
  selector:
    matchLabels:
      {{- include "openresty-alex.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "openresty-alex.selectorLabels" . | nindent 8 }}
      {{- with .Values.podAnnotations }}
      annotations:
        {{- toYaml . | nindent 8 }}
      {{- end }}
```

`replicaCount` controls how many Pods run. `revisionHistoryLimit` controls how many old ReplicaSets Kubernetes retains for this Deployment. Helm tracks its own release history separately.

The [selectorLabels helper](../01-chart-basics/openresty-alex/templates/_helpers.tpl) identifies the application and release. For release `app`, both the Deployment selector and Pod labels should contain these entries.

```yaml
app.kubernetes.io/name: openresty-alex
app.kubernetes.io/instance: app
```

### Keep the Service connected

The [step 01 Service](../01-chart-basics/openresty-alex/templates/service.yaml) selects `k8s-app: openresty`. Once that label disappears, the Service loses its Pods. In the copied `templates/service.yaml`, replace only the selector under `spec`.

```gotemplate
  selector:
    {{- include "openresty-alex.selectorLabels" . | nindent 4 }}
```

> **RKE2 deployment note**  
> Changing an existing Deployment’s selector in place will fail because the selector is immutable. Use a fresh namespace such as `openresty-02` for a later cluster test. All checks in this chapter run locally.

## 4. Configure the container

In `templates/deployment.yaml`, replace the Pod `spec:` through the end of the existing `resources` block. Keep `volumeMounts` immediately after this snippet at the same indentation as `ports`. Keep the existing `volumes` block and both ConfigMap name helpers.

```gotemplate
    spec:
      {{- with .Values.imagePullSecrets }}
      imagePullSecrets:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      containers:
        - name: openresty
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: 80
              name: http
          {{- with .Values.readinessProbe }}
          readinessProbe:
            {{- toYaml . | nindent 12 }}
          {{- end }}
          {{- with .Values.livenessProbe }}
          livenessProbe:
            {{- toYaml . | nindent 12 }}
          {{- end }}
          {{- with .Values.resources }}
          resources:
            {{- toYaml . | nindent 12 }}
          {{- end }}
```

### How the template works

| Expression | Effect |
| --- | --- |
| `with .Values.imagePullSecrets` | Skips the block when the list is empty. Inside the block, `.` refers to that list. |
| `toYaml .` | Converts the current list or map into YAML. |
| `nindent 12` | Starts a new line and indents the YAML under a container field. |
| `$.Release.Name` | Accesses the release name from the root context, even inside a `with` block. |

Both probes request `/index.html` on the named port `http`. Readiness determines whether the Pod receives Service traffic. Repeated liveness failures cause Kubernetes to restart the container.

## 5. Try a values file

Create `my-values.yaml` beside the chart directory. This example adds a Pod annotation, changes the readiness delay, and raises the memory limit.

```yaml
replicaCount: 3
podAnnotations:
  example.com/environment: "lab"
readinessProbe:
  initialDelaySeconds: 10
resources:
  limits:
    memory: "512Mi"
```

```bash
helm lint ./openresty-alex --strict
helm template app ./openresty-alex --show-only templates/deployment.yaml > defaults.yaml
helm template app ./openresty-alex -f my-values.yaml --show-only templates/deployment.yaml > lab.yaml
diff -u defaults.yaml lab.yaml
```

The diff should show four changes. A `diff` exit code of 1 means the files differ, which is expected here.

| Field | Default | Lab |
| --- | --- | --- |
| Replicas | 2 | 3 |
| Pod annotation `example.com/environment` | Absent | `lab` |
| Readiness delay | 5 seconds | 10 seconds |
| Memory limit | `400Mi` | `512Mi` |

Helm merges nested maps. The readiness path remains `/index.html` and the CPU limit stays at `200m` because the overrides leave those fields alone.

## 6. Check the rendered resources

```bash
helm template app ./openresty-alex --set replicaCount=3 --show-only templates/deployment.yaml
helm template app ./openresty-alex --show-only templates/service.yaml
helm template app ./openresty-alex --set 'imagePullSecrets[0].name=registry-creds' --show-only templates/deployment.yaml
```

- [ ] The first command now renders `replicas: 3`.
- [ ] The Deployment selector, Pod labels, and Service selector agree on both application and release.
- [ ] The Pod still mounts `app-openresty-alex-html` and `app-openresty-alex-conf`.
- [ ] Only the last command adds `imagePullSecrets`. It references an existing Secret by name. Rendering creates no credentials.

**Next step** — Connect the Ingress backend to `app-openresty-alex-srv`, configure the Service port, and update the access instructions in `NOTES.txt`.

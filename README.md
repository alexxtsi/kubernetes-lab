# Kubernetes Technical Reference

Kubernetes concepts, configuration examples, operational considerations, and troubleshooting procedures. Each topic lives under `manifests/`, with its documentation beside the reference YAML files.

| Topic | Files |
| --- | --- |
| Namespace and Pods | [Namespace and Pods](manifests/pods/README.md) and the three Pod manifests linked there |
| Probes | [Liveness, readiness, and startup probes](manifests/pods/probes.md) |
| ReplicaSets | [ReplicaSet manifest](manifests/replicasets/replicaset.yaml) |
| Deployments | [Deployment guide](manifests/deployments/README.md), [initial Deployment](manifests/deployments/deployment.yaml), and [Deployment revision exercise](manifests/deployments/deployment-revision.yaml) |
| Services | [Service guide](manifests/services/README.md) and [manifest](manifests/services/service.yaml) |
| StatefulSets | [StatefulSet guide](manifests/statefulsets/README.md), [ordered manifest](manifests/statefulsets/statefulset.yaml), and [parallel manifest](manifests/statefulsets/statefulset-parallel.yaml) |
| DaemonSets | [DaemonSet guide](manifests/daemonsets/README.md), [manifest](manifests/daemonsets/daemonset.yaml), and [node selector example](manifests/daemonsets/daemonset-node-selector.yaml) |
| Jobs and CronJobs | [Job guide](manifests/jobs/README.md), [basic Job](manifests/jobs/job.yaml), [failure example](manifests/jobs/job-fail.yaml), and [CronJob](manifests/jobs/cronjob.yaml) |
| Affinity | [Affinity documentation](manifests/affinity/README.md) |
| ConfigMaps | [ConfigMap reference](manifests/configmaps/README.md) and configuration manifests |
| Secrets | [Secret reference](manifests/secrets/README.md), fictional credential manifests, and TLS/registry templates |
| Volumes | [Volume mechanisms and mount configuration](manifests/volumes/README.md) |

Run commands from the repository root with `kubectl` configured for the intended context. Review resource dependencies before applying individual manifests; several examples reuse the same object name.

The Deployment revision exercise has two constraints worth knowing before running it. Its `version` label value contains a colon, which Kubernetes rejects. It also changes the existing Deployment’s selector, which is immutable. A rollout would keep the selector stable and update the container image in the Pod template. [Deployment selector rules](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#label-selector-updates)

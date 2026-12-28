# Kubernetes Technical Reference

[DevOps Handbook](../README.md)

Kubernetes concepts, configuration examples, operational considerations, and troubleshooting procedures. Each topic lives under `kubernetes/`, with its documentation beside the reference YAML files.

| Topic | Files |
| --- | --- |
| Namespace and Pods | [Namespace and Pods](pods/README.md) and the three Pod manifests linked there |
| Probes | [Liveness, readiness, and startup probes](pods/probes.md) |
| ReplicaSets | [ReplicaSet manifest](replicasets/replicaset.yaml) |
| Deployments | [Deployment guide](deployments/README.md), [initial Deployment](deployments/deployment.yaml), and [Deployment revision exercise](deployments/deployment-revision.yaml) |
| Services | [Service guide](services/README.md) and [manifest](services/service.yaml) |
| StatefulSets | [StatefulSet guide](statefulsets/README.md), [ordered manifest](statefulsets/statefulset.yaml), and [parallel manifest](statefulsets/statefulset-parallel.yaml) |
| DaemonSets | [DaemonSet guide](daemonsets/README.md), [manifest](daemonsets/daemonset.yaml), and [node selector example](daemonsets/daemonset-node-selector.yaml) |
| Jobs and CronJobs | [Job guide](jobs/README.md), [basic Job](jobs/job.yaml), [failure example](jobs/job-fail.yaml), and [CronJob](jobs/cronjob.yaml) |
| Affinity | [Affinity documentation](affinity/README.md) |
| ConfigMaps | [ConfigMap reference](configmaps/README.md) and configuration manifests |
| Secrets | [Secret reference](secrets/README.md), fictional credential manifests, and TLS/registry templates |
| Volumes | [Volume mechanisms and mount configuration](volumes/README.md) |

Run commands from the repository root with `kubectl` configured for the intended context. Review resource dependencies before applying individual manifests; several examples reuse the same object name.

The Deployment revision exercise has two constraints worth knowing before running it. Its `version` label value contains a colon, which Kubernetes rejects. It also changes the existing Deployment’s selector, which is immutable. A rollout would keep the selector stable and update the container image in the Pod template. [Deployment selector rules](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#label-selector-updates)

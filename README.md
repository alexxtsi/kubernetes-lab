# Kubernetes Practice Labs


| Topic | Files |
| --- | --- |
| Namespace and Pods | [Namespace and Pods](pod.md) and the three Pod manifests linked there |
| Probes | [Liveness, readiness, and startup probes](probes.md) |
| ReplicaSets | [ReplicaSet manifest](k8s_yamls/replicaset.yaml) |
| Deployments | [Initial Deployment](k8s_yamls/03-deployment.yaml) and [Deployment revision exercise](k8s_yamls/04-deployment_new.yaml) |
| StatefulSets | [StatefulSet guide](statefulset.md), [ordered manifest](k8s_yamls/06-statefulset.yaml), and [parallel manifest](k8s_yamls/07-statefulset-parallel.yaml) |
| DaemonSets | [DaemonSet guide](daemonset.md) and [manifest](k8s_yamls/08-deamonset.yaml) |

Use a practice cluster with `kubectl` configured. Run the commands in [the Pod lab](pod.md) from the repository root. Apply individual manifests because several examples reuse the same object name.

The Deployment revision exercise has two constraints worth knowing before running it. Its `version` label value contains a colon, which Kubernetes rejects. It also changes the existing Deployment’s selector, which is immutable. A rollout would keep the selector stable and update the container image in the Pod template. [Deployment selector rules](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#label-selector-updates)

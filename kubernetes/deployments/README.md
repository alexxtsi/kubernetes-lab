# Kubernetes Deployments

A ReplicaSet maintains a desired Pod count. A Deployment manages ReplicaSets and adds rolling updates, revision history, and rollback. The diagram shows `first-deployment` after a rollout completes.

The Deployment controller creates and updates ReplicaSets from the Pod template. [ReplicaSets](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/)

```mermaid
flowchart TB
    D["Deployment: first-deployment"] --> O["Old ReplicaSet: 0 replicas"]
    D --> R["Current ReplicaSet: 3 replicas"]
    R --> A["Pod 1"]
    R --> B["Pod 2"]
    R --> C["Pod 3"]
```

## Rolling updates

`RollingUpdate` is the default Deployment strategy. Kubernetes scales up the ReplicaSet for the updated Pod template as it scales down the old one.

```yaml
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

- `maxSurge` allows one extra Pod above the desired count during the rollout.
- `maxUnavailable` controls how many desired replicas the rollout may leave unavailable. With `0`, a replacement must become available before the rollout can take an old replica down.

Both fields default to `25%` when omitted. Kubernetes rounds `maxSurge` up and `maxUnavailable` down, so the defaults resolve to `1` and `0` for three replicas. [Kubernetes Deployment strategy](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#strategy)

## Try it in the practice cluster

Run these commands from the repository root with the `work` namespace already created.

```bash
kubectl apply -f kubernetes/deployments/deployment.yaml
kubectl -n work rollout status deployment/first-deployment
kubectl -n work get deploy,rs,pods
kubectl -n work scale deployment/first-deployment --replicas=5
```

An image change updates the Pod template and starts a new rollout. Scaling alone leaves the rollout revision unchanged. Undo restores the previous Pod template and keeps the current replica count. [Kubernetes rollout revisions](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment)

```bash
kubectl -n work set image deployment/first-deployment nginx=nginx:1.27.4
kubectl -n work rollout status deployment/first-deployment
kubectl -n work rollout history deployment/first-deployment
kubectl -n work rollout undo deployment/first-deployment
kubectl -n work rollout status deployment/first-deployment
```

To replace the Pods using the current image, run `kubectl -n work rollout restart deployment/first-deployment`.

Deployments manage stateless workloads. For workloads that need stable Pod identities and ordered rollout behavior, see the [StatefulSet guide](../statefulsets/README.md) and [Kubernetes StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/).

The [revision manifest](deployment-revision.yaml) uses `nginx:1.27.4` as a label value, which contains an invalid colon, and attempts to change the immutable selector. The image update above keeps the selector intact. [Deployment selector rules](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#label-selector-updates)

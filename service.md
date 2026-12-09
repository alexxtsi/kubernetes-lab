# Kubernetes Services

## How a Service Routes Traffic

```mermaid
flowchart LR
    C["Client Pod"] -->|"my-nginx:80"| S["ClusterIP Service"]
    S -->|"TCP 80"| P["4 Nginx Pods"]
```

## Service Types

The [lab manifest](k8s_yamls/05-service.yaml) uses `ClusterIP` for access from inside the cluster.

## Selectors and Endpoints

A Pod in `work` must match both selector entries: `app.kubernetes.io/name: nginx` and `app.kubernetes.io/instance: my-nginx`. Pods can carry extra labels. The version label describes the image version and stays out of the selector so the Service can reach ready Pods from both revisions during a rollout.

### Recommended Labels

| Label | Purpose |
| --- | --- |
| `app.kubernetes.io/name` | Application name |
| `app.kubernetes.io/instance` | Unique name for this installation |
| `app.kubernetes.io/version` | Application version |
| `app.kubernetes.io/component` | Role of this component, such as `frontend` |
| `app.kubernetes.io/part-of` | Larger application this component belongs to |
| `app.kubernetes.io/managed-by` | Tool that manages the resource |

[Kubernetes recommended labels](https://kubernetes.io/docs/concepts/overview/working-with-objects/common-labels/#labels)

## Ports

Clients connect to the Service on `port: 80`. The Service forwards TCP traffic to `targetPort: 80` on a backend Pod.

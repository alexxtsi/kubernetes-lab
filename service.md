# Kubernetes Services

## How a Service Routes Traffic

```mermaid
flowchart LR
    C["Client Pod"] -->|"my-nginx:80"| S["ClusterIP Service"]
    S -->|"TCP 80"| P["Ready Nginx Pods"]
```

## Service Types

The [lab manifest](k8s_yamls/05-service.yaml) uses `ClusterIP` for access from inside the cluster. Kubernetes also supports `NodePort` and `LoadBalancer` Services. [Service types](https://kubernetes.io/docs/concepts/services-networking/service/#publishing-services-service-types)

## Selectors and Endpoints

A Pod in `work` must match both selector entries: `app.kubernetes.io/name: nginx` and `app.kubernetes.io/instance: my-nginx`. Pods can carry extra labels. The version label describes the image version and stays out of the selector so the Service can reach ready Pods from both revisions during a rollout.

Kubernetes tracks the selected backend addresses in EndpointSlices. The lab command lists those slices for `my-nginx`. [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)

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

## Run the Lab

From the repository root, create the `work` namespace if needed, then apply the manifest and wait for the Deployment.

```bash
kubectl apply -f k8s_yamls/05-service.yaml
kubectl -n work rollout status deployment/my-nginx --timeout=120s
kubectl -n work get endpointslices -l kubernetes.io/service-name=my-nginx
```

Expect four backend addresses once the four replicas are ready. To view the Nginx welcome page locally, run the command below and open `http://localhost:8080`. Press Ctrl+C to stop port forwarding.

```bash
kubectl -n work port-forward service/my-nginx 8080:80
```

If `my-nginx` still routes to `first-deployment` from an earlier lab, apply only the Deployment document first. Wait for `deployment/my-nginx` to finish rolling out before applying the complete manifest to switch the Service. This keeps the old backends available while the new Pods start.

# Kubernetes Probes

The kubelet runs probes against individual containers. Each probe answers a different question about the container.

| Probe | Question | What happens when it reaches its failure threshold |
| --- | --- | --- |
| `readinessProbe` | Can the container serve traffic now? | The Pod becomes unready. Services normally stop routing traffic to it until it becomes ready again. |
| `livenessProbe` | Is the container healthy enough to keep running? | The kubelet stops the container and applies its restart policy. The Nginx lab uses the default policy, `Always`. |
| `startupProbe` | Has the application finished starting? | The kubelet stops the container and applies its restart policy. Until startup succeeds, the kubelet holds off on liveness and readiness probes. |

A probe can open a TCP connection (`tcpSocket`), make an HTTP request (`httpGet`), run a command inside the container (`exec`), or query a gRPC health service (`grpc`). [Kubernetes probe mechanisms](https://kubernetes.io/docs/concepts/workloads/pods/probes/#probe-mechanism)

## How the Nginx lab uses probes

The [Nginx Pod manifest](k8s_yamls/01-finalPod.yaml) uses a TCP check on port 80 for both readiness and liveness. A successful probe means Nginx's port accepted a connection. An HTTP probe can also check the response from a specific path.

| Setting | Value in the lab | Meaning |
| --- | --- | --- |
| `initialDelaySeconds` | 15 | Wait 15 seconds after container startup before probing. |
| `periodSeconds` | 10 | Run the probe every 10 seconds. Readiness may run more often while the container is unready. |
| `timeoutSeconds` | 1 (default) | Wait up to one second for each check. |
| `failureThreshold` | 3 (default) | Require three consecutive failures before acting. |
| `successThreshold` | 1 (default) | One successful check is enough to mark the probe successful again. |

The lab uses a fixed initial delay. For an application that takes longer or varies in startup time, use a startup probe to give it time to initialize before the other checks begin. [Configure Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)

## Inspect the probes

Follow the [Pod lab](pod.md#2-inspect-the-health-checks) to apply the manifest. Then check the `READY` and `RESTARTS` columns and look for probe failures in the Pod events.

```bash
kubectl -n work get pod first-pod
kubectl -n work describe pod first-pod
```

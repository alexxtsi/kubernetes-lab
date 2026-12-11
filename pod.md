# Kubernetes Pods

I used three versions of an Nginx Pod to practice running it in a dedicated namespace, checking when it becomes ready, and watching an init container run before Nginx starts.

## What the examples show

- **Namespace and Pod identity.** A Namespace scopes namespaced resources within a cluster. In these manifests, `metadata.namespace` places `first-pod` in `work`, so that namespace must already exist. A Pod is the unit Kubernetes schedules on a node. Its containers share a network address and can communicate over `localhost`. The Nginx manifest declares port 80, and the lab uses port forwarding to reach it locally. [Kubernetes Pods](https://kubernetes.io/docs/concepts/workloads/pods/)
- **Pod phases and conditions.** The `STATUS` and `READY` columns summarize different parts of Pod state. Read more about [Pod lifecycle and phases](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-phase) and [Pod conditions](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-conditions).
- **Requests and limits.** Nginx requests `250m` CPU and `64Mi` memory for scheduling. It has limits of `500m` CPU and `128Mi` memory. The CPU limit can throttle the container, while exceeding the memory limit can cause an out-of-memory kill. [Resource management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- **Readiness and liveness.** Both checks try to open a TCP connection to port 80. A readiness failure marks the Pod unready and normally excludes it from Service traffic. Repeated liveness failures trigger a container restart. A successful TCP probe confirms that the port accepts a connection. [Probe guide](probes.md)
- **Init containers.** The BusyBox init container prints `Initializing...` and waits 10 seconds before exiting. Nginx starts after the init container succeeds. [Init container walkthrough](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-initialization/)

## Run the lab

Use a practice cluster. All three files define `work/first-pod`. Delete the current Pod before applying the next file because most Pod specification fields are immutable.

### 1. Run Nginx

Apply [the base Pod](k8s_yamls/00-pod.yaml). Create `work` if it does not already exist.

```bash
kubectl config current-context
kubectl create namespace work
kubectl apply -f k8s_yamls/00-pod.yaml
kubectl -n work wait --for=condition=Ready pod/first-pod --timeout=120s
kubectl -n work port-forward pod/first-pod 8080:80
```

Open `http://localhost:8080` to see the Nginx welcome page. Stop port forwarding with Ctrl+C before continuing.

### 2. Inspect the health checks

Apply [the Pod with probes](k8s_yamls/01-finalPod.yaml), which also pins the Nginx image to `1.27.5`. Watch the `READY` column change to `1/1`, then stop the watch with Ctrl+C. Use `describe` to inspect the configured checks and any events.

```bash
kubectl -n work delete pod first-pod
kubectl apply -f k8s_yamls/01-finalPod.yaml
kubectl -n work get pod first-pod --watch
kubectl -n work describe pod first-pod
```

### 3. Observe initialization

Apply [the Pod with an init container](k8s_yamls/02-initContainer.yaml). Watch for an `Init:` status before the main container starts. Once the Pod is ready, stop the watch and read the init container’s logs.

```bash
kubectl -n work delete pod first-pod
kubectl apply -f k8s_yamls/02-initContainer.yaml
kubectl -n work get pod first-pod --watch
kubectl -n work logs first-pod -c init-myservice
```

Clean up the lab Pod with `kubectl -n work delete pod first-pod`.

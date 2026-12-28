# Kubernetes DaemonSets

A DaemonSet runs one Pod on each eligible node. It adds a Pod when a matching node joins and cleans up the Pod when the node leaves. Common uses include collecting logs and metrics, running storage agents, and setting up cluster networking. For nodes with different hardware, separate DaemonSets can use different settings and resource requests. [Kubernetes DaemonSets](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)

In this lab, `test-ds` runs `whoami` with CPU and memory requests and limits. Its label selector matches the Pod template, and its readiness and liveness probes check TCP port 80. To restrict placement to particular nodes, use a node selector or required node affinity. Preferred node affinity expresses a preference. [Lab manifest](daemonset.yaml) · [Probe guide](../pods/probes.md)

## Namespace

DaemonSet and Pod commands in this lab use the `work` namespace (`-n work`). Node commands don't need it, because nodes aren't namespaced.

> [!note]
> Node labels and taints are **cluster-wide**. Nodes don't belong to a namespace, so a label or taint affects scheduling for Pods in every namespace.

Create the namespace if it doesn't exist:

```bash
kubectl create namespace work --dry-run=client -o yaml | kubectl apply -f -
```

## Taints and tolerations

A node taint has a key, an optional value, and an effect. For example, `dedicated=monitoring:NoSchedule` has the key `dedicated`. Keys can use a DNS prefix such as `example.com/dedicated`. A matching Pod toleration permits placement on that node. [Taint syntax and matching](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)

| Effect | What happens to Pods without a matching toleration |
| --- | --- |
| `NoSchedule` | Blocks new placements. Pods already running stay on the node. |
| `PreferNoSchedule` | The scheduler prefers another node but may still place a Pod here. |
| `NoExecute` | Blocks new placements and evicts existing Pods. A matching toleration can set `tolerationSeconds` to delay eviction. |

### Add a taint

A taint is set on a **node** and repels Pods. A toleration is set on a **Pod** and lets it ignore a matching taint. A toleration permits placement but doesn't force the Pod onto that node.

```bash
# Add: kubectl taint nodes <node> <key>=<value>:<effect>
kubectl taint nodes ubuntu-4gb-hel1-6 dedicated=monitoring:NoSchedule

# This lab: control plane (an "already has taint" error is fine)
kubectl taint nodes ubuntu-4gb-hel1-4 node-role.kubernetes.io/control-plane=:NoSchedule

# Check
kubectl describe node ubuntu-4gb-hel1-6 | grep Taints

# Remove: same key and effect, with "-" at the end
kubectl taint nodes ubuntu-4gb-hel1-6 dedicated:NoSchedule-
```

To let a Pod run on this node while it's tainted, add this under `tolerations`:

```yaml
- key: dedicated
  operator: Equal
  value: monitoring
  effect: NoSchedule
```

The manifest explicitly tolerates the standard control-plane taint under `spec.template.spec`. This lets the lab run on an otherwise eligible control-plane node. `Exists` matches any value for the given key and effect. `Equal` also requires the value to match.

```yaml
tolerations:
  - key: node-role.kubernetes.io/control-plane
    operator: Exists
    effect: NoSchedule
```

The controller also adds these tolerations automatically. Each key below starts with `node.kubernetes.io/`. [Automatic DaemonSet tolerations](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/#taints-and-tolerations)

| Effect | Key suffixes | What this allows |
| --- | --- | --- |
| `NoExecute` | `not-ready`, `unreachable` | Pods can stay on a node affected by either condition. |
| `NoSchedule` | `disk-pressure`, `memory-pressure`, `pid-pressure`, `unschedulable` | The controller can place Pods on nodes under pressure or marked unschedulable. |
| `NoSchedule` | `network-unavailable` | Applies only to Pods that use host networking. |


From the repository root, inspect node taints, deploy the DaemonSet, and compare the Pods’ `NODE` column with the node list.

```bash
kubectl get nodes -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints
kubectl -n work apply -f kubernetes/daemonsets/daemonset.yaml
kubectl -n work rollout status daemonset/test-ds
kubectl -n work get daemonset test-ds
kubectl -n work get pods -l app.kubernetes.io/instance=test-ds -o wide
```

`DESIRED` counts nodes that should run the Pod. `READY` counts those with a ready Pod. To practice with a custom taint, see [[#Add a taint]].

Delete the DaemonSet and its Pods with `kubectl -n work delete -f kubernetes/daemonsets/daemonset.yaml`.

## Node selector

Taints keep Pods away from nodes. They don't choose where Pods should run. To run a DaemonSet only on specific nodes, label those nodes and add a `nodeSelector`. [Assigning Pods to nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#nodeselector)

Label the control-plane node and one worker, then list the labeled nodes.

```bash
kubectl label nodes ubuntu-4gb-hel1-4 ubuntu-4gb-hel1-6 special=ds-only
kubectl get nodes -l special=ds-only
```

Add the selector to the manifest under `spec.template.spec`, next to `tolerations`.

```yaml
spec:
  template:
    spec:
      tolerations:
        - key: node-role.kubernetes.io/control-plane
          operator: Exists
          effect: NoSchedule
      nodeSelector:
        special: ds-only
```

Apply it and check where the Pods run.

```bash
kubectl -n work apply -f kubernetes/daemonsets/daemonset-node-selector.yaml
kubectl -n work rollout status daemonset/test-ds-ns
kubectl -n work get pods -l app.kubernetes.io/instance=test-ds-ns -o wide
```

The selector picks the labeled nodes, but it doesn't override taints. The control-plane node still needs the toleration.

### Expected outcome of `daemonset-node-selector.yaml`

This assumes the labels above are set and the practice taint `dedicated=monitoring` has been removed.

| Node | Taint | Label `special=ds-only` | Pod runs? | Why |
| --- | --- | --- | --- | --- |
| `ubuntu-4gb-hel1-4` (control plane) | `control-plane:NoSchedule` | Yes | Yes | The label matches the selector, and the toleration matches the taint. |
| `ubuntu-4gb-hel1-5` (worker) | None | No | No | The label doesn't match the selector. |
| `ubuntu-4gb-hel1-6` (worker) | None | Yes | Yes | The label matches the selector, and there's no taint to tolerate. |

So `DESIRED` should be `2`.

A node gets a Pod only if it passes **both** checks:

1. **Selector:** the node has the label `special=ds-only`.
2. **Taints:** the Pod tolerates the node's `NoSchedule` and `NoExecute` taints.

If `dedicated=monitoring:NoSchedule` is still on `hel1-6`, a new Pod won't be scheduled there, because this manifest doesn't tolerate it. A Pod already running there stays.

Check the actual result:

```bash
kubectl get nodes -L special
kubectl get nodes -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints
kubectl -n work get daemonset test-ds-ns
kubectl -n work get pods -l app.kubernetes.io/instance=test-ds-ns -o wide
```

Removing the label from a node also removes the DaemonSet Pod from it. To remove the label from both nodes:

```bash
kubectl label nodes ubuntu-4gb-hel1-4 ubuntu-4gb-hel1-6 special-
```

While `nodeSelector` remains in the manifest and no node has the label, `DESIRED` is `0`.
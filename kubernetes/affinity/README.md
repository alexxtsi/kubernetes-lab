# Affinity and Pod spreading

Affinity rules give the Kubernetes scheduler hints about **where** a Pod should run. They're more expressive than `nodeSelector`, and they come in two kinds: hard rules and soft rules. This page also covers topology spread constraints, which spread Pods evenly. [Assigning Pods to nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/)

All examples use the `work` namespace.

| Manifest | Topic |
| --- | --- |
| [nodeaffinity.yaml](nodeaffinity.yaml) | Node affinity, required and preferred, with weights |
| [podaffinity.yaml](podaffinity.yaml) | Pod affinity and anti-affinity |
| `topologyspread.yaml` (to add) | Topology spread constraints |

## Overview

| Feature | Set on | Decides based on | Typical use |
| --- | --- | --- | --- |
| `nodeSelector` | Pod | node labels (exact match) | run only on labeled nodes |
| Node affinity | Pod | node labels (operators, `weight`) | prefer SSD nodes, avoid some nodes |
| Pod affinity | Pod | labels of Pods already running | place a Pod next to another Pod |
| Pod anti-affinity | Pod | labels of Pods already running | keep replicas on different nodes |
| `topologySpreadConstraints` | Pod | Pod counts per domain | spread replicas evenly |
| Taint | Node | Pod tolerations | keep ordinary Pods off a node |

Taints and affinity are different tools:

- A **taint** repels Pods from a node. A toleration only lifts that block and doesn't attract the Pod.
- **Affinity** attracts or repels Pods based on labels.
- A node must pass **all** hard rules: taints, `nodeSelector`, required affinity and resource requests.

Node labels and taints are **cluster-wide**: they apply to Pods in every namespace.

## Rule types

| Type | Behavior |
| --- | --- |
| `requiredDuringSchedulingIgnoredDuringExecution` | Hard rule. If no node matches, the Pod stays `Pending`. |
| `preferredDuringSchedulingIgnoredDuringExecution` | Soft rule. The scheduler tries, and otherwise uses another node. |

`IgnoredDuringExecution` means the rules are checked **only when the Pod is scheduled**. If a node's labels change later, running Pods are not evicted.

## Node affinity

Selects nodes by their labels.

```bash
kubectl get nodes --show-labels
kubectl label nodes <node> special=ds-only
kubectl get nodes -L special
```

### Required

```yaml
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
          - matchExpressions:
              - key: special
                operator: In
                values: ["ds-only"]
```

This does the same as `nodeSelector: {special: ds-only}`. Node affinity just adds more operators.

| Operator | Matches |
| --- | --- |
| `In` | the label value is in the list |
| `NotIn` | the label value isn't in the list, or the label is missing |
| `Exists` | the label exists, with any value |
| `DoesNotExist` | the label doesn't exist |
| `Gt`, `Lt` | the label value, read as an integer, is greater or less than the one value given |

How the rules combine:

- Several `nodeSelectorTerms`: a node needs to match **any one** (OR).
- Several `matchExpressions` in one term: a node needs to match **all** (AND).
- `nodeSelector` and `nodeAffinity` together: a node needs to satisfy **both**.

### Preferred and weight

```yaml
spec:
  affinity:
    nodeAffinity:
      preferredDuringSchedulingIgnoredDuringExecution:
        - weight: 80
          preference:
            matchExpressions:
              - key: disktype
                operator: In
                values: ["ssd"]
        - weight: 20
          preference:
            matchExpressions:
              - key: special
                operator: In
                values: ["ds-only"]
```

`weight` is a number from `1` to `100`. For each node that passes the hard rules, the scheduler adds up the weights of the preferred rules it matches. A higher total ranks that node higher.

| Node | Matches | Score |
| --- | --- | --- |
| A | `disktype=ssd` and `special=ds-only` | 100 |
| B | `disktype=ssd` | 80 |
| C | `special=ds-only` | 20 |
| D | neither | 0 |

Things to keep in mind:

- Weight only **ranks** nodes. It never excludes one, so the Pod can still land on node D.
- The result also depends on other scheduler scores, such as free resources. A higher weight is a stronger hint, not a guarantee.
- You can use required and preferred rules together. The required rule filters first, then the preferred rules rank what's left.

Test it:

```bash
kubectl label nodes <worker-1> disktype=ssd
kubectl label nodes <worker-2> special=ds-only
kubectl -n work apply -f affinity/nodeaffinity.yaml
kubectl -n work get pods -o wide
```

Remove a label with a trailing dash: `kubectl label nodes <node> disktype-`.

### Example: zones

A common use of node affinity is to pick a **zone**. Kubernetes has a standard label for it, `topology.kubernetes.io/zone`. To experiment, you can split your nodes into two made-up zones, such as `Africa` and `Australia`.SS
> [!warning]
> Check first whether your nodes already have the label. A cloud controller manager (your cluster runs one) may set it for you, and you shouldn't overwrite a real value.
>
> ```bash
> kubectl get nodes -L topology.kubernetes.io/zone
> ```
>
> If it's already set, use your own key for the experiment, such as `zone-test`, and change the key in the YAML below.

Label the nodes:

```bash
kubectl label nodes <worker-1> topology.kubernetes.io/zone=Africa
kubectl label nodes <worker-2> topology.kubernetes.io/zone=Australia
kubectl get nodes -L topology.kubernetes.io/zone
```

Require the `Africa` zone in the Deployment's Pod template:

```yaml
spec:
  template:
    spec:
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
              - matchExpressions:
                  - key: topology.kubernetes.io/zone
                    operator: In
                    values:
                      - Africa
```

Apply it and see where the Pod landed:

```bash
kubectl -n work apply -f affinity/nodeaffinity.yaml
kubectl -n work get pods -o 'custom-columns=Name:.metadata.name,Node:.spec.nodeName'
```

The Pod runs on `<worker-1>`, the only node in the `Africa` zone. Scale up and all replicas go to the nodes in that zone. If you change `values` to a zone with no nodes, the Pod stays `Pending` with `didn't match Pod's node affinity/selector`.

The same zone label is what `topologyKey: topology.kubernetes.io/zone` uses in pod anti-affinity and spread constraints, to spread replicas across zones instead of nodes.

When you're done:

```bash
kubectl label nodes <worker-1> <worker-2> topology.kubernetes.io/zone-
```

Only remove it this way if **you** added the label.

### Example: required rule plus weighted zones

`nodeaffinity-weight.yaml` combines a hard rule (Linux nodes only) with two weighted zone preferences. YAML anchors (`&name`, `*name`) keep the labels and selector in sync.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-deploy
  labels:
    app.kubernetes.io/name: &name test-deploy
    app.kubernetes.io/instance: &instance test-deploy
    app.kubernetes.io/version: &version v0.0.1
spec:
  replicas: 4
  selector:
    matchLabels:
      app.kubernetes.io/name: *name
      app.kubernetes.io/instance: *instance
  template:
    metadata:
      labels:
        app.kubernetes.io/name: *name
        app.kubernetes.io/instance: *instance
        app.kubernetes.io/version: *version
    spec:
      affinity:
        nodeAffinity:
          # Hard rule: only Linux nodes qualify.
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
              - matchExpressions:
                  - key: kubernetes.io/os
                    operator: In
                    values:
                      - linux
          # Soft rules: matching nodes get extra score. They never block scheduling.
          preferredDuringSchedulingIgnoredDuringExecution:
            - weight: 1             # lightly prefer Africa
              preference:
                matchExpressions:
                  - key: topology.kubernetes.io/zone
                    operator: In
                    values:
                      - Africa
            - weight: 50            # strongly prefer Australia
              preference:
                matchExpressions:
                  - key: topology.kubernetes.io/zone
                    operator: In
                    values:
                      - Australia
      containers:
        - name: nginx
          image: nginx:1.27.5
```

> [!warning]
> The label key for the operating system is **`kubernetes.io/os`**. There is no `topology.kubernetes.io/os`. A required rule that uses a label no node has matches nothing, so every Pod stays `Pending` with `didn't match Pod's node affinity/selector`. Check the real labels with `kubectl get nodes -L kubernetes.io/os,kubernetes.io/arch`.

Expected result with one worker in each zone: most Pods go to the `Australia` node, because it scores 50 against 1. It isn't all of them. The scheduler also scores free resources and spreading, so as that node fills up, some Pods can still land in `Africa`.

```bash
kubectl -n work apply -f affinity/nodeaffinity-weight.yaml
kubectl -n work get pods -o 'custom-columns=Name:.metadata.name,Node:.spec.nodeName'
```

To see the weights take effect, scale the Deployment and count Pods per node. Then swap the two weights, apply again and compare.

## Pod affinity and anti-affinity

These rules look at the labels of Pods that are **already running**, and group nodes by a **topology key**.

| Field | Meaning |
| --- | --- |
| `labelSelector` | which existing Pods to compare with |
| `topologyKey` | the node label that defines "the same place" |
| `namespaces` / `namespaceSelector` | which namespaces to look in; by default, the Pod's own namespace |

Common topology keys:

| Key | "Same place" means |
| --- | --- |
| `kubernetes.io/hostname` | the same node (set on every node) |
| `topology.kubernetes.io/zone` | the same zone (only if your nodes have this label) |

### Anti-affinity: keep replicas apart

```yaml
spec:
  affinity:
    podAntiAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        - labelSelector:
            matchExpressions:
              - key: app.kubernetes.io/name
                operator: In
                values: ["test-deploy"]
          topologyKey: kubernetes.io/hostname
```

Meaning: don't schedule this Pod on a node that already has a Pod labeled `app.kubernetes.io/name=test-deploy`. The result is **at most one Pod per node**.

### Affinity: keep Pods together

```yaml
spec:
  affinity:
    podAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        - labelSelector:
            matchLabels:
              app: cache
          topologyKey: kubernetes.io/hostname
```

Meaning: run this Pod on a node that already has a Pod labeled `app=cache`, for example to keep a web app next to its cache.

### Preferred version

The soft rule needs a `weight` and puts the rule under `podAffinityTerm`:

```yaml
spec:
  affinity:
    podAntiAffinity:
      preferredDuringSchedulingIgnoredDuringExecution:
        - weight: 100
          podAffinityTerm:
            labelSelector:
              matchLabels:
                app.kubernetes.io/name: test-deploy
            topologyKey: kubernetes.io/hostname
```

Replicas are spread out when possible, and they still start when it isn't.

### Example result: required anti-affinity

Cluster: 3 nodes, one of them a tainted control plane. Deployment `test-deploy` with required anti-affinity on `kubernetes.io/hostname`, scaled to 5.

```bash
kubectl -n work scale deployment test-deploy --replicas=5
kubectl -n work get pods -o wide
```

Result: **2 Pods `Running`, 3 `Pending`.** The event shows the reason:

```bash
kubectl -n work events --for pod/<pending-pod>
```

```text
0/3 nodes are available: 1 node(s) had untolerated taint(s),
2 node(s) didn't match pod anti-affinity rules.
```

| Node | Result | Why |
| --- | --- | --- |
| control plane | skipped | untolerated `control-plane:NoSchedule` taint |
| worker 1 | 1 Pod | the first Pod fits |
| worker 2 | 1 Pod | the second Pod fits |
| all nodes | 3 Pods pending | each worker already has one matching Pod |

The scheduler is doing what the rule says. The Pods stay pending until a node becomes available.

| Change | Result with 5 replicas |
| --- | --- |
| add a worker node | 3 run, 2 pending |
| tolerate the control-plane taint | 3 run, 2 pending |
| switch to `preferred...` | all 5 run, spread as evenly as possible |

> [!warning]
> **Rolling updates can stall.** If the replica count equals the number of eligible nodes (here, 2 replicas on 2 workers), a rolling update creates an extra Pod first. With a required rule, that Pod has no node and stays `Pending`, and the update doesn't progress. Use fewer replicas than nodes, a `preferred` rule, or `maxUnavailable: 1` with `maxSurge: 0`.

> [!note]
> Inter-pod affinity needs a lot of scheduler processing. The Kubernetes documentation doesn't recommend it for clusters with several hundred nodes or more. For plain spreading, use topology spread constraints.

## Topology spread constraints

Spread Pods **evenly** across failure domains. Unlike required anti-affinity, they don't cap the number of Pods per node. Instead, they limit how uneven the distribution can get. [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)

```yaml
spec:
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          app.kubernetes.io/name: spread-demo
```

| Field | Meaning |
| --- | --- |
| `maxSkew` | the largest allowed difference in matching Pod count between a domain and the domain with the fewest |
| `topologyKey` | the node label that defines a domain |
| `whenUnsatisfiable` | `DoNotSchedule` (default, hard) or `ScheduleAnyway` (soft) |
| `labelSelector` | which Pods are counted |
| `minDomains` | with `DoNotSchedule`, treats the minimum as 0 if fewer domains exist |
| `nodeTaintsPolicy` | `Ignore` (default) counts tainted nodes as domains; `Honor` skips ones the Pod doesn't tolerate |
| `nodeAffinityPolicy` | `Honor` (default) counts only nodes matching the Pod's node affinity and `nodeSelector` |
| `matchLabelKeys` | add Pod label keys (such as `pod-template-hash`) to the selector, so each rollout is counted separately |

**Skew** is the Pod count in a domain minus the count in the least-loaded domain. With `maxSkew: 1`, placing a Pod is allowed only if no domain would end up more than one Pod ahead.

Several constraints can be combined: all of them must be satisfied.

> [!warning]
> **Tainted nodes count by default.** With `nodeTaintsPolicy` unset (`Ignore`), the tainted control plane is still counted as a domain with 0 Pods. The lowest count is then always 0, so with `maxSkew: 1` and `DoNotSchedule` each worker can hold **only one** Pod. I expect that on this cluster, 5 replicas would give 2 running and 3 pending. Set `nodeTaintsPolicy: Honor` so only usable nodes are counted. Test it and record your result here.

```yaml
spec:
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: DoNotSchedule
      nodeTaintsPolicy: Honor
      labelSelector:
        matchLabels:
          app.kubernetes.io/name: spread-demo
```

With `Honor`, there are 2 usable domains, so 5 replicas settle at 3 and 2.

### Example: spread across zones

The same idea with zones as the domains. Remove the `affinity` section from the Pod template and add this under the Pod `spec` (the labels reuse the YAML anchors from the example above):

```yaml
spec:
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: topology.kubernetes.io/zone
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          app.kubernetes.io/name: *name
          app.kubernetes.io/instance: *instance
          app.kubernetes.io/version: *version
      nodeAffinityPolicy: Ignore
      nodeTaintsPolicy: Honor
```

- `topologyKey: topology.kubernetes.io/zone`: each **zone** is a domain, so Pods are balanced between `Africa` and `Australia` rather than between nodes.
- `nodeTaintsPolicy: Honor`: the tainted control plane isn't counted as an empty domain.
- `nodeAffinityPolicy: Ignore`: nodes are counted even if they don't match the Pod's node affinity or `nodeSelector`. The default, `Honor`, counts only matching nodes.

If a zone has several nodes, the Pods in that zone can sit on any of them. The constraint balances **zones**, not nodes. To balance both, use two constraints: one with the zone key and one with `kubernetes.io/hostname`.

```bash
kubectl -n work apply -f affinity/topologyspread-zone.yaml
kubectl -n work scale deployment test-deploy --replicas=6
kubectl -n work get pods -o 'custom-columns=Name:.metadata.name,Node:.spec.nodeName'
kubectl get nodes -L topology.kubernetes.io/zone
```

With 6 replicas and `maxSkew: 1`, each zone should end up with 3 Pods. The labels in `labelSelector` must match the Pod template's labels, or no Pods are counted.

Test it:

```bash
kubectl -n work apply -f affinity/topologyspread.yaml
kubectl -n work scale deployment spread-demo --replicas=5
kubectl -n work get pods -o wide
```

## Anti-affinity or spread constraints?

| | Required anti-affinity | `topologySpreadConstraints` |
| --- | --- | --- |
| Max Pods per node | 1 | no fixed cap; limited by `maxSkew` |
| More replicas than nodes | extra Pods stay `Pending` | allowed, kept balanced |
| Soft option | `preferred` rule with `weight` | `ScheduleAnyway` |
| Multiple levels (zone and node) | one rule per level | several constraints |
| Best for | "never two on the same node" | "spread evenly, but keep running" |

## Common problems

| Symptom | Likely cause | Check |
| --- | --- | --- |
| Pod `Pending` | no node passes the hard rules | `kubectl -n work events --for pod/<name>` |
| `didn't match Pod's node affinity/selector` | the label is missing or misspelled | `kubectl get nodes --show-labels` |
| `didn't match pod anti-affinity rules` | replicas outnumber eligible nodes | `kubectl -n work get pods -o wide` |
| `untolerated taint(s)` | a taint with no toleration | `kubectl get nodes -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints` |
| Rollout is stuck | required anti-affinity with a surge Pod | `kubectl -n work rollout status deployment/<name>` |
| Pods all land on one node | only soft rules, or a low weight | compare weights; use a spread constraint |
| Label changed, Pod didn't move | rules apply only at scheduling | delete the Pod to reschedule it |

## Cleanup

```bash
kubectl -n work delete -f affinity/nodeaffinity.yaml -f affinity/podaffinity.yaml
kubectl label nodes <worker-1> disktype-
kubectl label nodes <worker-2> special-
```

## References

- [Assigning Pods to nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/)
- [Node affinity](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity)
- [Inter-pod affinity and anti-affinity](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#inter-pod-affinity-and-anti-affinity)
- [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)
- [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)
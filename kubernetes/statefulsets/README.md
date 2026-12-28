# Kubernetes StatefulSets

A StatefulSet runs a group of Pods, and maintains a sticky identity for each of those Pods. This is useful for managing applications that need persistent storage or a stable, unique network identity.


By default, a StatefulSet creates Pods in order using stable ordinal names such as `test-st-0`, `test-st-1`, and `test-st-2`. It waits for each Pod to become Ready before creating the next Pod. Deletion and scaling down happen in reverse order. These stable identities are useful when each replica needs a predictable network name or its own persistent storage. [StatefulSet identity and guarantees](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#ordinal-index).

```bash
# restarting from the last started
kubectl -n work rollout restart statefulset test-st

# With Parallel policy, Pods can be created or deleted at the same time.
# podManagementPolicy: Parallel mainly affects scaling. By itself, it does not make `rollout restart` parallel.
```
## Pod management policies

The `podManagementPolicy` field controls Pod creation and deletion ordering while preserving each Pod's identity.
`OrderedReady` is the default policy. `Parallel` allows simultaneous creation and deletion while keeping each Pod's stable identity.

[Deployment and scaling guarantees](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#deployment-and-scaling-guarantees)

```bash
kubectl apply -f ./kubernetes/statefulsets/statefulset.yaml
kubectl get all -n work
kubectl -n work run curl --rm -it --image=alpine/curl:8.14.1 -- /bin/sh
```
insidethe curl pod 
```bash
# The regular Service can route requests to any ready StatefulSet Pod.
curl test-st

Hostname: test-st-2
IP: 127.0.0.1
IP: ::1
IP: <pod-ip>
IP: <link-local-ipv6>
RemoteAddr: <client-pod-ip>:<port>
GET / HTTP/1.1
Host: test-st
User-Agent: curl/8.14.1
Accept: */*
```
```bash
# The headless Service provides DNS records for individual Pods (inside the cluster).
# StatefulSet Pod DNS naming is based on the governing headless Service.
curl test-st-2.test-st-headless

Hostname: test-st-2
IP: 127.0.0.1
IP: ::1
IP: <pod-ip>
IP: <link-local-ipv6>
RemoteAddr: <client-pod-ip>:<port>
GET / HTTP/1.1
Host: test-st-2.test-st-headless
User-Agent: curl/8.14.1
Accept: */*
```

## Persistent storage

The `volumeClaimTemplates` field can create a separate PersistentVolumeClaim for each Pod. The storage remains associated with that Pod identity when the Pod is recreated. Storage provisioning requires either:

- The StorageClass specified for the volume claim is set up to use dynamic provisioning.
- The cluster already contains a PersistentVolume with the correct StorageClass and sufficient available storage space.

[PersistentVolumeClaims for StatefulSet Pods](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#stable-storage)

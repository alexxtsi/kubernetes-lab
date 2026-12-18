# Kubernetes Volumes

## 1. Overview

A Kubernetes volume provides a filesystem location
that can be mounted into one or more containers
inside a Pod.

Volumes can be used for:

- Sharing files between containers
- Providing configuration files
- Temporary storage
- Persistent application data

The lifecycle of the data depends on the volume type.

## 2. Volumes and VolumeMounts

Kubernetes separates the volume definition from
the location where a container accesses it.

### volumes

Defines the volume and its source at the Pod level.

### volumeMounts

Defines where a volume is mounted inside
a specific container.

```text
Pod
 |
 +-- volumes
 |     |
 |     +-- config-volume
 |
 +-- Container A
 |     |
 |     +-- /etc/config
 |
 +-- Container B
       |
       +-- /app/settings
```

Multiple containers can mount the same Pod volume
at different filesystem paths.

## 3. ConfigMap Volume

A ConfigMap can be used as a read-only volume source.

```yaml
spec:
  containers:
    - name: app
      image: busybox:1.37.0
      volumeMounts:
        - name: config-volume
          mountPath: /etc/app-config
          readOnly: true

  volumes:
    - name: config-volume
      configMap:
        name: app-files
```

### Important fields

| Field | Description |
|-------|-------------|
| volumes.name | Internal Pod volume name |
| configMap.name | Name of the ConfigMap resource |
| volumeMounts.name | Reference to the Pod volume |
| mountPath | Absolute destination path inside the container |
| readOnly | Mounts the volume as read-only |

The names under `volumes` and `volumeMounts`
must match.

## 4. Mounting an Entire Directory

By default, each ConfigMap key becomes a file
inside the mounted directory.

For example:

```text
/etc/app-config/
├── app.conf
└── logging.conf
```

Mounting a volume over an existing directory hides
the original files inside that directory for as
long as the volume is mounted.

The original container image files are not deleted.

## 5. Selecting Specific Files

The `items` field controls which ConfigMap keys
are exposed as files.

It can also rename the resulting files.

```yaml
volumes:
  - name: config-volume
    configMap:
      name: app-files
      items:
        - key: app.conf
          path: application.conf
```

Result:

```text
/etc/app-config/
└── application.conf
```

Other ConfigMap keys are not included in this volume. `items[].path` is
relative to the volume root and cannot be absolute or contain `..` components.
Required keys must exist unless the source is marked optional.

Selecting a key with `items` still mounts a directory when `subPath` is absent;
it does not preserve existing files in the destination directory.

## 6. Mounting a Single File with subPath

The `subPath` field mounts a file or subdirectory from a volume
without hiding the rest of the target directory.

```yaml
volumeMounts:
  - name: config-volume
    mountPath: /etc/app.conf
    subPath: app.conf
    readOnly: true
```

The other files under `/etc/` remain accessible. `subPath` refers to a path
inside the volume, after any `items[].path` mapping. If `app.conf` is mapped
to `application.conf`, the corresponding `subPath` must be `application.conf`.
It must be relative and cannot traverse outside the volume.

The [single-file reference](../configmaps/pod-configmap-subpath.yaml) selects
`app.conf` with `items` and mounts it at `/etc/app.conf`.

### Directory mount vs subPath

| Feature | Directory mount | subPath |
|---------|-----------------|---------|
| Mount entire directory | Yes | No |
| Mount individual file | No | Yes |
| Preserve sibling files | No | Yes |
| Receive ConfigMap updates | Eventually | No |

A ConfigMap mounted through subPath does not
receive automatic ConfigMap updates.

The Pod must be recreated to consume new content.

## 7. ConfigMap Volume Updates

The kubelet eventually refreshes files exposed
through normal ConfigMap directory mounts.

This does not automatically reload the application.

For additional information about configuration
updates, see [ConfigMaps](../configmaps/README.md).

## 8. Useful Commands

```bash
kubectl -n work describe pod configmap-volume

kubectl -n work exec configmap-volume -- ls -la /etc/app-config

kubectl -n work exec configmap-volume -- cat /etc/app-config/app.conf

kubectl -n work exec configmap-subpath -- cat /etc/app.conf
```

## 9. Examples

- [ConfigMap directory mount](../configmaps/pod-configmap-volume.yaml)
- [ConfigMap single-file mount](../configmaps/pod-configmap-subpath.yaml)

## 10. Operational Considerations and Troubleshooting

The reference Pods depend on ConfigMap `app-files` in namespace `work`.
See [ConfigMap operations](../configmaps/README.md#11-reference-manifests-and-operations)
for application order, verification, and resource removal commands.

| Symptom | Check |
| --- | --- |
| `FailedMount` | Confirm the ConfigMap exists in the Pod namespace and every selected key exists |
| Unexpected filename | Compare `items[].path`, `subPath`, and the container's `mountPath` |
| Existing directory content is hidden | Use a dedicated directory or a single-file `subPath` mount |
| Writes fail | ConfigMap volumes are read-only; update the source ConfigMap instead |
| Content remains unchanged | Allow propagation time for directory mounts; recreate Pods using `subPath` |

For directory mounts, the kubelet publishes updates through an atomic
filesystem switch. Applications should reopen files after an update;
an already-open file descriptor can continue to reference old content.

## Secret Volumes

A Secret volume uses `volumes[].secret.secretName` to reference a Secret in
the Pod's namespace. The `volumeMounts`, `mountPath`, `items`, and `subPath`
mechanisms described above also apply to Secret volumes. Required Secrets
and selected keys must exist before the volume can be mounted.

The [Secret volume reference](../secrets/pod-secret-volume.yaml) mounts
`app-secret-files` at `/etc/app-secrets` and selects `credentials.conf`.
The source and application order are documented under
[Secrets](../secrets/README.md#reference-operations).

### File permissions and container identity

```yaml
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
    runAsGroup: 1000
    fsGroup: 1000
  containers:
    - name: app
      image: busybox:1.37.0
      volumeMounts:
        - name: secret-volume
          mountPath: /etc/app-secrets
          readOnly: true
  volumes:
    - name: secret-volume
      secret:
        secretName: app-secret-files
        defaultMode: 0440
        items:
          - key: credentials.conf
            path: credentials.conf
```

`defaultMode` sets file permission bits; `items[].mode` can override them for
individual files. YAML octal `0440` corresponds to decimal `288` in JSON.
Without an explicit mode, Secret files default to `0644`.

On Linux, `fsGroup: 1000` gives the projected files group ownership accessible
to this container. Mode `0440` grants owner and group read access with no
world access. UID 1000 can read through its group; it does not need root.
Using owner-only `0400` with root-owned files would otherwise prevent a
non-root reader from accessing them. Group ownership processing can add
group permission bits, so verify effective permissions rather than relying
only on the requested mode. These settings describe Linux containers.

The Secret source is read-only; `readOnly: true` also makes that intent
explicit at the mount. File permissions restrict access within the Pod,
but do not replace Kubernetes RBAC or protect against node administrators.

Inspect permissions without reading file contents:

```bash
kubectl -n work exec secret-volume -- id
kubectl -n work exec secret-volume -- stat -L -c '%a %u:%g' /etc/app-secrets/credentials.conf
kubectl -n work exec secret-volume -- test -r /etc/app-secrets/credentials.conf
```

Use `stat -L` to inspect the projected file rather than its symlink.
For permission errors, compare the effective UID and groups with the file's
ownership and mode. For `FailedMount`, check the Secret namespace, name,
and selected key. Directory projections refresh asynchronously; Secret
`subPath` mounts do not receive updates. Application reload behavior is
covered in [Secrets runtime behavior](../secrets/README.md#9-runtime-behavior-and-updates).

## References

- [Kubernetes Volumes](https://kubernetes.io/docs/concepts/storage/volumes/)
- [Kubernetes ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/)
- [Distribute credentials using Secrets](https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/)
- [Configure a security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/)

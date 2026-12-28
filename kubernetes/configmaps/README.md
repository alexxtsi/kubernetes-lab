# Kubernetes ConfigMaps

## 1. Overview

A ConfigMap is a Kubernetes resource used to store
non-sensitive application configuration separately
from the container image.

Containers consume configuration through environment variables
or mounted files without rebuilding the image.

Common use cases:

- Application settings
- Environment variables
- Log levels
- Application configuration files
- Feature flags
- External service URLs

ConfigMaps should not contain passwords, tokens,
or other sensitive information. Use Secrets instead.

## 2. Architecture

Without ConfigMaps, changing application configuration
may require rebuilding the container image.

With ConfigMaps, the same image can be used across
different environments with different configurations.

```mermaid
flowchart TD
    image["Container image<br/>(identical in every environment)"]

    image --> dev["Dev"]
    image --> staging["Staging"]
    image --> prod["Prod"]

    dev --> cmdev[("ConfigMap<br/>dev settings")]
    staging --> cmstaging[("ConfigMap<br/>staging settings")]
    prod --> cmprod[("ConfigMap<br/>prod settings")]
```

This separates application code from configuration.

## 3. ConfigMap Structure

Unlike many Kubernetes resources, ConfigMaps do not
have a `spec` section.

Configuration is stored under `data` or `binaryData`.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: work
data:
  APP_ENV: "development"
  LOG_LEVEL: "debug"
  APP_PORT: "8080"
```

Values under `data` are strings.

ConfigMaps are namespace-scoped resources.

A ConfigMap cannot contain more than 1 MiB of data.

| Field | Meaning |
| --- | --- |
| `metadata.name`, `metadata.namespace` | Identify the ConfigMap; Pod references must use the same namespace |
| `data` | UTF-8 string values; quote numeric and boolean-looking values |
| `binaryData` | Base64-encoded binary values; keys must not overlap with `data` |
| `immutable` | When `true`, prevents subsequent changes to data; use a replacement ConfigMap for changes |

Reference: [configmap.yaml](configmap.yaml).

## 4. Container Environment Variables

### Direct environment variables

Environment variables can be defined directly
inside a container specification.

```yaml
containers:
  - name: app
    image: busybox:1.37.0
    env:
      - name: APP_ENV
        value: "development"
      - name: LOG_LEVEL
        value: "debug"
```

The disadvantage is that configuration is coupled
to the Pod definition.

Example: [pod-env.yaml](pod-env.yaml)

## 5. Loading All ConfigMap Variables

The `envFrom` field allows a container to load
all suitable key-value pairs from a ConfigMap
as environment variables.

```yaml
envFrom:
  - configMapRef:
      name: app-config
```

Explicit `env` entries take precedence over duplicate keys from `envFrom`.
When several `envFrom` sources define the same key, the last source wins.
Use portable environment names such as `APP_ENV` to avoid differences
between Kubernetes versions and application runtimes.

The resulting container environment:

```text
APP_ENV=development
LOG_LEVEL=debug
APP_PORT=8080
```

### Architecture

```text
ConfigMap
    |
    | configMapRef
    v
Container Environment
    |
    v
Application
```

This approach is useful when the application needs
most or all of the ConfigMap values.

Example: [pod-envfrom.yaml](pod-envfrom.yaml)

## 6. Loading Specific ConfigMap Keys

The `configMapKeyRef` field allows a container to
select individual configuration values.

```yaml
env:
  - name: APPLICATION_LOG_LEVEL
    valueFrom:
      configMapKeyRef:
        name: app-config
        key: LOG_LEVEL
```

The environment variable name does not need to match
the original ConfigMap key.

Result:

```text
APPLICATION_LOG_LEVEL=debug
```

### envFrom vs configMapKeyRef

| Feature | envFrom | configMapKeyRef |
|---------|---------|-----------------|
| Import all keys | Yes | No |
| Select individual keys | No | Yes |
| Rename individual variables | No | Yes |
| Configuration granularity | Low | High |

Example: [pod-env-keyref.yaml](pod-env-keyref.yaml)

## 7. Storing Configuration Files

ConfigMaps can store complete configuration files,
not only individual settings.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-files
  namespace: work
data:
  app.conf: |
    port=8080
    log_level=debug
    environment=development

  logging.conf: |
    level=INFO
    format=json
```

The YAML `|` symbol preserves multiline content.

Each key represents a potential filename,
and its value represents the file content.

Example: [configmap-files.yaml](configmap-files.yaml)

## 8. ConfigMaps as Files Inside Containers

An application may require configuration files
instead of environment variables.

Kubernetes can expose ConfigMap data through
a ConfigMap-backed volume.

```text
ConfigMap
    |
    v
Pod Volume
    |
    v
Container Filesystem
    |
    +-- /etc/app-config/app.conf
    +-- /etc/app-config/logging.conf
```

The application reads these files using normal
filesystem operations.

For volume definitions, mount paths and subPath,
see [Volumes](../volumes/README.md).

References: [directory mount](pod-configmap-volume.yaml) and
[single-file mount](pod-configmap-subpath.yaml).

## 9. Updating ConfigMaps

ConfigMaps can be modified independently of Pods.

```bash
kubectl -n work edit configmap app-config
```

However, the update behavior depends on how the
container consumes the configuration.

### Environment variables

Environment variables are populated when the
container starts.

Updating the ConfigMap does not change environment
variables in an already running container.

The Pod should be recreated to receive the new values.

For a Deployment:

```bash
kubectl -n work rollout restart deployment <deployment-name>
```

### Configuration files

When ConfigMap data is mounted as a directory,
Kubernetes eventually updates the files.

This is not necessarily immediate.

```text
ConfigMap Updated
       |
       v
Kubelet detects change
       |
       v
Mounted files updated
       |
       v
Application reads new configuration
```

Updating a configuration file does not guarantee
that the application reloads its configuration.

The application must support reloading, watch the
file, or be restarted.

### Update behavior summary

| Consumption method | Automatic update |
|--------------------|------------------|
| Direct env | No |
| envFrom | No |
| configMapKeyRef | No |
| ConfigMap directory mount | Eventually |
| Single-file subPath mount | No |

See [Volumes](../volumes/README.md) for the
single-file mount explanation.

## 10. Creating ConfigMaps with kubectl

These commands are alternative creation methods. Local files `app.conf`
and `app.env` must exist for the file-based commands; they are not included
in this directory. `kubectl create` fails if the named resource already exists.

### From literal values

```bash
kubectl -n work create configmap app-config \
  --from-literal=APP_ENV=development \
  --from-literal=LOG_LEVEL=debug
```

### From a configuration file

```bash
kubectl -n work create configmap app-files \
  --from-file=app.conf
```

### From an environment file

```bash
kubectl -n work create configmap app-config \
  --from-env-file=app.env
```

### Generate a YAML manifest

```bash
kubectl -n work create configmap app-config \
  --from-literal=APP_ENV=development \
  --dry-run=client -o yaml
```

## 11. Reference Manifests and Operations

All resources use the `work` namespace. The namespace must exist before
applying the manifests; ConfigMaps must exist before their consumers start.
No namespace manifest is included.

| Manifest | Resource | Dependency |
| --- | --- | --- |
| [configmap.yaml](configmap.yaml) | ConfigMap `app-config` | None |
| [pod-env.yaml](pod-env.yaml) | Pod `configmap-env` | None; values are inline |
| [pod-envfrom.yaml](pod-envfrom.yaml) | Pod `configmap-envfrom` | `app-config` |
| [pod-env-keyref.yaml](pod-env-keyref.yaml) | Pod `configmap-env-keyref` | `app-config`, key `LOG_LEVEL` |
| [configmap-files.yaml](configmap-files.yaml) | ConfigMap `app-files` | None |
| [pod-configmap-volume.yaml](pod-configmap-volume.yaml) | Pod `configmap-volume` | `app-files` |
| [pod-configmap-subpath.yaml](pod-configmap-subpath.yaml) | Pod `configmap-subpath` | `app-files`, key `app.conf` |

The Pods use `busybox:1.37.0`, published for Linux amd64 and arm64,
and remain running for inspection. They do not run an application server
or interpret the configuration. `APP_PORT` is a configuration value;
it does not open a listening port.

### Apply configuration

Run from the repository root against the intended Kubernetes context.
Create `work` if it does not already exist.

```bash
kubectl config current-context
kubectl get namespace work
# Only when the namespace is absent:
kubectl create namespace work

kubectl apply -f kubernetes/configmaps/configmap.yaml -f kubernetes/configmaps/configmap-files.yaml
kubectl apply -f kubernetes/configmaps/pod-env.yaml -f kubernetes/configmaps/pod-envfrom.yaml -f kubernetes/configmaps/pod-env-keyref.yaml -f kubernetes/configmaps/pod-configmap-volume.yaml -f kubernetes/configmaps/pod-configmap-subpath.yaml
kubectl -n work wait --for=condition=Ready pod -l app.kubernetes.io/name=configmap-reference --timeout=120s
```

### Verify configuration

```bash
kubectl -n work get configmap app-config app-files
kubectl -n work exec configmap-env -- printenv APP_ENV LOG_LEVEL APP_PORT
kubectl -n work exec configmap-envfrom -- printenv APP_ENV LOG_LEVEL APP_PORT
kubectl -n work exec configmap-env-keyref -- printenv APPLICATION_LOG_LEVEL
kubectl -n work exec configmap-volume -- ls -la /etc/app-config
kubectl -n work exec configmap-volume -- cat /etc/app-config/app.conf /etc/app-config/logging.conf
kubectl -n work exec configmap-subpath -- cat /etc/app.conf
```

The first two environment commands return `development`, `debug`, and
`8080`; the selected-key command returns `debug`. File contents match
`app-files.data`. File locations and mount semantics are described in
[Volumes](../volumes/README.md).

### Apply updates

Edit the ConfigMap YAML and reapply the corresponding file. Directory-mounted
content propagates asynchronously; reopen the file to read the new content.
Environment variables and subPath-mounted content require Pod recreation
for a predictable refresh. These standalone Pods have no controller to
replace them automatically. For example:

```bash
kubectl apply -f kubernetes/configmaps/configmap.yaml
kubectl -n work delete pod configmap-envfrom
kubectl apply -f kubernetes/configmaps/pod-envfrom.yaml
kubectl -n work wait --for=condition=Ready pod/configmap-envfrom --timeout=120s
kubectl -n work exec configmap-envfrom -- printenv APP_ENV LOG_LEVEL APP_PORT
```

Recreation interrupts the Pod. Changes to inline `env` or mount definitions
also generally require replacement because these Pod fields are immutable.

### Remove reference resources

```bash
kubectl delete -f kubernetes/configmaps/pod-env.yaml -f kubernetes/configmaps/pod-envfrom.yaml -f kubernetes/configmaps/pod-env-keyref.yaml -f kubernetes/configmaps/pod-configmap-volume.yaml -f kubernetes/configmaps/pod-configmap-subpath.yaml
kubectl delete -f kubernetes/configmaps/configmap.yaml -f kubernetes/configmaps/configmap-files.yaml
```

Remove the ConfigMaps only when no other workloads depend on them.

## 12. Troubleshooting

| Problem | Possible reason |
|---------|-----------------|
| CreateContainerConfigError | Missing ConfigMap or required key |
| FailedMount | Missing ConfigMap referenced by a volume |
| Old environment variables | Pod was not recreated |
| Old mounted configuration | Propagation delay or subPath |
| Application ignores new configuration | Application has not reloaded |
| Original directory files disappear | Volume mount hides existing files |

For startup failures, inspect events and confirm the referenced name and key:

```bash
kubectl -n work describe pod configmap-env-keyref
kubectl -n work describe pod configmap-volume
kubectl -n work get configmap app-config app-files -o yaml
```

References are required by default. A missing ConfigMap or selected key
prevents the dependent container from starting. Set `optional: true` only
when the application explicitly supports absent configuration.

## 13. Operational Considerations

- Keep sensitive values out of ConfigMaps; use Secrets and appropriate access controls.
- Prefer explicit key references when a container needs only a subset of configuration.
- Use versioned ConfigMap names or immutable ConfigMaps when configuration changes must be tied to workload revisions.
- Plan application reloads independently of mounted-file propagation.
- Keep configuration within the size limit; ConfigMaps are not a bulk file store.

## References

- [Kubernetes ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/)
- [Configure a Pod to Use a ConfigMap](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/)
- [BusyBox official image architectures](https://github.com/docker-library/official-images/blob/master/library/busybox)

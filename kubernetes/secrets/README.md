# Kubernetes Secrets

The manifests in this directory use fictional credentials or explicit placeholders.
The `*.example.yaml` Secret templates and `pod-imagepullsecret.yaml` cannot
be used as-is. Apply only the explicitly listed files in
[Reference operations](#reference-operations), never the entire directory.

## 1. Overview

A Secret is a Kubernetes API resource designed to store
and distribute sensitive application data independently
of container images and application code.

Common use cases:

- Database credentials
- API tokens
- Authentication credentials
- TLS certificates and private keys
- Container registry credentials
- Sensitive configuration files

Secrets are namespace-scoped resources.

The maximum size of an individual Secret is 1 MiB.

### Secrets vs ConfigMaps

| Feature | ConfigMap | Secret |
|---|---|---|
| Primary purpose | Application configuration | Sensitive data |
| Resource kind | ConfigMap | Secret |
| Base64-encoded data | Optional binaryData | data |
| Environment variables | Supported | Supported |
| Volume mounts | Supported | Supported |
| Resource types | No | Yes |
| Encryption at rest | Requires configuration | Requires configuration |

Base64 encoding must not be confused with encryption.

For non-sensitive configuration, see
[ConfigMaps](../configmaps/README.md).

## 2. Architecture
```mermaid
flowchart TD
    api["Kubernetes API"] --> secret[("Secret")]

    secret --> env["env<br/>(secretKeyRef, envFrom)"]
    secret --> vol["volume"]
    secret --> pull["imagePullSecrets"]

    env --> container["Container"]
    vol --> fs["Filesystem"]
    pull --> kubelet["Kubelet"]

    container --> app["Application<br/>credentials"]
    fs --> files["Configuration<br/>files"]
    kubelet --> registry["Registry<br/>authentication"]
```

A Secret can be created independently of the workloads
that consume it.

Multiple workloads within the same namespace can
reference the same Secret.

## 3. Creating Secrets

### From literal values

```bash
kubectl -n work create secret generic app-secret \
  --from-literal=username=demo-user \
  --from-literal=password=demo-password
```

The `generic` subcommand creates an Opaque Secret.

The values above are intentionally non-sensitive
reference values.

Avoid passing real credentials through command-line
arguments because they may appear in shell history.

### From files

```bash
kubectl -n work create secret generic app-credentials \
  --from-file=username=kubernetes/secrets/.local/username.txt \
  --from-file=password=kubernetes/secrets/.local/password.txt
```

These commands require locally prepared input files; they are not included
in the repository. The file contents become Secret values.

The key can be explicitly defined independently
of the source filename.

When creating files containing credentials, consider
whether a trailing newline should be included.

### From environment files

```bash
kubectl -n work create secret generic app-secret \
  --from-env-file=kubernetes/secrets/.local/credentials.env
```

Example file format:

```text
username=demo-user
password=demo-password
```

Files containing actual credentials must not be
committed to version control.

### Generate a manifest

```bash
kubectl -n work create secret generic app-secret \
  --from-literal=username=demo-user \
  --from-literal=password=demo-password \
  --dry-run=client -o yaml
```

This generates the YAML representation without
creating the resource.

## 4. Declarative Configuration

A Secret does not have a `spec` section.

Secret values are defined using `data` or `stringData`.

### 4.1 data

The `data` field requires Base64-encoded values.

Encoding:

```bash
printf '%s' 'demo-user' | base64
```

Decoding:

```bash
printf '%s' 'ZGVtby11c2Vy' | base64 --decode
```

Example manifest:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret-data
  namespace: work
type: Opaque
data:
  username: ZGVtby11c2Vy
  password: ZGVtby1wYXNzd29yZA==
```

Base64 provides a representation of binary data
as text. It does not provide confidentiality.

Reference: [01-secret-data.yaml](01-secret-data.yaml)

### 4.2 stringData

The `stringData` field accepts unencoded strings.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret
  namespace: work
type: Opaque
stringData:
  username: "demo-user"
  password: "demo-password"
```

The Kubernetes API converts these values into
the `data` field.

The stored representation can be inspected by listing keys without values:

```bash
kubectl -n work get secret app-secret \
  -o go-template='{{range $key, $value := .data}}{{printf "%s\n" $key}}{{end}}'
```

The API returns `data`, not `stringData`. Full YAML or JSON output would
include encoded credentials; the command above prints only key names.

Reference:
[02-secret-stringdata.yaml](02-secret-stringdata.yaml)

### 4.3 Combining data and stringData

Both fields can exist in the same manifest.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret-mixed
  namespace: work
type: Opaque
data:
  username: ZGVtby11c2Vy
stringData:
  username: "override-user"
  password: "demo-password"
```

If a key appears in both fields, the value from
`stringData` takes precedence.

The resulting username is `override-user`.

```text
data                stringData
  |                      |
  +----------+-----------+
             |
       Kubernetes API
             |
       Merged data map
```

Note that stringData has limitations when used
with server-side apply.

Reference: [03-secret-mixed.yaml](03-secret-mixed.yaml)

## 5. Secret Types

Kubernetes provides predefined Secret types
for specific use cases.

| Type | Purpose |
|---|---|
| Opaque | Arbitrary sensitive data |
| kubernetes.io/tls | TLS certificates and keys |
| kubernetes.io/dockerconfigjson | Registry credentials |
| kubernetes.io/dockercfg | Legacy registry credentials |
| kubernetes.io/basic-auth | Basic authentication |
| kubernetes.io/ssh-auth | SSH authentication |
| kubernetes.io/service-account-token | Service account tokens |
| bootstrap.kubernetes.io/token | Bootstrap authentication |

### TLS Secrets

TLS Secrets contain a certificate and its
associated private key.

Required keys:

- tls.crt
- tls.key

The following procedure is documentation only. It generates a self-signed
demonstration certificate locally when explicitly run by the operator.
Keep generated material in the ignored `.local/` directory; never commit it.
The certificate is not publicly trusted.

Run from the repository root with namespace `work` already present:

```bash
umask 077
mkdir -p kubernetes/secrets/.local
tls_dir=$(mktemp -d kubernetes/secrets/.local/tls.XXXXXX)
openssl req -x509 -nodes \
  -newkey rsa:2048 \
  -keyout "$tls_dir/tls.key" \
  -out "$tls_dir/tls.crt" \
  -days 30 \
  -subj "/CN=app.example.com" \
  -addext "subjectAltName=DNS:app.example.com"
```

Create the Secret:

```bash
kubectl -n work create secret tls app-tls \
  --cert="$tls_dir/tls.crt" \
  --key="$tls_dir/tls.key"
```

After successful creation, remove only the generated demonstration files:

```bash
rm -- "$tls_dir/tls.key" "$tls_dir/tls.crt"
rmdir -- "$tls_dir"
```

Resource structure:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-tls
  namespace: work
type: kubernetes.io/tls
data:
  tls.crt: "<BASE64_CERTIFICATE>"
  tls.key: "<BASE64_PRIVATE_KEY>"
```

The placeholders must be replaced before applying
this manifest.

Typical consumers include Ingress controllers
and applications terminating TLS connections.

Kubernetes checks the presence of the required
keys but does not fully validate certificate
correctness through the Secret type alone.

Reference:
[04-secret-tls.example.yaml](04-secret-tls.example.yaml)

## 6. Container Registry Secrets

Private container registries require authentication
before the kubelet can pull protected images.

The `kubernetes.io/dockerconfigjson` type stores
Docker-compatible registry authentication data.

Create a Secret from a dedicated, locally prepared registry configuration
file. Do not copy a personal Docker configuration into the repository.
Place the dedicated file in the ignored `.local/` directory with mode `0600`:

```bash
kubectl -n work create secret generic registry-secret \
  --from-file=.dockerconfigjson=kubernetes/secrets/.local/dockerconfig.json \
  --type=kubernetes.io/dockerconfigjson
```

The Docker configuration must contain usable
authentication data, rather than only references
to an external credential helper.

Resource structure:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: registry-secret
  namespace: work
type: kubernetes.io/dockerconfigjson
data:
  .dockerconfigjson: "<BASE64_DOCKER_CONFIG_JSON>"
```

The decoded `.dockerconfigjson` value has this JSON structure:

```json
{
  "auths": {
    "registry.example.com": {
      "auth": "<BASE64_USERNAME_COLON_PASSWORD>"
    }
  }
}
```

`auth` is Base64 of `username:password`, not encryption. The complete JSON
file is then Base64-encoded for the Secret's `data[".dockerconfigjson"]`;
`kubectl create secret generic --from-file` performs that outer encoding.
The registry host must match the image registry. Both placeholders require
replacement; valid JSON alone does not prove that credentials authenticate.
Do not place real values in the tracked template or print them to verify it.

### imagePullSecrets

A Pod references registry authentication at
the Pod specification level.

```yaml
spec:
  imagePullSecrets:
    - name: registry-secret

  containers:
    - name: app
      image: registry.example.com/private/app:1.0
```

The Secret must exist in the same namespace
as the Pod.

```text
Pod scheduled
      |
    Kubelet
      |
Registry Secret
      |
Registry authentication
      |
   Image pull
      |
Container starts
```

The registry credentials are not automatically
injected into the application container.

`registry.example.com/private/app:1.0` is a placeholder image, not an available
reference container. Before use, provide a matching `registry-secret` and
an accessible private image compatible with the node architecture. Edit an
ignored local copy of `pod-imagepullsecret.yaml`; the container uses the
selected image's own entrypoint. Registry reachability, authorization,
and image availability must all succeed independently of schema validation.

References:

- [05-secret-dockerconfigjson.example.yaml](05-secret-dockerconfigjson.example.yaml)
- [pod-imagepullsecret.yaml](pod-imagepullsecret.yaml)

## 7. Secrets as Environment Variables

### 7.1 Individual Secret keys

The `secretKeyRef` field references a specific
key within a Secret.

```yaml
containers:
  - name: app
    image: busybox:1.37.0
    env:
      - name: DB_USERNAME
        valueFrom:
          secretKeyRef:
            name: app-secret
            key: username

      - name: DB_PASSWORD
        valueFrom:
          secretKeyRef:
            name: app-secret
            key: password
```

The environment variable name can differ
from the Secret key.

Reference:
[pod-secret-env.yaml](pod-secret-env.yaml)

### 7.2 Importing all Secret keys

The `envFrom` field imports the Secret's
key-value pairs as environment variables.

```yaml
containers:
  - name: app
    image: busybox:1.37.0
    envFrom:
      - secretRef:
          name: app-secret
```

The resulting environment variables are named
`username` and `password`.

### Comparison

| Feature | secretKeyRef | secretRef |
|---|---|---|
| Select individual keys | Yes | No |
| Import all keys | No | Yes |
| Rename individual variables | Yes | No |
| Granular credential exposure | Yes | No |

Prefer individual key references when a container
requires only a subset of the available credentials.

Reference:
[pod-secret-envfrom.yaml](pod-secret-envfrom.yaml)

## 8. Secrets as Configuration Files

Secrets can contain complete files.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret-files
  namespace: work
type: Opaque
stringData:
  credentials.conf: |
    username=demo-user
    password=demo-password
```

A Secret-backed volume exposes each selected key
as a file inside the container filesystem.

```text
Secret
  |
  +-- credentials.conf
           |
      Secret volume
           |
      Container
           |
      /etc/app-secrets/credentials.conf
```

The application can access the credential through
ordinary filesystem operations.

For volume definitions, mount paths, permissions,
and file selection, see
[Volumes](../volumes/README.md#secret-volumes).

References:

- [secret-files.yaml](secret-files.yaml)
- [pod-secret-volume.yaml](pod-secret-volume.yaml)

## 9. Runtime Behavior and Updates

Updating a Secret does not produce identical
behavior across all consumption methods.

| Consumption method | Automatic update |
|---|---|
| secretKeyRef | No |
| envFrom.secretRef | No |
| Secret directory mount | Eventually |
| Secret subPath mount | No |

### Environment variables

The container receives the Secret values at startup.

Running processes do not automatically receive
updated environment variables.

For Deployment-managed Pods:

```bash
kubectl -n work rollout restart deployment <deployment-name>
```

### Volume mounts

The kubelet eventually updates files exposed through
a normal Secret volume mount.

The application must support reading or reloading
the updated content.

Single-file mounts using subPath do not receive
automatic Secret updates.

### Immutable Secrets

Secrets can be marked as immutable:

```yaml
immutable: true
```

After this setting is enabled, the Secret data
cannot be modified.

Credential rotation requires creating a replacement
Secret and updating the consuming workloads,
or deleting and recreating the resource with
appropriate workload recreation.

## 10. Security Considerations

### Encoding is not encryption

Anyone who obtains a Base64-encoded Secret value
can decode it.

Base64 does not provide confidentiality.

### Encryption at rest

Unless encryption at rest is configured, Kubernetes
Secrets are stored unencrypted in the underlying
etcd datastore.

The cluster configuration determines how Secret
data is protected at rest.

### Role-Based Access Control (RBAC)

Restrict Secret access according to the principle
of least privilege.

Permissions to get, list, or watch Secrets may
expose their contents.

Permissions to create workloads can also provide
indirect access to Secrets within a namespace.

### Container exposure

Only expose credentials to containers that
require them.

Avoid printing credentials into application logs,
debugging output, or monitoring systems.

Environment variables may be exposed through
process inspection, debugging tools, or crash reports.

Mounted files provide another consumption mechanism
but still require appropriate access controls.

### Version control

Never commit real credentials, even if encoded
in Base64.

This includes:

- Passwords and tokens
- Private keys
- Docker authentication files
- Credential environment files
- Generated Secret manifests

Reference manifests must use fictional values
or explicit placeholders.

The directory's `.gitignore` excludes `.local/`, private-key files, named
credential input files, and `*.generated.yaml`. Store generated Secret YAML
and customized registry Pod manifests under `.local/`. Ignore rules do not
protect files already tracked or prevent `git add -f`; inspect staged paths
before committing. Do not store real credentials in the reference YAML files.

### Credential management and rotation

Production environments may use additional
Secret management solutions:

- HashiCorp Vault
- External Secrets Operator
- Secrets Store CSI Driver
- SOPS
- Sealed Secrets

These solutions address different aspects of
credential storage, distribution, and GitOps.

Kubernetes Secrets alone are not a complete
credential management solution.

## 11. Operational Commands

List Secret resources:

```bash
kubectl -n work get secrets
```

Inspect metadata and keys:

```bash
kubectl -n work describe secret app-secret
```

Check whether the current identity can read Secrets:

```bash
kubectl -n work auth can-i get secrets
```

Inspect a Secret's type:

```bash
kubectl -n work get secret app-secret \
  -o jsonpath='{.type}'
```

Decode only the fixed fictional reference value locally:

```bash
printf '%s' 'ZGVtby11c2Vy' | base64 --decode
```

Decoding commands should only be used in authorized
environments. Avoid displaying actual production
credentials.

## 12. Troubleshooting

| Symptom | Possible cause |
|---|---|
| CreateContainerConfigError | Missing Secret or required key |
| FailedMount | Missing Secret or invalid volume configuration |
| ImagePullBackOff | Image access or registry authentication failure |
| Invalid value for data | Incorrect Base64 encoding |
| Forbidden | Insufficient RBAC permissions |
| Old environment values | Container has not restarted |
| Old mounted credentials | Propagation delay or subPath mount |
| Authentication failure | Incorrect or expired credentials |

Inspect Pod events:

```bash
kubectl -n work describe pod <pod-name>

kubectl -n work get events --sort-by=.metadata.creationTimestamp
```

Verify that Secret references, required keys,
and workloads exist in the expected namespace.

## Reference Operations

All reference resources use namespace `work`, which must already exist.
Commands are intended to be run from the repository root against an explicitly
selected context. Creation examples elsewhere in this document are alternatives
to applying the corresponding manifests; `kubectl create` fails if the name
already exists.

| File | Resource | Dependency / status |
| --- | --- | --- |
| [01-secret-data.yaml](01-secret-data.yaml) | Secret `app-secret-data` | Deployable; fictional Base64 values |
| [02-secret-stringdata.yaml](02-secret-stringdata.yaml) | Secret `app-secret` | Deployable; fictional string values |
| [03-secret-mixed.yaml](03-secret-mixed.yaml) | Secret `app-secret-mixed` | Deployable; `stringData.username` overrides `data.username` |
| [secret-files.yaml](secret-files.yaml) | Secret `app-secret-files` | Deployable; fictional `credentials.conf` |
| [pod-secret-env.yaml](pod-secret-env.yaml) | Pod `secret-env` | `app-secret`: `username`, `password` |
| [pod-secret-envfrom.yaml](pod-secret-envfrom.yaml) | Pod `secret-envfrom` | `app-secret`: imports all keys |
| [pod-secret-volume.yaml](pod-secret-volume.yaml) | Pod `secret-volume` | `app-secret-files`: `credentials.conf` |
| [04-secret-tls.example.yaml](04-secret-tls.example.yaml) | Secret `app-tls` | Placeholder template; invalid Base64 until replaced |
| [05-secret-dockerconfigjson.example.yaml](05-secret-dockerconfigjson.example.yaml) | Secret `registry-secret` | Placeholder template; invalid Base64 until replaced |
| [pod-imagepullsecret.yaml](pod-imagepullsecret.yaml) | Pod `secret-imagepull` | Placeholder image; requires actual `registry-secret` and private image |

The three inspection Pods use `busybox:1.37.0`, run as UID/GID 1000, and
remain available without printing credentials. Service account token
mounting is disabled because these containers do not access the Kubernetes API.
For file permissions, see [Secret volumes](../volumes/README.md#secret-volumes).

### Application order

Apply the fictional Secrets first, then their consumers. Do not apply this
directory recursively or use a wildcard that includes placeholder templates.

```bash
kubectl apply -f kubernetes/secrets/01-secret-data.yaml -f kubernetes/secrets/02-secret-stringdata.yaml -f kubernetes/secrets/03-secret-mixed.yaml -f kubernetes/secrets/secret-files.yaml
kubectl apply -f kubernetes/secrets/pod-secret-env.yaml -f kubernetes/secrets/pod-secret-envfrom.yaml -f kubernetes/secrets/pod-secret-volume.yaml
kubectl -n work wait --for=condition=Ready pod -l app.kubernetes.io/name=secret-reference --timeout=120s
```

TLS and registry setup are separate procedures described above. Only after
preparing an actual registry Secret and replacing the image in a local copy:

```bash
kubectl apply -f kubernetes/secrets/.local/pod-imagepullsecret.yaml
```

### Verification without displaying credentials

These commands report key names, presence, ownership, and mode rather than
Secret values. A successful `test` exits with status zero and prints nothing.
Do not enable shell tracing (`set -x`) for credential operations.

```bash
kubectl -n work describe secret app-secret
kubectl -n work get secret app-secret-mixed -o go-template='{{range $key, $value := .data}}{{printf "%s\n" $key}}{{end}}'
kubectl -n work exec secret-env -- sh -c 'test -n "$DB_USERNAME" && test -n "$DB_PASSWORD"'
kubectl -n work exec secret-envfrom -- sh -c 'test -n "$username" && test -n "$password"'
kubectl -n work exec secret-volume -- sh -c 'test -s /etc/app-secrets/credentials.conf && test -r /etc/app-secrets/credentials.conf && test ! -w /etc/app-secrets/credentials.conf'
kubectl -n work exec secret-volume -- stat -L -c '%a %u:%g' /etc/app-secrets/credentials.conf
```

The expected file mode and ownership are `440 0:1000` on Linux. Presence
checks do not prove that credentials authenticate to an external service.
The mixed example's effective username is the fictional `override-user`;
local validation can verify this merge without displaying cluster data.

### Updates and cleanup

Reapply the changed Secret manifest. Recreate standalone environment-variable
consumers to refresh values; these Pods have no controller to replace them.
For example, delete `secret-env`, reapply `pod-secret-env.yaml`, and wait for
readiness. Directory-mounted files update asynchronously and applications
must reopen or reload them. See [Runtime behavior](#9-runtime-behavior-and-updates).

Remove consumers before deleting their shared Secrets:

```bash
kubectl delete -f kubernetes/secrets/pod-secret-env.yaml -f kubernetes/secrets/pod-secret-envfrom.yaml -f kubernetes/secrets/pod-secret-volume.yaml
kubectl delete -f kubernetes/secrets/01-secret-data.yaml -f kubernetes/secrets/02-secret-stringdata.yaml -f kubernetes/secrets/03-secret-mixed.yaml -f kubernetes/secrets/secret-files.yaml
```

Only if the optional TLS and registry resources were created for this reference
and have no other consumers:

```bash
kubectl -n work delete pod secret-imagepull --ignore-not-found
kubectl -n work delete secret app-tls registry-secret --ignore-not-found
```

Remove dedicated local credential inputs and generated artifacts when no
longer needed; do not delete unrelated authentication files or namespace `work`.

## 13. Related Documentation

- [ConfigMaps](../configmaps/README.md)
- [Volumes](../volumes/README.md)
- [Pods](../pods/README.md)

## References

- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [Managing Secrets using kubectl](https://kubernetes.io/docs/tasks/configmap-secret/managing-secret-using-kubectl/)
- [Managing Secrets using configuration files](https://kubernetes.io/docs/tasks/configmap-secret/managing-secret-using-config-file/)
- [Good practices for Kubernetes Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices/)
- [Pulling images from private registries](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/)
- [Artur Kryukov - Kubernetes Secrets](https://www.youtube.com/watch?v=cQkBhGl_hDI)

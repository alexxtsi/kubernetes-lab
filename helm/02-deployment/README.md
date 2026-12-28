# 02 · Deployment Templates and Values

[Helm introduction](../README.md) · [01 · Chart basics](../01-chart-basics/README.md) · [03 · Service and Ingress](../03-networking/README.md)

In step 01 the Deployment always started two Pods. Now I can change the replica count, image, probes, and resource settings without editing the [Deployment template](openresty-alex/templates/deployment.yaml).

## Render the chart

```bash
cd ~/projects/k8s/helm/02-deployment
helm lint ./openresty-alex --strict
helm template app ./openresty-alex --show-only templates/deployment.yaml
helm template app ./openresty-alex --set application.replicaCount=3 --show-only templates/deployment.yaml
```

Look for `replicas: 2` in the first render and `replicas: 3` in the second. The template reads `.Values.application.replicaCount`, so a top-level `--set replicaCount=3` has no effect.

## Where the values live

| File | Purpose |
| --- | --- |
| [openresty-alex/values.yaml](openresty-alex/values.yaml) | Defaults shipped with the chart |
| [my-values.yaml](my-values.yaml) | Local overrides, kept outside the packaged chart |
| [app.yaml](app.yaml) | Rendered example for release `app` with the local overrides |

The chart groups Deployment settings under `application`. The naming helpers still read `nameOverride` and `fullnameOverride` at the top level. The Service and Ingress have their own top-level sections.

```yaml
application:
  reloader: false
  replicaCount: 2
  revisionHistoryLimit: 3
  podAnnotations: {}
  imagePullSecrets: []
  image:
    repository: openresty/openresty
    pullPolicy: IfNotPresent
    tag: ""
  probes:
    livenessProbe:
      httpGet:
        path: /
        port: http
    readinessProbe:
      httpGet:
        path: /
        port: http
  resources: {}
```

## Match the Deployment to its Pods

The Deployment selector and Pod labels use the same [selectorLabels helper](openresty-alex/templates/_helpers.tpl). For release `app`, both contain `app.kubernetes.io/name: openresty-alex` and `app.kubernetes.io/instance: app`.

```gotemplate
spec:
  replicas: {{ .Values.application.replicaCount }}
  revisionHistoryLimit: {{ .Values.application.revisionHistoryLimit }}
  selector:
    matchLabels:
      {{- include "openresty-alex.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      {{- with .Values.application.podAnnotations }}
      annotations:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      labels:
        {{- include "openresty-alex.selectorLabels" . | nindent 8 }}
```

`revisionHistoryLimit` controls how many old ReplicaSets the Deployment keeps. Helm tracks release revisions separately. If you installed step 01 on RKE2, use a fresh namespace for this version because the Deployment selector is immutable.

## Configure the container

The image tag falls back to `centos-rpm` when `application.image.tag` is empty. The container listens on port 80, named `http`. Both probes use that name.

```gotemplate
          image: "{{ .Values.application.image.repository }}:{{ .Values.application.image.tag | default "centos-rpm" }}"
          imagePullPolicy: {{ .Values.application.image.pullPolicy }}
```

The template handles probes and resources differently.

```gotemplate
          {{- with .Values.application.probes }}
          {{- toYaml . | nindent 10 }}
          {{- end }}
          {{- with .Values.application.resources }}
          resources:
            {{- toYaml . | nindent 12 }}
          {{- end }}
```

- `with` skips an empty map or list. Inside the block, `.` refers to the selected value.
- `toYaml` converts that value to YAML. `nindent` starts a new line and indents each line.
- The two probe keys belong directly under the container. There is no `probes:` wrapper in the rendered manifest. Keep `path` and `port` inside each `httpGet` block.
- Resource requests and limits belong under `resources:`, so their contents sit two spaces deeper. The default empty map omits the entire block.

## Compare defaults and overrides

```bash
helm lint ./openresty-alex --strict -f my-values.yaml
helm template app ./openresty-alex -f my-values.yaml | diff -u app.yaml -
```

An empty diff means the render matches the saved example.

| Setting | Default | With `my-values.yaml` |
| --- | --- | --- |
| Deployment name | `app-openresty-alex` | `alexs-app` |
| Probe path | `/` | `/index.html` |
| Initial delay / period | Kubernetes defaults | 5 seconds / 15 seconds |
| CPU request / limit | Omitted | `0.1` / `0.2` |
| Memory request / limit | Omitted | `200Mi` / `400Mi` |
| Reloader annotations | Omitted | Included |

The override enables Reloader annotations. The explicit ConfigMap name is still `openresty`, while the mounted ConfigMaps are `alexs-app-html` and `alexs-app-conf`. Check that annotation before relying on named reloads.

Try a Pod annotation and a registry Secret reference without saving either in the chart.

```bash
helm template app ./openresty-alex --show-only templates/deployment.yaml \
  --set-string application.podAnnotations.environment=lab \
  --set 'application.imagePullSecrets[0].name=registry-creds'
```

Look for `environment: lab` under Pod metadata and `imagePullSecrets` under the Pod spec. The Secret would need to exist in the target namespace for a private image pull.

**Next step** — The [Service](openresty-alex/templates/service.yaml) still selects `k8s-app: openresty`, and the Ingress points to a fixed backend. [Step 03](../03-networking/README.md) connects both to the new Deployment.

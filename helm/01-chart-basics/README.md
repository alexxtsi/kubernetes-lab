# 01 · Chart Creation, Helpers and Metadata

[Helm introduction](../README.md) · [Chart files](openresty-alex/) · [Original manifests](../base-application/)

The [plain Deployment](../base-application/deployment.yaml) has a fixed name, `openresty`. In this step I use the Helm release name to generate resource names, share labels between the Deployment and Service, and make the Reloader annotations optional.

## See the result first

Run these commands from the Helm directory. The examples use Helm 4.3.2 and work without a cluster.

```bash
cd ~/projects/k8s/helm/01-chart-basics
helm lint ./openresty-alex
helm template app ./openresty-alex --show-only templates/deployment.yaml
```

Here `app` is the release name and `openresty-alex` is the chart name. Look at the top of the rendered Deployment.

```yaml
kind: Deployment
apiVersion: apps/v1
metadata:
  name: app-openresty-alex
  labels:
    helm.sh/chart: openresty-alex-0.1.0
    app.kubernetes.io/name: openresty-alex
    app.kubernetes.io/instance: app
    app.kubernetes.io/version: "1.16.0"
    app.kubernetes.io/managed-by: Helm
```

Keep the shell in `01-chart-basics/` for the remaining examples.

## How I set up the chart

I started with `helm create openresty-alex`. The chart is already here, so running that command again could overwrite the edited templates.

1. I removed the generated tests, HorizontalPodAutoscaler, and ServiceAccount templates.
2. I moved the generated Deployment, Service, and Ingress to [old-templates/](old-templates/) and added `-orig` to each filename. Helm ignores these files because they sit outside the chart.
3. I copied the five YAML files from [base-application/](../base-application/) into [templates/](openresty-alex/templates/). I kept the generated helpers, notes, and optional HTTPRoute.

Compare [deployment-orig.yaml](old-templates/deployment-orig.yaml) with [deployment.yaml](openresty-alex/templates/deployment.yaml) to see which pieces I reused.

<details>
<summary>Recreate the starting files in a temporary directory</summary>

Run this Bash block from `01-chart-basics/`. It leaves your working chart untouched. The new copy contains the plain manifests before the metadata edits.

```bash
(
  set -e
  source_dir="$PWD/../base-application"
  scratch=$(mktemp -d)
  cd "$scratch"
  helm create openresty-alex
  mkdir old-templates unused
  cd openresty-alex/templates
  mv tests hpa.yaml serviceaccount.yaml ../../unused/
  for resource in deployment service ingress; do
    mv "$resource.yaml" "../../old-templates/$resource-orig.yaml"
  done
  cp "$source_dir"/*.yaml .
  echo "$scratch"
)
```

</details>

### Chart metadata

[Chart.yaml](openresty-alex/Chart.yaml) describes the package. The chart uses `apiVersion: v2` and `type: application`.

| Field | Current value | Where it appears |
| --- | --- | --- |
| `name` | `openresty-alex` | Default application name and chart label |
| `version` | `0.1.0` | Chart label and package filename |
| `appVersion` | `"1.16.0"` | Application version label |

The generated `appVersion` is still a placeholder. The Deployment currently runs `openresty/openresty:centos-rpm`. Changing the version label alone won’t change that image.

## Generate resource names

[\_helpers.tpl](openresty-alex/templates/_helpers.tpl) contains named templates. For example, this helper selects the application name.

```gotemplate
{{- define "openresty-alex.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}
```

- `.Chart.Name` comes from `Chart.yaml`. `.Values.nameOverride` comes from [values.yaml](openresty-alex/values.yaml) or a command-line override.
- `default` falls back to the chart name when the override is empty.
- The pipeline passes the result to `trunc 63`, then `trimSuffix "-"` removes a trailing hyphen.

The Deployment calls the `fullname` helper with `include`. The dot passes the current context, including `.Release.Name`, `.Chart`, and `.Values`.

```gotemplate
metadata:
  name: {{ include "openresty-alex.fullname" . }}
  labels:
    {{- include "openresty-alex.labels" . | nindent 4 }}
```

By default, `fullname` joins the release and application names. If the release name already contains the application name, the helper uses the release name alone. The [Service](openresty-alex/templates/service.yaml) adds `-srv` to the result.

| Release | Override | Deployment | Service |
| --- | --- | --- | --- |
| `app` | None | `app-openresty-alex` | `app-openresty-alex-srv` |
| `app` | `nameOverride=web` | `app-web` | `app-web-srv` |
| `app` | `fullnameOverride=web` | `web` | `web-srv` |
| `openresty-alex` | None | `openresty-alex` | `openresty-alex-srv` |

Try changing just the name and inspect the Service.

```bash
helm template app ./openresty-alex --set nameOverride=web --show-only templates/service.yaml
```

## Share labels

Both resources call `openresty-alex.labels`. It uses `openresty-alex.chart` for the chart name and version, and `openresty-alex.selectorLabels` for the application and release names. The helper also adds the quoted app version and `.Release.Service`, which renders as `Helm`.

The leading dash in `{{-` trims preceding whitespace. Then `nindent 4` starts a new line and indents each label by four spaces under `metadata.labels`.

**Which Pods receive traffic?** The Service selector still matches `k8s-app: openresty` on the Pod template. Labels on the Deployment itself don’t select Pods. The Ingress name and Pod selector are still fixed, so use a separate namespace for each installation at this stage.

## Toggle Reloader annotations

The default in `values.yaml` is `application.reloader: false`. Helm skips this block in the Deployment until the value is true.

```gotemplate
  {{- if .Values.application.reloader }}
  annotations:
    reloader.stakater.com/auto: "true"
    configmap.reloader.stakater.com/reload: "openresty"
  {{- end }}
```

Preview the change without editing the defaults.

```bash
helm template app ./openresty-alex --set application.reloader=true --show-only templates/deployment.yaml
```

This only adds annotations. Reloader must already be running to act on them. The explicit name `openresty` doesn’t match either mounted ConfigMap, `app-openresty-alex-conf` or `app-openresty-alex-html` for release `app`. Check that setting before relying on named reloads.

### Reuse overrides from a file

Create `my-values.yaml` beside the chart directory.

```yaml
fullnameOverride: web
application:
  reloader: true
```

```bash
helm template app ./openresty-alex -f my-values.yaml --debug > app.yaml
```

Open `app.yaml` and look for Deployment `web`, Service `web-srv`, ConfigMaps `web-html` and `web-conf`, and both annotations. The replica count stays at two because the Deployment still hard-codes `spec.replicas`.

## Optional check on RKE2

The commands below use the chart defaults, release `app`, and a dedicated namespace named `openresty-01`. Confirm the current context is `RKE2` before installing.

```bash
kubectl config current-context
helm install app ./openresty-alex --namespace openresty-01 --create-namespace
helm list -n openresty-01
kubectl get deployment,service,pods -n openresty-01
```

The [Ingress](openresty-alex/templates/ingress.yaml) still points to `openresty`, and the generated [NOTES.txt](openresty-alex/templates/NOTES.txt) looks for Pod labels that haven’t been added yet. Once the Pods are ready, forward the actual Service port and open [localhost:8080](http://localhost:8080).

```bash
kubectl port-forward -n openresty-01 service/app-openresty-alex-srv 8080:80
```

Press **Ctrl+C** to stop forwarding. Remove the release when finished.

```bash
helm uninstall app -n openresty-01
```

**Next step** — Move the replica count and container image into `values.yaml` and connect them to the Deployment spec.

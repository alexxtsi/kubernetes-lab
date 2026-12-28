# 04 · ConfigMaps

[Helm introduction](../README.md) · [03 · Service and Ingress](../03-networking/README.md)

In step 03, the server configuration and HTML were written directly in the ConfigMap templates. This chapter moves their contents into values, so each release can customize the files without editing a template. The chart in this directory already includes the changes.

## 1. Render the ConfigMaps

```bash
cd ~/projects/k8s/helm/04-configmaps
helm template app ./openresty-alex -f my-values.yaml \
  --show-only templates/configmap-conf.yaml \
  --show-only templates/configmap-html.yaml
```

The local overrides produce `alexs-app-conf` and `alexs-app-html`. The Deployment mounts them at `/etc/nginx/conf.d/` and `/usr/local/openresty/nginx/html/`, respectively. The mount names and paths are unchanged from step 03.

## 2. Put file contents in values

The new top-level `config` block in [values.yaml](openresty-alex/values.yaml) contains:

| Value | Mounted file |
| --- | --- |
| `config.server` | `/etc/nginx/conf.d/default.conf` |
| `config.html.index.html` | `/usr/local/openresty/nginx/html/index.html` |
| `config.html.50x.html` | `/usr/local/openresty/nginx/html/50x.html` |

`config.server` is a multiline string containing the full OpenResty server block. Keep its listener on port 80: the Deployment, probes, and Service target use that port. Changing `service.port` only changes the client-facing Service port.

`config.html` is a map of filenames to string contents. The `|` YAML syntax preserves line breaks. The local [my-values.yaml](my-values.yaml) overrides just the home page:

```yaml
config:
  html:
    index.html: |
      <!DOCTYPE html>
      <html lang="en">
      <head>
        <meta charset="UTF-8">
        <title>Helm ConfigMaps</title>
      </head>
      <body>
        <h1>Hello from step 04!</h1>
      </body>
      </html>
```

Helm merges this map with the defaults, so `50x.html` remains available. Additional keys become additional files; use plain filenames and string values. ConfigMaps are for non-secret configuration.

## 3. Read the templates

The server ConfigMap keeps its existing name and labels, and inserts the string beneath `default.conf`:

```gotemplate
data:
  default.conf: |
    {{- .Values.config.server | nindent 4 }}
```

`nindent 4` starts a new line and indents each content line under the YAML block scalar. The HTML ConfigMap serializes the entire filename map:

```gotemplate
data:
  {{- toYaml .Values.config.html | nindent 2 }}
```

The contents are treated as plain text. Helm expressions written inside the HTML or server string are not evaluated.

## 4. Restart Pods when configuration changes

Updating a ConfigMap alone does not change the Deployment's Pod template. OpenResty also needs to reload its server configuration. The Deployment now includes two Pod annotations:

```gotemplate
      annotations:
        {{- with .Values.application.podAnnotations }}
        {{- toYaml . | nindent 8 }}
        {{- end }}
        checksum/config: {{ include (print $.Template.BasePath "/configmap-conf.yaml") . | sha256sum }}
        checksum/html: {{ include (print $.Template.BasePath "/configmap-html.yaml") . | sha256sum }}
```

When a rendered ConfigMap changes, its checksum changes. That changes the Pod template, triggering a Deployment rollout during the upgrade. Existing custom Pod annotations are preserved; reserve `checksum/config` and `checksum/html` for these generated values.

The local overrides set `application.reloader: false`, since this chapter uses checksum annotations and does not require a separate reloader controller.

## 5. Check and upgrade

Run the local checks first:

```bash
helm lint ./openresty-alex --strict
helm lint ./openresty-alex --strict -f my-values.yaml
python3 check-configmaps.py
helm template app ./openresty-alex -f my-values.yaml > app.yaml
```

The self-check requires Helm and Python with PyYAML. It checks the default content, override merging, mounted ConfigMap names, custom Pod annotations, and checksum changes for both server and HTML edits. Helm validates rendered YAML, but does not validate OpenResty configuration syntax.

To apply the chapter to your existing release, first check its name, namespace, and cluster:

```bash
kubectl config current-context
helm list -A
```

The following example assumes release `app` is in namespace `openresty-03`. Use your actual namespace if different. Keeping the release name and namespace upgrades the existing release and creates a new revision:

```bash
helm upgrade --install app ./openresty-alex \
  -f my-values.yaml -n openresty-03 --create-namespace
kubectl -n openresty-03 rollout status deployment/alexs-app
kubectl -n openresty-03 port-forward service/alexs-app-svc 8080:8080
```

Open `http://localhost:8080` and expect **Hello from step 04!**. Change that heading in `my-values.yaml`, run the upgrade again, wait for the rollout, and restart port-forwarding if its Pod was replaced.

Networking settings and the optional-template limitations documented in [step 03](../03-networking/README.md) carry over unchanged.

**Next step** — [05 · Packaging](../05-packaging/README.md): check the chart defaults, package the chart, and publish it.

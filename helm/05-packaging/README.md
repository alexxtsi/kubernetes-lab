# 05 · Packaging and Publishing

[Helm introduction](../README.md) · [04 · ConfigMaps](../04-configmaps/README.md)

Package the OpenResty chart from step 04, check the archive, then publish it to an OCI registry. This directory contains a separate chart copy and local overrides.

## 1. Understand the versions

[Chart.yaml](openresty-alex/Chart.yaml) sets the chart version to `0.2.0` for this chapter.

| Setting | Meaning |
| --- | --- |
| `version: 0.2.0` | Chart package version; produces `openresty-alex-0.2.0.tgz`. |
| `appVersion` | Application metadata; this chart does not use it to choose the image. |
| `application.image.tag` | Container image tag; an empty value falls back to `centos-rpm`. |
| Release revision | Installation history; each upgrade creates another revision. |

The inherited `appVersion: "1.16.0"` is scaffold metadata, not a verified version of the OpenResty image. Before maintaining this as a published application chart, choose a tested image tag and align the metadata with it.

Increment the chart version when publishing changed contents. Local edits do not require packaging: `helm upgrade` can still read a chart directory directly.

## 2. Check defaults and overrides

Run these commands from Bash:

```bash
cd ~/projects/k8s/helm/05-packaging
helm lint ./openresty-alex --strict
helm lint ./openresty-alex --strict -f my-values.yaml
mkdir -p dist
helm template app ./openresty-alex > dist/defaults.yaml
helm template app ./openresty-alex -f my-values.yaml > dist/local.yaml
```

| Check | Defaults | With `my-values.yaml` |
| --- | --- | --- |
| Service | `app-openresty-alex-svc:80` | `alexs-app-svc:8080` |
| Service type | ClusterIP | ClusterIP |
| Ingress | Disabled | Traefik, `chart-example.local` |
| Home page | Test page | Hello from step 04! |

The chart keeps step 04's ConfigMap values and rollout checksums. The optional HTTPRoute, NodePort value-key, and installation-note limitations documented in [step 03](../03-networking/README.md) carry over. These exercises use ClusterIP and the supplied Ingress settings.

## 3. Package and verify

```bash
helm package ./openresty-alex --destination dist
helm show chart dist/openresty-alex-0.2.0.tgz
helm show values dist/openresty-alex-0.2.0.tgz
tar -tzf dist/openresty-alex-0.2.0.tgz
```

The archive contains chart metadata, default values, and templates. `my-values.yaml` lives outside the chart and is not packaged. The chart's `.helmignore` excludes matching files inside the chart directory. Generated output stays in the ignored `dist/` directory.

Check that the archive renders exactly like the source directory:

```bash
helm lint dist/openresty-alex-0.2.0.tgz --strict
helm lint dist/openresty-alex-0.2.0.tgz --strict -f my-values.yaml
helm template app dist/openresty-alex-0.2.0.tgz > dist/packaged-defaults.yaml
helm template app dist/openresty-alex-0.2.0.tgz -f my-values.yaml > dist/packaged-local.yaml
diff -u dist/defaults.yaml dist/packaged-defaults.yaml
diff -u dist/local.yaml dist/packaged-local.yaml
```

Both comparisons should produce no output. These checks validate packaging and rendering, not OpenResty syntax or cluster readiness.

## 4. Upgrade from the archive

Check your cluster and existing release:

```bash
kubectl config current-context
helm list -A
```

This example assumes release `app` in namespace `openresty-03`. Substitute your existing name and namespace if different. Preview first:

```bash
helm upgrade --install app dist/openresty-alex-0.2.0.tgz \
  -f my-values.yaml -n openresty-03 --create-namespace --dry-run=client
```

When ready, apply it:

```bash
helm upgrade --install app dist/openresty-alex-0.2.0.tgz \
  -f my-values.yaml -n openresty-03 --create-namespace
kubectl -n openresty-03 rollout status deployment/alexs-app
helm history app -n openresty-03
```

The same name and namespace update the existing release. A different release name creates a separate release, but the fixed `fullnameOverride: alexs-app` would cause resource-name conflicts if both share a namespace.

## 5. Publish to Docker Hub

Use an account with write access to the `openresty-alex` repository in your Docker Hub namespace. Create the repository if required and choose its visibility before pushing. Enter a write-enabled access token at the login password prompt:

```bash
read -r -p "Docker Hub username: " DOCKERHUB_USER
REGISTRY="oci://registry-1.docker.io/$DOCKERHUB_USER"
helm registry login registry-1.docker.io --username "$DOCKERHUB_USER"
helm push dist/openresty-alex-0.2.0.tgz "$REGISTRY"
```

For `push`, the destination ends at the namespace. Helm appends the chart name and version from the archive, producing `registry-1.docker.io/<username>/openresty-alex:0.2.0`. Pulling and installing use the full chart path. See the [Helm OCI registry guide](https://helm.sh/docs/topics/registries/).

## 6. Pull and use the published chart

In the same shell, download the archive separately and compare its rendered output with the local package:

```bash
mkdir -p downloaded
helm pull "$REGISTRY/openresty-alex" --version 0.2.0 --destination downloaded
helm template app downloaded/openresty-alex-0.2.0.tgz \
  -f my-values.yaml > dist/downloaded.yaml
diff -u dist/packaged-local.yaml dist/downloaded.yaml
```

To upgrade directly from the registry when ready:

```bash
helm upgrade --install app "$REGISTRY/openresty-alex" --version 0.2.0 \
  -f my-values.yaml -n openresty-03 --create-namespace
kubectl -n openresty-03 rollout status deployment/alexs-app
helm history app -n openresty-03
```

Your local overrides must still be supplied at installation or upgrade time. For the next published change, bump `Chart.yaml`, repeat the checks, and update the archive filenames and `--version` arguments accordingly.

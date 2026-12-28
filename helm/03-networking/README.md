# 03 · Service and Ingress

[Helm introduction](../README.md) · [02 · Deployment Templates and Values](../02-deployment/README.md)

Follow one HTTP request from the Ingress to an OpenResty Pod. For release `app` with the overrides in [my-values.yaml](my-values.yaml), the route is:

```text
chart-example.local/ → Ingress alexs-app → Service alexs-app-svc:8080 → Pod port 80
```

The Service selector matches the Deployment's Pod labels, and the Ingress backend uses the Service's name and port.

## 1. Render the chart

The chart and local overrides are already included in this directory. Run the examples from here:

```bash
cd ~/projects/k8s/helm/03-networking
helm template app ./openresty-alex -f my-values.yaml
```

Compare `Deployment.spec.template.metadata.labels` with `Service.spec.selector`. Then compare the Ingress backend with `Service.metadata.name` and `Service.spec.ports`.

## 2. Connect the Service to the Pods

The [Service template](openresty-alex/templates/service.yaml) appends `-svc` to the name produced by the `openresty-alex.fullname` helper:

```gotemplate
metadata:
  name: {{ include "openresty-alex.fullname" . }}-svc
```

With default values and release `app`, the Service is `app-openresty-alex-svc`. With `fullnameOverride: "alexs-app"`, it is `alexs-app-svc`.

Both the Service selector and the Deployment's Pod labels use the `openresty-alex.selectorLabels` helper:

```gotemplate
  selector:
    {{- include "openresty-alex.selectorLabels" . | nindent 4 }}
```

The chart defaults to a ClusterIP Service on port 80 with no port name. The local overrides change the client-facing port and give it a name:

```yaml
service:
  type: ClusterIP
  port: 8080
  name: "proxy"
```

The template sets `targetPort: 80`, so traffic to Service port 8080 reaches container port 80. The Service port name `proxy` is separate from the Deployment's container port name `http`, which the probes use.

Render the Service with defaults and with the local overrides:

```bash
helm template app ./openresty-alex --show-only templates/service.yaml
helm template app ./openresty-alex -f my-values.yaml \
  --show-only templates/service.yaml
```

For a NodePort example:

```bash
helm template app ./openresty-alex -f my-values.yaml \
  --show-only templates/service.yaml \
  --set service.type=NodePort --set service.nodeport=31002
```

The current template reads lowercase `service.nodeport`, while `values.yaml` declares `service.nodePort`. Until those names are aligned, use lowercase `nodeport` to request a fixed port. Without it, the manifest omits `nodePort` and Kubernetes allocates one when the NodePort Service is installed. The local Ingress example uses ClusterIP.

## 3. Connect the Ingress to the Service

The [Ingress template](openresty-alex/templates/ingress.yaml) renders only when `ingress.enabled` is true. It computes the Service name before looping through the hosts and paths:

```gotemplate
{{- $fullName := include "openresty-alex.fullname" . }}
{{- $svcName := printf "%s-%s" $fullName "svc" }}
```

Each path uses that name and the configured Service port:

```gotemplate
            backend:
              service:
                name: {{ $svcName }}
                port:
                  number: {{ $.Values.service.port }}
```

Inside the nested `range`, `.` represents one path. `$` still refers to the root context, allowing access to `Values.service.port`.

The active Ingress settings in `my-values.yaml` are:

```yaml
ingress:
  enabled: true
  className: traefik
  annotations:
    cert-manager.io/cluster-issuer: monitoring-issuer
  hosts:
    - host: chart-example.local
      paths:
        - path: /
          pathType: Prefix
  tls: []
```

Check `kubectl config current-context` and `kubectl get ingressclass` before installation. This example requires the `traefik` Ingress class. Point `chart-example.local` at your Ingress controller through local DNS or a hosts entry.

TLS is currently disabled (`tls: []`), so the installation notes show `http://chart-example.local/`. To configure TLS, replace the empty list under `ingress` with:

```yaml
  tls:
    - secretName: chart-example-tls
      hosts:
        - chart-example.local
```

The TLS Secret must be in the release namespace and cover `chart-example.local`. If cert-manager is managing it, the annotated ClusterIssuer `monitoring-issuer` must exist and be configured for certificate issuance.

Keep `httpRoute.enabled: false` for this chapter. The optional HTTPRoute template still points to the fullname without the Service's `-svc` suffix; its backend needs updating before that route can be used.

## 4. Preview access instructions

Preview the existing installation notes without installing anything:

```bash
helm install app ./openresty-alex -n openresty-03 -f my-values.yaml --dry-run=client
```

With the local overrides, the `NOTES` section prints `http://chart-example.local/`. Once the release is installed and the Pods are ready, you can also access the Service directly:

```bash
kubectl -n openresty-03 port-forward service/alexs-app-svc 8080:8080
```

Open `http://localhost:8080`. This forwards local port 8080 to Service port 8080, which targets Pod port 80.

With default values, the notes instead show Pod port-forwarding instructions. The NodePort and LoadBalancer branches in `NOTES.txt` still reference a Service name without `-svc`; account for that suffix if using those instructions.

## 5. Verify the route locally

```bash
helm lint ./openresty-alex --strict
helm lint ./openresty-alex --strict -f my-values.yaml
helm template app ./openresty-alex
helm template app ./openresty-alex -f my-values.yaml
helm template app ./openresty-alex -f my-values.yaml --set service.port=8081
```

| Check | Defaults | Local overrides | Local overrides and port 8081 |
| --- | --- | --- | --- |
| Service name | `app-openresty-alex-svc` | `alexs-app-svc` | `alexs-app-svc` |
| Service port → Pod target | `80 → 80` | `8080 → 80` | `8081 → 80` |
| Service port name | Omitted | `proxy` | `proxy` |
| Ingress backend | No Ingress rendered | `alexs-app-svc:8080` | `alexs-app-svc:8081` |
| Selector | Matches Pod labels | Matches Pod labels | Matches Pod labels |

The checked-in `app.yaml` is an earlier render with a NodePort Service. To regenerate it from the current ClusterIP overrides, run:

```bash
helm template app ./openresty-alex -f my-values.yaml > app.yaml
```

If the Service has no endpoints after installation, compare its selector with the labels on ready Pods first. If port-forwarding works but the hostname fails, check the Ingress class, backend, and DNS.

**Next step** — Make the OpenResty server configuration and HTML in the existing ConfigMaps configurable through values.

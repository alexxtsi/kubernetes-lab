# Dockerfile

[Containers](../README.md) · [Layers and optimization](../images/layers.md) · [Best practices](../best-practices.md#dockerfile-and-build-context)

## Examples

| File | What it demonstrates |
| --- | --- |
| [python.Dockerfile](examples/python.Dockerfile) | Base layers, a generated file layer, and non-root runtime configuration |
| [node.Dockerfile](examples/node.Dockerfile) | Inline application command stored as configuration rather than a copied file |

Both files contain comments identifying filesystem changes and configuration. Run from the repository root:

```bash
docker build -f containers/dockerfile/examples/python.Dockerfile -t handbook-python:local containers/dockerfile/examples
docker build -f containers/dockerfile/examples/node.Dockerfile -t handbook-node:local containers/dockerfile/examples
docker run --rm -p 127.0.0.1:8080:8080 handbook-python:local
```

Open `http://localhost:8080`. Substitute `handbook-node:local` for the Node.js response. Ctrl+C stops the server; `--rm` **removes its container and writable layer**. These self-contained examples need no application files. Python's built-in HTTP server is for demonstration, not production hosting. Base tags are mutable; choose supported versions and verified digests for deployment.

For the `handbook-web:local` static-site image used in the registry reference, use the [annotated layer example](../images/layers.md#annotated-example).

## Instructions

| Instruction | Use |
| --- | --- |
| `FROM` | Start a stage from an image or scratch |
| `RUN` | Execute a build-time command and record resulting filesystem changes |
| `COPY` | Copy context files or artifacts selected with --from |
| `ADD` | Copy with additional source features such as remote URLs and local tar extraction |
| `WORKDIR` | Set the working directory and create it if missing |
| `ARG` | Supply a build-time parameter; not automatically a runtime environment variable |
| `ENV` | Persist an environment default in image configuration |
| `USER` | Set the user for subsequent RUN instructions and container execution |
| `EXPOSE` | Document a port; publish it separately with docker run -p |
| `ENTRYPOINT`, `CMD` | Configure the startup executable and default arguments |
| `HEALTHCHECK` | Configure a Docker health-check command; required tooling must exist in the image |

See [What creates a layer?](../images/layers.md#what-creates-a-layer) for the filesystem/metadata distinction. Kubernetes uses [Pod probes](../../kubernetes/pods/probes.md), not Dockerfile health checks.

## CMD vs ENTRYPOINT

```dockerfile
FROM alpine:3.22
# Configuration only: select the executable and default arguments.
ENTRYPOINT ["printf", "%s\n"]
CMD ["hello"]
```

If built as `handbook-greeting:local`:

| Command | Effective command |
| --- | --- |
| `docker run --rm handbook-greeting:local` | `printf '%s\n' hello` |
| `docker run --rm handbook-greeting:local world` | `printf '%s\n' world` |
| `docker run --rm --entrypoint /bin/echo handbook-greeting:local changed` | `/bin/echo changed` |

Arguments after the image replace `CMD`; `--entrypoint` replaces the executable. These `--rm` runs **remove their temporary containers** after exit.

Exec-form arrays do not invoke a shell: `CMD ["echo", "$HOME"]` prints literal `$HOME`. Use a shell only when needed. A setup script should finish with `exec "$@"` so the application receives termination signals directly; it must still handle signals and child processes correctly.

## Build Context

The final build argument selects the context; `-f` selects the Dockerfile. `COPY` sources come from the context unless another stage or named context is selected. Place `.dockerignore` at the context root:

```text
.git
.env
*.pem
node_modules
__pycache__
.venv
```

Keep dependency lockfiles. These patterns are not a complete secret filter. The checked-in examples copy no host files and need no additional ignore file.

For layer size and cache improvements, use [same-RUN cleanup](../images/layers.md#delete-temporary-files-in-the-same-run), [dependency-first copying](../images/layers.md#build-cache), and [multi-stage builds](../images/layers.md#multi-stage-builds). Run as non-root and make required paths accessible to that UID/GID.

## Secrets

Do not pass build credentials through `ARG`, `ENV`, or `COPY`; they can leak through metadata, history, layers, or outputs. Use BuildKit secret mounts and ensure the build command does not copy secrets into artifacts or logs. Runtime secrets belong in a secret manager or restricted mounts. See [Container security](../security.md).

## References

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Build context](https://docs.docker.com/build/concepts/context/)
- [Build secrets](https://docs.docker.com/build/building/secrets/)

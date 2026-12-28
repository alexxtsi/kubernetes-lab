# Dockerfile Best Practices

[Dockerfile](README.md)

## Build Context

The last argument of `docker build` selects the context; `-f` selects the Dockerfile and does not move that context. `COPY` reads from the context unless using another stage or named context. Keep the context narrow and include a `.dockerignore` at its root:

```text
.git
.env
*.pem
node_modules
__pycache__
.venv
```

These patterns are a starting point, not a complete secret filter. Do not exclude lockfiles needed for reproducible dependency installation. The repository's [Python](examples/python.Dockerfile) and [Node.js](examples/node.Dockerfile) examples copy no host files and require no project-level ignore file.

## Runtime and Dependencies

| Practice | Reason |
| --- | --- |
| Use a non-root USER | Limits process privileges; ensure its numeric UID/GID can access required paths |
| Use exec-form commands | Avoids an unnecessary shell and improves signal delivery |
| Set an explicit WORKDIR | Makes paths predictable without shell `cd` commands |
| Use lockfiles where supported | Makes dependency resolution deliberate and reviewable |
| Keep temporary downloads out of final layers | Later deletion does not remove earlier-layer content |
| Maintain base-image updates | Pinned digests need deliberate refreshes to receive fixes |

Use [multi-stage builds](../images/multi-stage-builds.md) when build tools are not needed at runtime. Keep stable dependency inputs ahead of frequently changing source for [cache reuse](../images/build-cache.md).

## Secrets

Do not use `ARG`, `ENV`, or `COPY` for build credentials: values can leak through metadata, history, or layers. BuildKit secret mounts expose a secret only to the build operation that needs it. Ensure the command itself does not write that value into an output file or log. Runtime secrets belong in a secret manager or restricted mounts; see [Security](../security/README.md).

## References

- [Build context and .dockerignore](https://docs.docker.com/build/concepts/context/)
- [Build best practices](https://docs.docker.com/build/building/best-practices/)
- [Build secrets](https://docs.docker.com/build/building/secrets/)

# Dockerfile

[Containers](../README.md)

## Overview

A Dockerfile describes how to build an image. The builder evaluates instructions against a **build context**: files made available by the path or URL passed to the build command. In `docker build -t handbook-web:local .`, the final dot selects the current directory as context.

## Topics

| Reference | Contents |
| --- | --- |
| [Instructions](instructions.md) | FROM, RUN, COPY vs ADD, ARG vs ENV, USER, and EXPOSE |
| [CMD vs ENTRYPOINT](cmd-vs-entrypoint.md) | Defaults, overrides, shell behavior, and signals |
| [Best practices](best-practices.md) | Context, .dockerignore, permissions, and secrets |
| [Multi-stage builds](../images/multi-stage-builds.md) | Separate build tools from runtime artifacts |
| [Python example](examples/python.Dockerfile) | A non-root standard-library HTTP server |
| [Node.js example](examples/node.Dockerfile) | A non-root HTTP response without dependencies |

## Examples

Save this as `Dockerfile` in a separate build directory containing an `index.html` file. It serves static content as a non-root numeric user on an unprivileged port.

```dockerfile
FROM alpine:3.22
WORKDIR /site
COPY --chown=10001:10001 index.html ./index.html
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["busybox", "httpd", "-f", "-p", "8080"]
CMD ["-h", "/site"]
```

```bash
docker build --tag handbook-web:local .
docker run --rm --publish 127.0.0.1:8080:8080 handbook-web:local
```

The server stays in the foreground. Ctrl+C stops it; `--rm` **removes the container and its writable layer** afterward. No files are generated in this repository by the example.

## Repository Examples

Run these commands from the repository root. Both examples are self-contained and require no application files or package downloads beyond their base images.

```bash
docker build -f containers/dockerfile/examples/python.Dockerfile -t handbook-python:local containers/dockerfile/examples
docker build -f containers/dockerfile/examples/node.Dockerfile -t handbook-node:local containers/dockerfile/examples
docker run --rm -p 127.0.0.1:8080:8080 handbook-python:local
```

Use `handbook-node:local` instead for the Node.js response, or choose another host port to run both. Ctrl+C stops the server; `--rm` **deletes the container and writable layer**. These small HTTP examples demonstrate packaging, not production web-server configuration. Base tags are mutable; see [image version policy](../images/README.md#tags-digests-and-image-ids).

## Related Topics

- [Images and build cache](../images/build-cache.md)
- [Security and secrets](../security/README.md)

## References

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Build context](https://docs.docker.com/build/concepts/context/)

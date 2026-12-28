# Dockerfile Instructions

[Dockerfile](README.md)

## Instruction Reference

| Instruction | Purpose |
| --- | --- |
| `FROM` | Select a base image and begin a stage |
| `WORKDIR` | Set the directory for subsequent instructions and the runtime command |
| `RUN` | Execute a build-time command |
| `COPY` | Copy context files, or artifacts from another stage with `--from` |
| `ADD` | Also supports sources such as URLs and local archive extraction; use when those features are needed |
| `ARG` | Declare a build-time parameter; it is not automatically a runtime environment variable |
| `ENV` | Set a value persisted in the image's runtime environment |
| `USER` | Select the identity for subsequent `RUN` instructions and container execution |
| `EXPOSE` | Document a container port; does not publish it on the host |
| `ENTRYPOINT` | Set the executable; exec-form syntax avoids an extra shell |
| `CMD` | Supply a default command, or default arguments to an exec-form entrypoint |
| `HEALTHCHECK` | Configure a command Docker runs to assess container health |

Arguments after the image in `docker run` replace `CMD`; `--entrypoint` overrides `ENTRYPOINT`. For example, `ENTRYPOINT ["tool"]` with `CMD ["--help"]` runs `tool --help` by default. Use JSON array syntax when direct signal delivery matters. See the [Dockerfile reference](https://docs.docker.com/reference/dockerfile/).
## Filesystem Layers vs Metadata

Dockerfile instructions can change the filesystem, configure image defaults, or control the build. A history entry does not necessarily represent a filesystem layer.

| Effect | Instructions | Explanation |
| --- | --- | --- |
| Select a starting filesystem | `FROM` | Begins a stage using the base image's existing layers; it does not itself add a new changeset. `FROM scratch` starts without base layers. |
| Change filesystem contents | `RUN`, `COPY`, `ADD` | Record filesystem changes, such as installed packages or copied files. A command that changes no files need not produce a nonempty filesystem layer. |
| Set image configuration | `ENV`, `USER`, `EXPOSE`, `ENTRYPOINT`, `CMD`, `HEALTHCHECK` | Set runtime defaults without adding application files. These defaults can be overridden when creating containers. |
| Set a directory and possibly create it | `WORKDIR` | Sets the working directory and creates it if missing, so it can affect both configuration and the filesystem. |
| Supply build-time inputs | `ARG` | Declares a build parameter, not an automatic runtime environment variable. Its value may still appear in history, provenance, or generated files. |

`ENV` persists in image configuration; `USER` also affects subsequent build-time `RUN` commands. `EXPOSE` documents ports—publish them with `docker run -p` when needed. See the [Dockerfile reference](https://docs.docker.com/reference/dockerfile/).

### Reading Image History

After pulling or building an image, replace `IMAGE` with its name:

```bash
docker image history --no-trunc IMAGE
docker image inspect IMAGE --format '{{json .RootFS.Layers}}'
```

History includes build steps and may show `0B` entries for configuration changes. Older builders often display `#(nop)` for non-command instructions; that marker and the displayed size are not reliable universal tests for whether a filesystem layer exists. `.RootFS.Layers` lists filesystem diff IDs, so its count can differ from the number of history rows. History output can expose sensitive build values.

### Health Checks

Docker executes the configured `HEALTHCHECK` inside the container; the required program must exist in the image. Kubernetes does not use Dockerfile health checks: configure startup, readiness, and liveness probes in the Pod specification. See [Compose health checks](../docker-compose/healthchecks.md) and [Kubernetes probes](../../kubernetes/pods/probes.md).

### Deleted Files and Secrets

Deleting a file in a later layer hides it but leaves its bytes in the earlier layer. A temporary file created and deleted within the same `RUN` normally does not enter that instruction's resulting filesystem changeset. This does not make build credentials safe: logs, metadata, caches, or other outputs can still expose them. Use build secret mounts rather than copying credentials into an image. See [Image layers](../images/layers.md) and [Secret handling](best-practices.md#secrets).

## Related Topics

For command override examples, see [CMD vs ENTRYPOINT](cmd-vs-entrypoint.md). For context filtering and secret handling, see [Best practices](best-practices.md).

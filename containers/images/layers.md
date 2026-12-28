# Image Layers and Optimization

[Images](README.md) · [Dockerfile examples](../dockerfile/README.md) · [Best practices](../best-practices.md#layers-and-cache)

## What Creates a Layer?

A filesystem layer records changes relative to its parent: added files, changed content or permissions, and deletion markers. Docker reuses unchanged layers between images and containers. Runtime writes go into a separate container layer, not back into the image.

| Instruction | Filesystem effect | Why |
| --- | --- | --- |
| `FROM` | Reuses base layers | Selects a starting image; does not create a new changeset. `scratch` has no base layers. |
| `RUN` | Records filesystem changes made by the command | Installing packages or generating files changes the image filesystem. A command with no filesystem changes need not add a nonempty layer. |
| `COPY`, `ADD` | Add file content and metadata | Files become part of the image. `COPY --from` copies artifacts from another stage into a new destination-stage layer. |
| `WORKDIR` | Can create a directory | Also sets the working-directory default; it is not always metadata-only. |
| `ENV`, `USER`, `EXPOSE`, `CMD`, `ENTRYPOINT`, `HEALTHCHECK`, `LABEL` | No filesystem content by themselves | Change image configuration rather than files. |
| `ARG` | No filesystem content by itself | Supplies build-time input; using it in a later command can affect files and cache. |

A Dockerfile instruction, a history row, and a filesystem layer are not interchangeable. Do not classify layers solely by `0B` or the older `#(nop)` history marker.

## Annotated Example

Save as `Dockerfile` beside an existing `index.html`:

```dockerfile
# Inherit Alpine's existing layers.
FROM alpine:3.22

# Set the working directory; creating /site can add a filesystem change.
WORKDIR /site

# Add index.html with the intended ownership in one copy operation.
COPY --chown=10001:10001 index.html ./index.html

# Configuration only: these instructions do not add application files.
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["busybox", "httpd", "-f", "-p", "8080"]
CMD ["-h", "/site"]
```

```bash
docker build -t handbook-web:local .
docker image history --no-trunc handbook-web:local
docker image inspect handbook-web:local --format '{{json .RootFS.Layers}}'
docker run --rm -p 127.0.0.1:8080:8080 handbook-web:local
```

`history` shows build steps; `.RootFS.Layers` lists uncompressed filesystem diff IDs. Base-image steps also appear in history. Open `http://localhost:8080`; Ctrl+C stops the server and `--rm` **removes its container and writable layer**. `EXPOSE` alone does not publish the port.

## Delete Temporary Files in the Same RUN

These two Dockerfiles leave the same visible filesystem but retain different image contents. Save them in a temporary directory as `retained.Dockerfile` and `clean.Dockerfile`.

```dockerfile
# retained.Dockerfile: the first RUN commits an 8 MiB file.
FROM alpine:3.22
RUN dd if=/dev/zero of=/tmp/build.tmp bs=1M count=8
# A later deletion hides that file; the earlier layer still contains it.
RUN rm /tmp/build.tmp
```

```dockerfile
# clean.Dockerfile: create and remove the file before committing the changeset.
FROM alpine:3.22
RUN dd if=/dev/zero of=/tmp/build.tmp bs=1M count=8 \
    && rm /tmp/build.tmp
```

```bash
docker build -f retained.Dockerfile -t handbook-retained:local .
docker build -f clean.Dockerfile -t handbook-clean:local .
docker image inspect handbook-retained:local handbook-clean:local \
  --format '{{.RepoTags}} {{.Size}}'
```

`bs=1M count=8` writes 8 MiB. Compare local uncompressed image sizes; zero-filled data compresses well, so registry transfer sizes tell a different story. Exact totals depend on the builder and image store.

For Debian-based images, apply the same rule to package installation:

```dockerfile
# Refresh package indexes, install, and remove indexes in one filesystem layer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
```

Install only required packages. `--no-install-recommends` avoids optional recommended dependencies. Do not copy secrets into an image and delete them later; use [build secret mounts](../dockerfile/README.md#secrets).

## Build Cache

For an existing Node.js application with `package.json`, `package-lock.json`, and `server.js`:

```dockerfile
FROM node:24-alpine
WORKDIR /app

# Dependency changes invalidate this COPY and the installation that follows.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

# A source-only edit invalidates this step while reusing installed dependencies.
COPY . .
USER node
CMD ["node", "server.js"]
```

Exclude host `node_modules`, `.git`, and credentials with [.dockerignore](../dockerfile/README.md#build-context). Putting `COPY . .` before `npm ci` makes ordinary source edits invalidate dependency installation too.

| Change or command | Result |
| --- | --- |
| Copied content or relevant file metadata changes | Invalidates affected operations and their dependents |
| Only a source file's modification time changes | Does not by itself invalidate COPY cache |
| Remote package repository changes | Does not automatically invalidate a cached RUN |
| Secret mount contents change | Does not by itself invalidate the operation's cache |
| `docker build --progress=plain -t app:local .` | Displays cache hits and build operations |
| `docker build --pull --no-cache -t app:local .` | Refreshes base lookup and rebuilds operations |
| `docker buildx du` | Shows selected-builder cache usage |

`--no-cache` alone does not refresh a base tag. A cache mount such as `RUN --mount=type=cache,target=/root/.npm npm ci` reuses package downloads when installation reruns; that cache is not copied into the image.

## Multi-stage Builds

Save this self-contained example as a Dockerfile in a temporary directory:

```dockerfile
# Build tools and temporary files belong to this stage only.
FROM alpine:3.22 AS build
WORKDIR /src
RUN apk add --no-cache build-base
RUN printf '%s\n' '#include <stdio.h>' \
    'int main(void) { puts("hello"); return 0; }' > hello.c
RUN cc -static -Os -s -o /hello hello.c

# Start a separate image without Alpine, the compiler, or source files.
FROM scratch AS runtime
# The final image receives only the compiled executable in a new layer.
COPY --from=build /hello /hello
USER 10001:10001
ENTRYPOINT ["/hello"]
```

```bash
docker build --target runtime -t handbook-multistage:local .
docker run --rm handbook-multistage:local
```

Expected output: `hello`. `-static` avoids a runtime shared-library dependency, `-Os` optimizes for size, and `-s` strips symbols. The final stage does not inherit builder layers. The temporary container is **removed after exit**.

`scratch` contains no shell, certificates, or libraries. This static program needs none; real applications may require them. Native binaries must match the runtime architecture and ABI. Do not copy a dynamically linked executable into an incompatible base.

## Measure the Result

| Check | Purpose |
| --- | --- |
| `docker image inspect IMAGE --format '{{.Size}}'` | Compare local image size for the same platform |
| `docker image history IMAGE` | Locate large filesystem changes |
| `docker system df -v` | Separate shared storage from unique local usage |
| `docker buildx imagetools inspect --raw IMAGE` | Inspect remote descriptors; layer sizes are in the platform manifest |

Optimize retained files and dependencies, not just layer count. Combining unrelated steps can reduce cache reuse. Small images still need functional checks, vulnerability scanning, and maintained base versions; pinned digests do not update themselves.

## Layer Storage

| Concept | Behavior |
| --- | --- |
| Immutable layers | Shared read-only contents; rebuilding produces new content |
| Whiteout | Marks a lower-layer path as deleted; plain tar extraction does not implement all layer semantics |
| Manifest layer digest | Identifies stored layer bytes, often compressed |
| Config diff ID | Identifies the uncompressed tar stream, not the extracted directory |
| Copy-on-write | Changing a lower-layer file can copy the entire file into the container's writable layer |
| OverlayFS | Combines lower layers with an upper writable directory; Docker may use overlay2 or a containerd snapshotter |

Recompression can change a layer digest while preserving its diff ID. Check `docker info` for the storage backend. Container removal destroys its writable layer; keep persistent data in [storage mounts](../storage.md).

For the [OCI archive example](README.md#inspect-an-oci-layout), inspect media types before listing layer files:

```bash
jq -r '.layers[] | [.mediaType, .digest, .size] | @tsv' "$MANIFEST_FILE"
```

Use `tar -tzf PATH_TO_BLOB` for a gzip layer, `tar -tf` for an uncompressed tar, and zstd-capable tooling for zstd layers. Replace the path with the descriptor's resolved blob path; do not assume every layer uses gzip.

## References

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Build cache invalidation](https://docs.docker.com/build/cache/invalidation/)
- [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [Build best practices](https://docs.docker.com/build/building/best-practices/)
- [Storage drivers](https://docs.docker.com/engine/storage/drivers/)
- [OCI filesystem layers](https://github.com/opencontainers/image-spec/blob/main/layer.md)

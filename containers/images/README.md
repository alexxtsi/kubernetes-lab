# Container Images and OCI

[Containers](../README.md)

## Overview

An image packages filesystem changes and runtime metadata. **OCI** means **Open Container Initiative**: its image specification defines interoperable manifests, configuration, and layers. Docker supports OCI images as well as Docker image formats. The OSI networking model is a different subject.

Source code is built into an image, published to a registry, and pulled by Docker Engine or a Kubernetes container runtime. Understanding image structure helps explain reproducible deployments, platform mismatches, layer reuse, and disk usage.

## Topics

| Reference | Contents |
| --- | --- |
| [Layers and optimization](layers.md) | What creates a layer, cleanup, cache ordering, multi-stage builds, and size checks |
| [Commands](commands.md) | Pull, inspect, tag, save, load, and cleanup |
| [Commented Dockerfiles](../dockerfile/README.md) | Python and Node.js examples, instructions, and runtime defaults |

## OCI Image Anatomy

An image manifest describes **one platform's image**. An image index can reference several manifests, usually for different platforms. Each descriptor identifies an object by media type, digest, and byte size. The runtime applies the ordered layer changes to construct the root filesystem and uses the config to start the process.

```mermaid
flowchart TD
    Ref[Registry tag or digest] --> Index[Image index]
    Index --> AMD[Linux amd64 manifest]
    Index --> ARM[Linux arm64 manifest]
    AMD --> Config[Config JSON]
    AMD --> L1[Base layer]
    AMD --> L2[Application layer]
    Config --> Defaults[Environment and process defaults]
    L1 --> RootFS[Merged root filesystem]
    L2 --> RootFS
```

A registry reference can also point directly to a manifest without an index. Indexes may include attestations as well as runnable platform images.

| Object | Contents |
| --- | --- |
| Image index | Descriptors for manifests or nested indexes, with optional platform information |
| Manifest | A config descriptor and an ordered list of layer descriptors |
| Config | OS, architecture, default user, environment, command, entrypoint, working directory, rootfs diff IDs, and build history |
| Layer | A tar changeset, optionally compressed, adding, changing, or hiding filesystem entries |

The **OCI image layout** is a directory format for those objects, not Docker's internal storage directory:

```text
oci-layout                 format marker: imageLayoutVersion
index.json                 entry point with image descriptors
blobs/
└── sha256/
    ├── <manifest-hash>     manifest JSON
    ├── <config-hash>       config JSON
    └── <layer-hash>        layer bytes
```

Blob names are content addresses: changing the stored bytes changes their digest. Config `rootfs.diff_ids` identify **uncompressed layer tar streams**, while manifest layer digests identify the stored representation, often compressed. See [Layers](layers.md) and the [OCI layout specification](https://github.com/opencontainers/image-spec/blob/main/image-layout.md).

## Inspect with Docker

Commands assume a Linux-container Docker context, the Buildx plugin, and Bash. JSON examples also require `jq`; archive examples use `tar` and GNU `sha256sum`. No Kubernetes node, Podman, or skopeo is required. Check the context because it may target a remote daemon.

```bash
docker context show
docker buildx version
docker pull docker.io/library/nginx:alpine
docker image inspect nginx:alpine --format '{{json .Config}}' | jq .
docker image inspect nginx:alpine --format '{{json .RootFS.Layers}}' | jq .
docker buildx imagetools inspect docker.io/library/nginx:alpine
```

`image inspect` reads the local daemon's metadata. `imagetools inspect` reads the registry's manifest or index without downloading every filesystem layer. Neither runs NGINX. The tag is mutable; observed digests, sizes, and layer counts vary.

## Inspect an OCI Layout

`docker image save` creates an archive for `docker image load`; do not assume every Docker version or image store exports the OCI layout shown here. Use Buildx's explicit OCI exporter when that format is required. This example builds a minimal image from NGINX and exports it; it is **not** a byte-preserving copy of the registry index. See [Docker exporters](https://docs.docker.com/build/exporters/oci-docker/).

Run these blocks in the same Bash shell, stopping if a command fails. Choose an unused builder name. Bootstrapping starts a BuildKit container; base images and BuildKit may be downloaded.

```bash
OCI_DIR=$(mktemp -d)
mkdir "$OCI_DIR/context" "$OCI_DIR/layout"
printf '%s\n' 'FROM docker.io/library/nginx:alpine' > "$OCI_DIR/context/Dockerfile"
docker buildx create --name handbook-oci --driver docker-container
docker buildx inspect handbook-oci --bootstrap
docker buildx build --builder handbook-oci --platform linux/amd64 \
  --provenance=false --output "type=oci,dest=$OCI_DIR/image.tar" \
  "$OCI_DIR/context"
tar -tf "$OCI_DIR/image.tar"
tar -xf "$OCI_DIR/image.tar" -C "$OCI_DIR/layout"
jq . "$OCI_DIR/layout/oci-layout"
jq . "$OCI_DIR/layout/index.json"
```

`--platform` selects one platform; this build has no `RUN` instructions requiring target execution. `--provenance=false` omits attestations to simplify inspection, not as a production recommendation. Output stays in a fresh temporary directory, outside the repository and the daemon's local image list.

For this single-image export, select its manifest descriptor and resolve the config descriptor. Derive filenames from JSON instead of copying hashes from someone else's output:

```bash
MANIFEST_DIGEST=$(jq -er '.manifests | map(select(.mediaType == "application/vnd.oci.image.manifest.v1+json")) | if length == 1 then .[0].digest else error("Expected one image manifest; inspect the index") end' "$OCI_DIR/layout/index.json")
MANIFEST_FILE="$OCI_DIR/layout/blobs/${MANIFEST_DIGEST/:/\/}"
jq '{mediaType, config, layers}' "$MANIFEST_FILE"
CONFIG_DIGEST=$(jq -er '.config.digest' "$MANIFEST_FILE")
CONFIG_FILE="$OCI_DIR/layout/blobs/${CONFIG_DIGEST/:/\/}"
jq '{architecture, os, config, rootfs, history_count: (.history | length)}' "$CONFIG_FILE"
```

This selection rejects indexes with multiple direct image manifests. For a different archive, inspect descriptors and follow nested indexes to the desired platform; the first descriptor is not necessarily runnable. Only extract trusted archives into a fresh directory.

For this export's SHA-256 manifest, compare the descriptor with the stored file's digest. This verifies content integrity, not publisher identity:

```bash
printf '%s\n' "$MANIFEST_DIGEST"
sha256sum "$MANIFEST_FILE"
```

When finished, `docker buildx rm handbook-oci` **removes the example builder and its build cache**. Files remain at `$OCI_DIR`; remove that specific temporary directory only after reviewing what to retain.

## Tags, Digests, and Image IDs

| Reference | Meaning |
| --- | --- |
| Tag | Mutable reference within a repository; version-looking tags can move too |
| Index digest | Identifies the exact multi-platform index |
| Manifest digest | Identifies one manifest, including its config and layer descriptors |
| Docker image ID | Normally the config digest; it need not equal a registry manifest or index digest |

`latest` is only a tag name; its meaning is publisher-defined, not necessarily the newest or mainline release. Use supported versions for intent and verified digests for exact content selection, with an explicit update policy. Local `docker tag` adds or reassigns a reference; it neither copies layers nor publishes them.

Use `docker image ls --digests` and `docker image inspect --format '{{json .RepoDigests}}' nginx:alpine` to inspect local repository references. Not every local image has `RepoDigests`; compare the same type of object when comparing digests.

## Multiple Platforms

```bash
docker buildx imagetools inspect --raw docker.io/library/nginx:alpine \
  | jq '{mediaType, manifests: [.manifests[]? | {digest, platform}]}'
docker image inspect nginx:alpine --format '{{.Os}}/{{.Architecture}}'
```

Docker normally selects the host-compatible platform on pull; `--platform` requests a specific one. Running a foreign architecture may require emulation. Descriptors with `unknown/unknown` platform can represent attestations; inspect their annotations. An index and its selected platform manifest have different digests.

## Registry API

Docker uses the registry's HTTPS API to resolve references and fetch content. A Docker Hub authentication challenge supplies a token-service location and repository scope; the client obtains a bearer token and retries with authorization. An initial `401` can be part of that exchange; repeated `401` responses can indicate invalid credentials or permissions.

| Request | Result |
| --- | --- |
| `GET /v2/` | Registry API availability or authentication challenge |
| `GET /v2/library/nginx/manifests/<tag-or-digest>` | Manifest or index selected through supported media types |
| `GET /v2/library/nginx/blobs/<digest>` | Config or layer bytes; downloads may redirect |

`Content-Type` identifies the response format. `Docker-Content-Digest`, when supplied, identifies the returned representation. Prefer Docker CLI authentication and inspection for routine work; see [Registries](../registries/README.md) for login, push, and pull.

## Related Topics

- [Dockerfile](../dockerfile/README.md)
- [Persistent storage](../storage/README.md)
- [Runtime architecture](../architecture/README.md)

## References

- [OCI image specification](https://github.com/opencontainers/image-spec)
- [OCI distribution specification](https://github.com/opencontainers/distribution-spec)
- [Docker imagetools inspect](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/)
- [Registry token authentication](https://docs.docker.com/reference/api/registry/auth/)

## Attribution

The OCI anatomy material on this page is adapted from the user-supplied “День 1: анатомия OCI-образа” by Артур Крюков (Artur Kryukov), copyright 2026–2027, supplied under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Changes include English translation, Docker/Buildx commands in place of Podman/skopeo, reference-oriented organization, and corrections to tag and digest explanations. This adapted page is shared under the same license; this notice does not relicense the rest of the repository.

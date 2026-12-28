# Image Commands

[Images](README.md)

## Inspect and Manage

Check `docker context show` before modifying daemon resources. Replace `IMAGE` with a name or ID and `ARCHIVE` with a chosen file path.

| Command | Purpose |
| --- | --- |
| `docker pull nginx:alpine` | Pull the host-compatible image from Docker Hub |
| `docker pull --platform linux/amd64 nginx:alpine` | Request a specific platform |
| `docker image ls --digests` | List local images and known repository digests |
| `docker image inspect IMAGE` | Read local configuration, platform, and layer metadata |
| `docker image inspect --format '{{json .RepoDigests}}' IMAGE` | Inspect registry references; locally built images may have none |
| `docker image history IMAGE` | Inspect build history; output may reveal build-time values |
| `docker buildx imagetools inspect IMAGE` | Read remote manifests and platform descriptors |
| `docker tag IMAGE handbook-demo:current` | Add or reassign a local tag without copying layers |
| `docker image save --output ARCHIVE IMAGE` | Save an image archive; **overwrites the output file** if it exists |
| `docker image load --input ARCHIVE` | Import an archive; can reassign existing local tags |
| `docker system df` | Summarize local storage use |

For exact content, pull `REGISTRY/REPOSITORY@sha256:DIGEST` using a verified full digest. A platform manifest and a multi-platform index have different digests. See [OCI anatomy](README.md) for interpretation and the explicit Buildx OCI exporter.

`docker container export` exports a container filesystem, not a distributable image with its original config and history; mounted volume contents are excluded. Use image save/load when transferring local images. Use [registry push/pull](../registries/README.md) for normal distribution.

## Cleanup

| Command | Destructive effect |
| --- | --- |
| `docker image rm IMAGE` | **Removes a local image reference**, and unreferenced image data when eligible; does not delete the registry copy |
| `docker image prune` | **Removes eligible dangling images** after confirmation |
| `docker builder prune` | **Deletes unused build cache** after confirmation; later builds may be slower |

List resources first and avoid broad forced cleanup on shared hosts. Image cleanup does not replace deliberate [volume management](../storage/README.md).

## References

- [Docker image CLI](https://docs.docker.com/reference/cli/docker/image/)
- [Image save](https://docs.docker.com/reference/cli/docker/image/save/)
- [Container export](https://docs.docker.com/reference/cli/docker/container/export/)

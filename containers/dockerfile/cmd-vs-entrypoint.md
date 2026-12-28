# CMD vs ENTRYPOINT

[Dockerfile](README.md)

## Overview

`ENTRYPOINT` selects the executable; `CMD` provides its default arguments or, without an entrypoint, a default command. Exec form uses a JSON array and directly starts the process without adding a shell.

```dockerfile
FROM alpine:3.22
ENTRYPOINT ["printf", "%s\n"]
CMD ["hello"]
```

If this Dockerfile is built as `handbook-greeting:local`:

| Command | Effective command |
| --- | --- |
| `docker run --rm handbook-greeting:local` | `printf '%s\n' hello` |
| `docker run --rm handbook-greeting:local world` | `printf '%s\n' world` |
| `docker run --rm --entrypoint /bin/echo handbook-greeting:local changed` | `/bin/echo changed` |

Arguments after the image replace `CMD`. `--entrypoint` overrides the executable; provide the desired arguments explicitly. Each `--rm` run **removes the temporary container and writable layer** after completion.

## Shell and Signals

`CMD ["echo", "$HOME"]` prints the literal `$HOME` because no shell expands it. `CMD ["sh", "-c", "echo \"$HOME\""]` invokes a shell intentionally. Avoid shell form for a long-running entrypoint unless a shell is required and it correctly forwards signals.

If an entrypoint script performs setup, end it with `exec "$@"` to replace the script with the application. This helps the application receive the stop signal as the container's main process. Applications must still handle termination and child processes correctly.

## Related Topics

- [Instructions](instructions.md)
- [Docker lifecycle management](../docker/README.md)
- [Compose command overrides](../docker-compose/commands.md)

## References

- [Dockerfile CMD](https://docs.docker.com/reference/dockerfile/#cmd)
- [Dockerfile ENTRYPOINT](https://docs.docker.com/reference/dockerfile/#entrypoint)

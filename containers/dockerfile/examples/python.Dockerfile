# Inherit the base image's layers; this tag is mutable.
FROM python:3.13-slim
# Sets configuration and can add a directory to the filesystem.
WORKDIR /site
# Adds a filesystem layer containing the generated index.html.
RUN printf '%s\n' 'Hello from Python' > index.html
# Configuration only: run without root; the site only needs read access.
USER 10001:10001
# Documentation only; docker run -p publishes the host port.
EXPOSE 8080
# Configuration only: start at runtime, not during the build.
CMD ["python", "-m", "http.server", "8080", "--bind", "0.0.0.0"]

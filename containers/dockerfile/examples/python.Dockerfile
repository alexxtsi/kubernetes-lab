FROM python:3.13-slim
WORKDIR /site
RUN printf '%s\n' 'Hello from Python' > index.html
USER 10001:10001
EXPOSE 8080
CMD ["python", "-m", "http.server", "8080", "--bind", "0.0.0.0"]

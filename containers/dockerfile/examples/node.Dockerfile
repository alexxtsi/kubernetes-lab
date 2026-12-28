# Reuse Node's base layers without installing additional packages.
FROM node:24-alpine
# Can create /app as a filesystem change as well as setting the default path.
WORKDIR /app
# Configuration only: use the non-root account already provided by the base.
USER node
# Does not publish a port or create a filesystem layer.
EXPOSE 8080
# The inline program is image configuration, not a file added by COPY or RUN.
CMD ["node", "-e", "require('node:http').createServer((req, res) => { res.writeHead(200, {'Content-Type': 'text/plain'}); res.end('Hello from Node.js\\n'); }).listen(8080, '0.0.0.0')"]

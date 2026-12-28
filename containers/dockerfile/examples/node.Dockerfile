FROM node:24-alpine
WORKDIR /app
USER node
EXPOSE 8080
CMD ["node", "-e", "require('node:http').createServer((req, res) => { res.writeHead(200, {'Content-Type': 'text/plain'}); res.end('Hello from Node.js\\n'); }).listen(8080, '0.0.0.0')"]

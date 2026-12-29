FROM node:20-alpine
WORKDIR /app
COPY package.json ./
COPY bin/ ./bin/
RUN chmod +x ./bin/webgate-mcp.js
USER node
ENTRYPOINT ["node", "/app/bin/webgate-mcp.js"]

FROM node:20

WORKDIR /app

# Copy package files first for better layer caching
COPY src/bpmn_layout_server/package*.json ./

# Install dependencies (this layer will be cached if package.json doesn't change)
RUN npm ci --only=production=false

# Copy source code
COPY src/bpmn_layout_server .

EXPOSE 3001

CMD ["node", "server.js"]
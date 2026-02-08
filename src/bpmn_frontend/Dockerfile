FROM node:20 AS build-stage
WORKDIR /app

# Copy package files first for better layer caching
COPY src/bpmn_frontend/package*.json ./

# Install dependencies (this layer will be cached if package.json doesn't change)
RUN npm ci --only=production=false

# Copy source code
COPY src/bpmn_frontend .

ARG VITE_API_BASE_URL
ARG VITE_LAYOUT_BASE_URL
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ENV VITE_LAYOUT_BASE_URL=${VITE_LAYOUT_BASE_URL}

# Build the application
RUN npm run build

FROM nginx:stable-alpine AS production-stage
COPY --from=build-stage /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
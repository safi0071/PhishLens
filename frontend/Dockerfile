# PhishLens Angular tier — build then serve as static assets behind nginx.

FROM node:22-alpine AS build

ARG API_BASE_URL=http://localhost:8080
ARG APP_VERSION=v1.0.0
WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

# The API base URL is a build-time constant in the production bundle, so it is
# substituted here rather than read at runtime.
RUN if [ -f src/environments/environment.prod.ts ]; then \
      sed -i "s#apiBaseUrl: *'[^']*'#apiBaseUrl: '${API_BASE_URL}'#" \
        src/environments/environment.prod.ts; \
    fi \
 && npm run build -- --configuration production

FROM nginx:1.27-alpine AS runtime

ARG APP_VERSION=v1.0.0
ENV APP_VERSION=${APP_VERSION}

RUN apk add --no-cache curl
COPY --from=build /app/dist/ /tmp/dist/
# Angular's output directory name varies by project; flatten whatever it built.
RUN set -e; \
    SRC=$(find /tmp/dist -name index.html -print -quit | xargs dirname); \
    rm -rf /usr/share/nginx/html/*; \
    cp -r "$SRC"/* /usr/share/nginx/html/; \
    rm -rf /tmp/dist

COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://localhost/ || exit 1

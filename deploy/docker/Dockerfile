FROM node:22-alpine AS build
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
COPY demos/ /app/demos/
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine
COPY deploy/docker/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build --chown=nginx:nginx /app/web/build/ /srv/second-pass/
EXPOSE 8080

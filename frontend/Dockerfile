FROM node:22-alpine AS base

WORKDIR /app

COPY package.json package-lock.json ./

# Development
FROM base AS development

RUN npm ci

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev"]

# Build
FROM base AS build

RUN npm ci

COPY . .

RUN VITE_API_URL=/api/v1 npm run build

# Production
FROM nginx:1.30.6-alpine3.24 AS production

COPY --chown=0:0 --chmod=644 nginx-main.conf /etc/nginx/nginx.conf
COPY --chown=0:0 --chmod=644 nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=build /app/dist /usr/share/nginx/html

USER nginx

RUN test -r /etc/nginx/nginx.conf \
    && test -r /etc/nginx/conf.d/default.conf

EXPOSE 8080
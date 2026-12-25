FROM node:22-alpine AS build
WORKDIR /workspace

COPY app/frontend/package.json app/frontend/package-lock.json app/frontend/
COPY docs/design-system docs/design-system
COPY app/frontend app/frontend

WORKDIR /workspace/app/frontend
RUN npm ci --ignore-scripts
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:1.27-alpine
COPY app/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/app/frontend/dist /usr/share/nginx/html
EXPOSE 80

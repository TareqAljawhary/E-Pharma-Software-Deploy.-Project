# One Dockerfile for both React websites (built with Vite, served by nginx).
#   shop:   docker build -f docker/frontend.Dockerfile --build-arg APP=frontend -t epharma-shop .
#   panel:  docker build -f docker/frontend.Dockerfile --build-arg APP=frontend-panel -t epharma-panel .
# The build context is the repository root because the panel re-uses code from frontend/src.

# ---- stage 1: build the static website ----
FROM node:22-alpine AS build
ARG APP=frontend
# The address the browser uses to reach the API, and the two websites (baked in at build time)
ARG VITE_API_URL=http://localhost:8000
ARG VITE_SHOP_URL=http://localhost:5173
ARG VITE_PANEL_URL=http://localhost:5174
ENV VITE_API_URL=$VITE_API_URL VITE_SHOP_URL=$VITE_SHOP_URL VITE_PANEL_URL=$VITE_PANEL_URL
WORKDIR /src
# install the shop's packages (the panel imports shared files from it) and the chosen app's packages
COPY frontend/package*.json frontend/
COPY frontend-panel/package*.json frontend-panel/
RUN cd frontend && npm ci --no-audit --no-fund \
    && if [ "$APP" = "frontend-panel" ]; then cd ../frontend-panel && npm ci --no-audit --no-fund; fi
COPY frontend/ frontend/
COPY frontend-panel/ frontend-panel/
RUN cd "$APP" && npm run build

# ---- stage 2: a small web server with only the built files ----
FROM nginx:1.29-alpine
ARG APP=frontend
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/${APP}/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1

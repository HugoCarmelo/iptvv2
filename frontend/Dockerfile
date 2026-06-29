# =============================================================================
# Frontend IPTV Web Player — multi-stage build
# Stage 1 (builder) : Node 20 → compile le bundle React/Vite
# Stage 2 (runtime) : nginx alpine → sert les fichiers statiques + proxy API
# Multi-arch : ARM64 (RPi 4) + AMD64 (dev)
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1 — Build
# -----------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

# Couche dépendances (cache Docker) : package.json seul d'abord
COPY package.json package-lock.json* ./
# npm ci = install reproductible depuis le lockfile (CI-friendly)
RUN npm ci

# Code source + build
COPY . .
RUN npm run build
# → génère /app/dist (Vite)

# -----------------------------------------------------------------------------
# Stage 2 — Runtime (image finale légère)
# -----------------------------------------------------------------------------
FROM nginx:alpine

# Config nginx custom (remplace la conf par défaut)
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copie UNIQUEMENT le build (pas les node_modules → image minimale)
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

# Healthcheck : nginx répond-il ?
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q --spider http://localhost:80/ || exit 1

# nginx en foreground (requis dans un conteneur)
CMD ["nginx", "-g", "daemon off;"]

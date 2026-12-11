# 1) Build Vite  2) Fichiers statiques servis par nginx, qui relaie /api vers le backend
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.29-alpine
# Les fichiers de /etc/nginx/templates sont traités par envsubst au démarrage :
# ${BACKEND_URL} est remplacé par la variable d'environnement du conteneur.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
ENV BACKEND_URL=http://backend:5000
EXPOSE 80

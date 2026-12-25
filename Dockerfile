# Zwei Images aus einer Datei: "web" (Oberfläche) und "discovery" (Suche, Sammlung, API).
FROM nginx:alpine AS web
COPY server/nginx.conf /etc/nginx/conf.d/default.conf
COPY web/ /usr/share/nginx/html/

FROM python:3.13-alpine AS discovery
WORKDIR /app
COPY server/server.py server/auth.py server/node64.py /app/server/
CMD ["python3", "-B", "/app/server/server.py", "--port", "8766"]

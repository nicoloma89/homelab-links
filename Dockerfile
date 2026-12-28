# Two images from one file: "web" (user interface) and "discovery" (scanner, collection, API).
FROM nginx:alpine AS web
COPY server/nginx.conf /etc/nginx/conf.d/default.conf
COPY web/ /usr/share/nginx/html/
COPY server/https-certificate.sh /docker-entrypoint.d/40-https-certificate.sh
RUN apk add --no-cache openssl && chmod +x /docker-entrypoint.d/40-https-certificate.sh

FROM python:3.13-alpine AS discovery
WORKDIR /app
COPY server/*.py /app/server/
CMD ["python3", "-B", "/app/server/server.py", "--port", "8766"]

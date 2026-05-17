FROM nginx:alpine

# Copy index.html
COPY index.html /usr/share/nginx/html/index.html.template

# Configure Nginx to listen on the port provided by Cloud Run (default 8080)
# We replace the default port 80 with 8080 in the config
RUN sed -i 's/listen\(.*\)80;/listen 8080;/g' /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["/bin/sh", "-c", "envsubst < /usr/share/nginx/html/index.html.template > /usr/share/nginx/html/index.html && nginx -g 'daemon off;'"]

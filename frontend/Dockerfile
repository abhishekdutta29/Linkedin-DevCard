# Use Nginx base image
FROM nginx:alpine

# Install envsubst (included in gettext package)
RUN apk add --no-cache gettext

# Set working directory
WORKDIR /usr/share/nginx/html

# Copy the static file
COPY index.html .

# Default environment variable (can be overridden at runtime)
ENV BACKEND_URL=http://localhost:8080

# Expose port 80
EXPOSE 80

# Use a shell command to replace the variable and start Nginx
CMD ["/bin/sh", "-c", "envsubst '$BACKEND_URL' < index.html > index.html.tmp && mv index.html.tmp index.html && nginx -g 'daemon off;'"]

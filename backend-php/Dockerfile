# PhishLens PHP application tier — Apache + mod_php
# Multi-stage: Composer resolves the dev toolchain in the builder; the runtime
# image carries no vendor/ at all, because the service itself depends only on
# PHP extensions.

FROM composer:2 AS deps
WORKDIR /build
COPY composer.json composer.lock* ./
RUN composer install --no-dev --no-scripts --no-interaction --prefer-dist || true

FROM php:8.3-apache AS runtime

ARG APP_VERSION=v1.0.0
ENV APP_VERSION=${APP_VERSION} \
    APACHE_DOCUMENT_ROOT=/var/www/html/public \
    DB_PATH=/var/www/html/storage/phishlens.sqlite

# libsqlite3-dev supplies the headers docker-php-ext-install needs to compile
# pdo_sqlite; without them configure fails on "Package 'sqlite3' not found".
# pdo itself is already built into php:8.3-apache, so only pdo_sqlite is added.
# apt lists are cleaned AFTER the extension build, not before.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl libsqlite3-dev \
 && docker-php-ext-install pdo_sqlite \
 && a2enmod rewrite headers \
 && rm -rf /var/lib/apt/lists/*

# Serve from public/ and let the front controller handle routing.
RUN sed -ri -e 's!/var/www/html!${APACHE_DOCUMENT_ROOT}!g' /etc/apache2/sites-available/*.conf \
 && sed -ri -e 's!/var/www/!${APACHE_DOCUMENT_ROOT}!g' /etc/apache2/apache2.conf /etc/apache2/conf-available/*.conf \
 && printf '<Directory /var/www/html/public>\n\tAllowOverride All\n\tRequire all granted\n</Directory>\n' \
      > /etc/apache2/conf-available/phishlens.conf \
 && a2enconf phishlens

WORKDIR /var/www/html
COPY --from=deps /build/vendor ./vendor
COPY src/ ./src/
COPY public/ ./public/
COPY composer.json ./

RUN mkdir -p storage \
 && chown -R www-data:www-data /var/www/html \
 && chmod -R 775 storage

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://localhost/api/health || exit 1

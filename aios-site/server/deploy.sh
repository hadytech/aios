#!/bin/sh
# Put the built site on the server. Run on the server, from this folder (needs nginx and certbot).
#   sudo sh deploy.sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Run as root: sudo sh deploy.sh"; exit 1; }
command -v nginx >/dev/null && command -v certbot >/dev/null && command -v rsync >/dev/null || { echo "Install first: apt install -y nginx certbot rsync python3"; exit 1; }
H=$(cd "$(dirname "$0")/.." && pwd)
WWW=/var/www/aios.orqoyin.uz
python3 "$H/src/build.py"
mkdir -p "$WWW/public/download" "$WWW/public/debian"
# copy the site but leave the repository and downloads in place
# anchored excludes: only the top-level download/ and debian/ stay untouched (uz/download and tk/download are pages)
rsync -a --delete --exclude /download/ --exclude /debian/ "$H/public/" "$WWW/public/"
install -m 644 "$H/public/download/index.html" "$WWW/public/download/index.html"
install -m 644 "$H/server/aios.orqoyin.uz.conf" /etc/nginx/sites-available/aios.orqoyin.uz.conf
ln -sf /etc/nginx/sites-available/aios.orqoyin.uz.conf /etc/nginx/sites-enabled/aios.orqoyin.uz.conf
if [ ! -d /etc/letsencrypt/live/aios.orqoyin.uz ]; then
  # first time: get a certificate with the http-only part, then load the full config
  sed -n '1,/^}/p' "$H/server/aios.orqoyin.uz.conf" > /etc/nginx/sites-available/aios.orqoyin.uz.conf
  nginx -t && systemctl reload nginx
  certbot certonly --webroot -w "$WWW/public" -d aios.orqoyin.uz
  install -m 644 "$H/server/aios.orqoyin.uz.conf" /etc/nginx/sites-available/aios.orqoyin.uz.conf
fi
nginx -t && systemctl reload nginx
echo "aios.orqoyin.uz is up"

# Deploying SensorLens

This guide installs SensorLens on a Linux server with nginx and systemd. Replace every `<PLACEHOLDER>`
as described in the README, section "Configuration". Commands that need root are prefixed with `sudo`.

## 1. First installation

### 1.1 User, directories, files

```bash
sudo useradd --system --home-dir /var/lib/sensorlens --create-home --shell /usr/sbin/nologin <SERVICE_USER>
sudo install -d -o <SERVICE_USER> -g <SERVICE_USER> <DOCROOT>/obiettivi <CACHE_DIR>
sudo install -d <INSTALL_DIR> <INSTALL_DIR>/resolving-power

# from a checkout of this repository
python3 scripts/set-site-url.py https://<SERVER_NAME>/      # your public URL (see README)
sudo install -m 644 tools/updater/sensorlens_web_server.py tools/updater/sensorlens_update.py \
     tools/updater/conta-foto.py tools/updater/sensorlens_cameras_update.py \
     tools/updater/camera-specs.json <INSTALL_DIR>/
sudo install -m 644 tools/resolving-power/*.py <INSTALL_DIR>/resolving-power/
sudo cp -a site/. <DOCROOT>/obiettivi/
sudo chown -R <SERVICE_USER>:<SERVICE_USER> <DOCROOT>/obiettivi
```

The service user must be able to write `<DOCROOT>/obiettivi/` (`lenses.json`, `lens-img/`,
`fotocamere.json`, `cam-img/`, `update-status.json`) and `<CACHE_DIR>`. It needs no other write access.

### 1.2 systemd units

```bash
for f in deploy/systemd/sensorlens-{web,catalog,sources,cameras,update-alert}.service \
         deploy/systemd/sensorlens-{catalog,sources,cameras}.timer; do
  sed -e 's#<SERVICE_USER>#sensorlens#g' -e 's#<INSTALL_DIR>#/opt/sensorlens#g' \
      -e 's#<DOCROOT>#/srv/sensorlens#g' -e 's#<CACHE_DIR>#/var/cache/sensorlens#g' \
      -e 's#<BIND_ADDR>#127.0.0.1#g' -e 's#<PORT>#8099#g' "$f" \
    | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now sensorlens-web.service sensorlens-catalog.timer sensorlens-sources.timer \
     sensorlens-cameras.timer
systemctl status sensorlens-web.service --no-pager
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8099/obiettivi/        # 200
```

(The `sed` values are examples; use your own.) `sensorlens-web.service` uses `ProtectHome=true`, so keep
`<DOCROOT>`, `<CACHE_DIR>` and `<INSTALL_DIR>` outside `/home`, or drop that line.

If the origin runs on a different machine from nginx, bind it to an address reachable only from the proxy
and firewall the port.

### 1.3 nginx and certificate

```bash
sudo install -m 644 deploy/nginx/conf.d/sensorlens-limits.conf /etc/nginx/conf.d/
sudo install -m 644 deploy/nginx/snippets/sensorlens-*.conf /etc/nginx/snippets/
sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \
    deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
sudo sed -i -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' /etc/nginx/snippets/sensorlens-proxy-params.conf
```

The HTTPS server block needs a certificate before nginx accepts it. Issue it first with only the HTTP
block active (comment out the `listen 443` server, or use a temporary HTTP-only vhost), then:

```bash
sudo ln -s ../sites-available/sensorlens /etc/nginx/sites-enabled/sensorlens
sudo certbot certonly --webroot -w /var/www/html -d <SERVER_NAME> --non-interactive --agree-tos -m <ADMIN_EMAIL>
sudo nginx -t && sudo systemctl reload nginx
```

Do not run `certbot --nginx` on this vhost: it rewrites the file. Renewal works through the
`/.well-known/acme-challenge/` location on port 80.

### 1.4 Optional: dynamic DNS

Only needed when the server is behind a changing public IPv4 and your DNS or hosting provider offers an
update URL ("webcall").

```bash
sudo install -m 755 deploy/ddns/sensorlens-ddns.sh <INSTALL_DIR>/
sudo -u <SERVICE_USER> -H sh -c 'mkdir -p ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns && \
  chmod 700 ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns'
sudo -u <SERVICE_USER> -H cp deploy/ddns/env.example ~<SERVICE_USER>/.config/sensorlens-ddns/env
sudo -u <SERVICE_USER> -H chmod 600 ~<SERVICE_USER>/.config/sensorlens-ddns/env
# edit the env file and put the real webcall URL in SENSORLENS_DDNS_URL (never commit it)
# install sensorlens-ddns.service and .timer like the other units, then:
sudo systemctl enable --now sensorlens-ddns.timer
journalctl -u sensorlens-ddns.service -n 20 --no-pager   # never shows the URL
```

### 1.5 Checks from outside (HTTPS)

```bash
B=https://<SERVER_NAME>
for p in / /sw.js /manifest.webmanifest /lenses.json /fotocamere.json /icon-maskable-192.png /screenshots/mobile-1.png; do
  printf '%s ' "$p"; curl -so /dev/null -w '%{http_code} %{content_type}\n' $B$p; done   # all 200
curl -sI $B/sw.js | grep -i -E '^cache-control|^content-type'        # no-cache, javascript
curl -sI $B/ | grep -i '^content-security-policy'                    # contains worker-src 'self'
for p in /obiettivi/ /index.v0.html /lenses.json.bak-1 /cam-img/x.txt; do
  printf '%s ' "$p"; curl -so /dev/null -w '%{http_code}\n' $B$p; done                  # all 404
curl -so /dev/null -w '%{http_code}\n' -X POST $B/                   # 405
```

If `sw.js` does not arrive as JavaScript, add `proxy_hide_header Content-Type;` and
`add_header Content-Type "text/javascript; charset=utf-8" always;` to `location = /sw.js`. A service worker
served as `text/html` does not register (the page still works).

## 2. Updating to a new version

Prepare a package with the changed files and a `SHA256SUMS` file. Order: **nginx first, then new files,
`index.html` last.** If any checksum does not match, stop without overwriting anything.

```bash
cd <package> && sha256sum -c SHA256SUMS

# nginx, only if the package changes it
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP
sudo cp -a /etc/nginx/snippets/sensorlens-security-headers.conf \
           /etc/nginx/snippets/.sensorlens-security-headers.conf.bak-<prev>-$STAMP
sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff   # must be clean
sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails: restore the .bak files and stop

# site files, as <SERVICE_USER>
cd <DOCROOT>/obiettivi
cp -p index.html index.v<prev>.html
cp -p manifest.webmanifest manifest.v<prev>.webmanifest
# copy new files; index.html and manifest.webmanifest as *.new, check their sha256, then:
mv manifest.webmanifest.new manifest.webmanifest
mv index.html.new index.html      # last
```

Upgrading from 0.9.0 to 0.10.0: add the two new vhost locations (`location = /fotocamere.json` and
`location ~* ^/cam-img/...`, see `deploy/nginx/sensorlens`), copy `fotocamere.json` and `cam-img/` before
`sw.js` and `index.html`, install `sensorlens_cameras_update.py`, `camera-specs.json` and the
`sensorlens-cameras` units, then `sudo systemctl daemon-reload && sudo systemctl enable --now
sensorlens-cameras.timer`. Do not run the camera updater with `--force` right away if you want to keep the
shipped `fotocamere.json` until the first nightly run.

Upgrading from 0.10.0 to 0.11.0: install the camera updater 1.3 (`sensorlens_cameras_update.py`) and the new
`camera-specs.json` **before** the next nightly run, otherwise the old updater rewrites `fotocamere.json` with
the old format table. Then copy `fotocamere.json`, `privacy-cookie.html`, `sw.js` and `index.html` (last).
If the first 0.11.0 cut (v9j.3, camera updater 1.2) is installed, the same steps apply; the page migrates the
removed format id `mf48` to `mf49` by itself. No new units, no
`daemon-reload`. Optional vhost change: `location = /fotocamere.json` now sends `Cache-Control: no-cache`
(see `deploy/nginx/sensorlens`); apply it with the usual backup, `nginx -t` and reload. The public
`update-status.json` now carries a generic `last_error` for the camera updater; the detailed error stays in
`<CACHE_DIR>/sensorlens/cameras-state.json` and in the journal.

Upgrading from 0.11.0 to 0.12.0: copy the 13 `hero/dof-*.webp` files first (already covered by the
`^/hero/` vhost location), then `sw.js` and `privacy-cookie.html`, then `index.html` (last). Back up
`index.html`, `sw.js` and `privacy-cookie.html` first (for example `index.v<prev>.html`, `sw.v<prev>.js`,
`privacy-cookie.v<prev>.html`, all outside the allowlist). No vhost, unit, updater or data file changes, no
`daemon-reload`. The new service worker (`sensorlens-v9l-2`) deletes the old caches on activation. Rollback:
restore the backups; the 0.11.0 service worker clears the 0.12.0 caches in turn.

If the first 0.12.0 cut (v9l) is installed: copy `hero/dof-scene-person.webp`, `sw.js`, `privacy-cookie.html`
and `index.html` (last), then make the old `hero/dof-scene-subject.webp` unreachable (delete it, or rename it
without the `.webp` extension so the vhost no longer serves it). Files in `hero/` are served as immutable, which
is why the new subject has a new name.

Backups start with a dot and live outside `sites-enabled/`, so nginx never loads them. Backups of the page
(`index.v*.html`) are not in the vhost allowlist, so they are never public. No restart of
`sensorlens-web.service`, no `daemon-reload`, no timer, updater or DDNS changes unless the package needs them.
Then repeat the checks of section 1.5.

## 3. Rollback

```bash
cd <DOCROOT>/obiettivi
cp -p index.v<prev>.html index.html
cp -p manifest.v<prev>.webmanifest manifest.webmanifest
# to remove the service worker from browsers that installed it, copy rollback/sw.js to obiettivi/sw.js:
# it unregisters itself and clears its caches. Keep it for a few weeks, then delete sw.js.
# nginx, with the STAMP of the update:
sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP /etc/nginx/sites-available/sensorlens
sudo nginx -t && sudo systemctl reload nginx
```

If you roll nginx back to a version without `location = /sw.js`, the rollback service worker is no longer
served. Keep that location until the rollback service worker has taken effect.

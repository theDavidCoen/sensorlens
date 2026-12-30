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
```

Now copy the site with the shared block of section 2.1 (its backup and snapshot lines can be skipped on a first
setup, because nothing exists yet), then run the seed block below. The seed block is for a FIRST SETUP
ONLY, never on an update. `--ignore-existing` means: a file that already exists is never replaced, and a file
that does not exist yet IS created. So on a first setup it creates the starter catalogue and the starter
photos, and it would also add every new photo of the repository to the live photo folders if it were run on an
update, which is one more reason not to run it then.

<!-- deploy-first-install-begin -->
```bash
sudo rsync -a --ignore-existing site/lenses.json site/fotocamere.json site/update-status.json site/resolving-power.json <DOCROOT>/obiettivi/
sudo rsync -a --ignore-existing site/lens-img/ <DOCROOT>/obiettivi/lens-img/
sudo rsync -a --ignore-existing site/cam-img/ <DOCROOT>/obiettivi/cam-img/
```
<!-- deploy-first-install-end -->

Then give the service user the folder:

```bash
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

(The substitution values are examples; use your own.) `sensorlens-web.service` uses `ProtectHome=true`, so keep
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
sudo -u <SERVICE_USER> -H sh -c 'mkdir -p ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns && chmod 700 ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns'
sudo -u <SERVICE_USER> -H cp deploy/ddns/env.example ~<SERVICE_USER>/.config/sensorlens-ddns/env
sudo -u <SERVICE_USER> -H chmod 600 ~<SERVICE_USER>/.config/sensorlens-ddns/env
# edit the env file and put the real webcall URL in SENSORLENS_DDNS_URL (never commit it)
# set up sensorlens-ddns.service and .timer like the other units, then:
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
`add_header Content-Type "text/javascript; charset=utf-8" always;` to the `sw.js` location block. A service worker
served as `text/html` does not register (the page still works).

## 2. Updating to a new version

Prepare a package with the changed files and a `SHA256SUMS` file. Order: **nginx first, then new files,
`index.html` last.** If any checksum does not match, stop without overwriting anything.

> **Server-generated files.** The live docroot holds files that the server itself writes and refreshes:
> the lens catalogue, the camera catalogue, the status file, the resolving-power file, the two photo folders
> and the Digital Asset Links file in the well-known folder. An update never copies, replaces or restores any of
> them from a package or from this repository. They are not part of an update package.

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
```

### 2.1 Copying the site files (shared block, first and every update)

Run this from a checkout of the release (its site folder). Order: back up, snapshot, the shared block
(`sw.js` before `index.html`, which goes last), snapshot again, compare.

```bash
sudo install -d <BACKUP_DIR>
sudo cp -a <DOCROOT>/obiettivi/lenses.json <DOCROOT>/obiettivi/fotocamere.json <DOCROOT>/obiettivi/update-status.json <DOCROOT>/obiettivi/resolving-power.json <BACKUP_DIR>/
sudo cp -a <DOCROOT>/obiettivi/lens-img <DOCROOT>/obiettivi/cam-img <BACKUP_DIR>/
sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html
sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js
sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest
python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > before.json
```

<!-- deploy-site-begin -->
```bash
sudo rsync -a -i --dry-run --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
sudo rsync -a --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/sw.js <DOCROOT>/obiettivi/sw.js
sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/index.html <DOCROOT>/obiettivi/index.html
```
<!-- deploy-site-end -->

The first line is a dry run: its output must not list any of the server-generated files. Then:

```bash
python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > after.json
python3 scripts/check-live-catalogue.py compare before.json after.json
```

The compare must exit 0. If it does not, stop. Put the backed up generated files back by hand from the backup
folder of the first block of this section, with a copy that keeps the modification time (the freshness of the
lens catalogue is its file modification time). Then let the server refresh itself with its own one-shot
services. They carry the right user, the cache folder, the site folder and the shared lock, so no updater is
ever started by hand:

```bash
systemctl --user start sensorlens-cameras.service sensorlens-catalog.service
```

These start exactly what the nightly timers start, and nothing is forced. The camera service refreshes
`fotocamere.json` when its `updated_at` is older than 20 hours, which is the case for the copy in this
repository, and it keeps the old file when it fails. If the shared lock is held by the lens refresh, the camera service waits for it up to 45 minutes and then gives up. The lens service refreshes `lenses.json` only when the
file is older than 36 hours by modification time and the server is not in its 15 minute error backoff; for a
file that looks fresh it does nothing and exits 0, if the shared lock is held it exits 0 at once without scraping, and during the backoff it exits 1 without scraping. There is
no documented way to force a lens refresh: wait for the next scheduled run (`sensorlens-catalog.timer` runs at
03:17 plus up to 30 minutes, `sensorlens-cameras.timer` at 03:57 plus up to 15 minutes) or for the backoff to
end. Then compare the snapshots again with the two snapshot lines above.

Historical notes for installs that still run 0.9.x to 0.11.x. The 0.10.0 release added two vhost locations for
the camera catalogue and its photos (see `deploy/nginx/sensorlens`), the camera updater
(the camera updater script with `camera-specs.json`) and the `sensorlens-cameras` units; run
a systemd daemon reload and enable `sensorlens-cameras.timer`. The 0.11.0 release needs camera updater
1.3 and the new `camera-specs.json` installed BEFORE the next nightly run, otherwise the old updater rewrites
the camera catalogue with the old format table. The camera catalogue, the camera photos and the lens catalogue
are generated by the updaters on the server and are NEVER copied from a package or from this repository; to get
them, subject to the age rules in section 2.1, use the user service line of section 2.1. The page migrates the removed format id
`mf48` to `mf49` by itself. The public status file carries a generic `last_error` for the camera updater; the
detail stays in `<CACHE_DIR>/sensorlens/cameras-state.json` and in the journal. For these versions the page
files to copy are `privacy-cookie.html`, `sw.js` and `index.html` (last).

Upgrading from 0.11.0 to 0.12.0: copy the 13 `hero/dof-*.webp` files first (already covered by the
`^/hero/` vhost location), then `sw.js` and `privacy-cookie.html`, then `index.html` (last). Back up
`index.html`, `sw.js` and `privacy-cookie.html` first (for example `index.v<prev>.html`, `sw.v<prev>.js`,
`privacy-cookie.v<prev>.html`, all outside the allowlist). No vhost, unit, updater or data file changes, no
`daemon-reload`. The new service worker (`sensorlens-v9l-2`) deletes the old caches on activation. Rollback:
restore the backups; the 0.11.0 service worker clears the 0.12.0 caches in turn.

If the first 0.12.0 cut (v9l) is installed: copy `hero/dof-scene-person.webp`, `sw.js`, `privacy-cookie.html`
and `index.html` (last), then render the old `hero/dof-scene-subject.webp` unreachable (delete it, or give it a name
without the `.webp` extension so the vhost no longer serves it). Files in `hero/` are served as immutable, which
is why the new subject has a new name.

Backups start with a dot and live outside `sites-enabled/`, so nginx never loads them. Backups of the page
(`index.v*.html`) are not in the vhost allowlist, so they are never public. No restart of
`sensorlens-web.service`, no `daemon-reload`, no timer, updater or DDNS changes unless the package needs them.
Then repeat the checks of section 1.5.

## 3. Rollback

```bash
sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js
sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html
# nginx, with the STAMP of the update:
sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP /etc/nginx/sites-available/sensorlens
sudo nginx -t && sudo systemctl reload nginx
```

The fence puts the previous service worker back first, then the manifest, and the page last, in the same order
as section 4.4 does for 0.17.0 (the backups `sw.v<prev>.js` and `index.v<prev>.html` are made in section 2.1). Keep the `sw.js`
location block in the restored vhost so browsers can fetch it.

To remove the service worker from browsers that installed it, put `rollback/sw.js` in place as the live
`sw.js`: it unregisters itself and clears its caches. Keep it for a few weeks, then delete `sw.js`.

If you roll nginx back to a version without the `sw.js` location block, the rollback service worker is no longer
served. Keep that location until the rollback service worker has taken effect.

Rolling the page back from 2.4.0 to 2.3.0 loses nothing: the body lists of 2.4.0 live in the separate
`localStorage` key `sensorlens.v2.bodies`, which the 2.3.0 page never reads or writes, so they are there again
when 2.4.0 is back.

Rolling the page back from 2.1.0 to 2.0.0 can wipe the phone kit. Export a backup first. A 2.1.0 kit is
version 2 and includes `kits`, `activeKitId`, and `theme`. The 2.0.0 page cannot read that document. On
that page the next save replaces the `localStorage` key `sensorlens.v2` and the IndexedDB database
`sensorlens-v2` with an empty kit.

2.1.0 keeps a document it cannot read. The raw text stays in `sensorlens.v2` and is copied to
`sensorlens.v2.unreadable`. IndexedDB is tried before an empty kit, and a save does not replace either
store until a readable kit is loaded. An invalid `theme` is ignored and the rest of the kit is kept.
The 2.0.0 page has none of this.

## 4. Deploying 2.0.0

2.0.0 adds the phone interface on the same page, `site/.well-known/assetlinks.json` (a template until you
fill the signing fingerprint), and one nginx location for that file. The calculation engine is unchanged.
Do this on a checkout of the release, after `sha256sum -c SHA256SUMS`.

### 4.1 The well-known file (manual, never copied)

The Digital Asset Links file must be reachable at `https://<SERVER_NAME>/.well-known/assetlinks.json`. The
file in the repository is a template. It is NEVER copied to the server, by a tree copy or by a single command:
the live file is created or edited by hand on the server, with an editor, as the service user, and holds only
the SHA-256 fingerprints of the signing certificates of the Android app (see `docs/play-store-twa.md`).

Before editing, back the live file up:

```bash
sudo cp -a <DOCROOT>/obiettivi/.well-known/assetlinks.json <BACKUP_DIR>/
```

Do not commit a real keystore. See `docs/play-store-twa.md`.

### 4.2 nginx vhost

The 2.0.0 vhost adds `location = /.well-known/assetlinks.json`. Back up the live file, apply the package
diff, test, then reload. If `nginx -t` fails, restore the backup and stop.

```bash
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo nginx -t && sudo systemctl reload nginx
```

If the package has no diff and you are installing the vhost from the repo instead:

```bash
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \
  deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
sudo nginx -t && sudo systemctl reload nginx
```

### 4.3 Site files, service worker first

Copy the site files with the shared block of section 2.1: it backs up the page and the service worker, copies
everything except the server-generated files and `index.html`, then installs `sw.js` before `index.html`, so a
reload never pairs a new page with the previous service worker. Nothing else is copied by hand.

Check from outside:

```bash
curl -sI https://<SERVER_NAME>/sw.js | grep -i -E '^cache-control|^content-type'
curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/.well-known/assetlinks.json   # 200
curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/                              # 200
```

The service worker cache for 2.7.0 is `sensorlens-v2-9`. Older releases used `sensorlens-v2-8` (2.6.1), `sensorlens-v2-7` (2.6.0), `sensorlens-v2-6` (2.5.0), `sensorlens-v2-5` (2.4.0), `sensorlens-v2-4` (2.3.0), `sensorlens-v2-3` (2.2.0) and `sensorlens-v2-1` (2.0.0); activation deletes older `sensorlens-*` caches.
No unit, updater, or `daemon-reload` change is required for 2.7.0.

### 4.4 Rollback to 0.17.0

Restore the three backups, then the nginx backup from the same `STAMP`. `nginx -t` before the reload.
Keep the `sw.js` location block in the restored vhost so browsers can fetch the old worker.

```bash
sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js
sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html
sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP /etc/nginx/sites-available/sensorlens
sudo nginx -t && sudo systemctl reload nginx
```

The 0.17.0 worker (`sensorlens-v9m-8`) deletes `sensorlens-v2-1-*` on activation. To drop the installed
worker entirely, use `rollback/sw.js` as in section 3.

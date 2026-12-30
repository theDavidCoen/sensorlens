# Cookie and storage audit

Date: 13 November 2026. Scope: the page (`site/index.html`, audited on v9g; v9i adds only the service worker
cache, see section 5) and the origin server `tools/updater/sensorlens_web_server.py`.
This is not legal advice; it is a technical check of the code and, at runtime, of a visit with headless
Chrome and a fresh profile.

## Result

Only **technical** storage on the user's device (`localStorage`, IndexedDB for the 2.0.0 phone kit, and the service worker cache since v9i),
no cookies, no profiling, no third-party resources. Under the Italian Data Protection Authority (Garante)
cookie guidelines of 10 June 2021 **no consent banner is required**. An information page
(`privacy-cookie.html`) is linked from the footer. **No** banner was added.

## 1. `document.cookie`

No occurrence in the page, in `script_v8.js`, in `vis_v9e.js` or in the other scripts. At runtime, after a
full visit (calculator, lens choice, guide opened), `document.cookie` is the empty string.

## 2. `Set-Cookie` header (server)

The server (`do_GET`, `lenses()`, `update()`, static files via `http.server`) never sends `Set-Cookie`.
`lenses.json` responses carry `Cache-Control: no-cache`, `ETag`, `Last-Modified`, `X-Lenses-State`,
`X-Lenses-Updated-At`, `X-Lenses-TTL`. Runtime check: no response of the visit has `Set-Cookie`.

## 3. `localStorage` (what and why)

All keys use the `equivFF.` prefix, stay on the same origin and are never sent to the server.

| Key | Purpose |
| --- | --- |
| `equivFF.theme` | light/dark theme chosen by the user |
| `equivFF.unit` | millimetres or inches in the sensor card |
| `equivFF.formato` | last selected sensor format |
| `equivFF.input` | last typed focal length and aperture |
| `equivFF.lente` | lens chosen from the catalogue (identifier and zoom) |
| `equivFF.suono` | dial sound on or off |
| `equivFF.flow` | calculator steps already completed |
| `equivFF.mp` | megapixels entered for the resolving power |
| `equivFF.camera` | camera chosen in step 1 (catalogue identifier), since 0.10.0 |
| `equivFF.origine` | whether step 1 was completed with a camera (`cam`) or a sensor format (`fmt`), since 0.10.0 |
| `equivFF.mpAuto` | identifier of the camera that filled in the resolution (so a manual value is never overwritten), since 0.10.0 |
| `equivFF.passo1` | last open tab of step 1 (camera or format), since 0.10.0 |
| `equivFF.installa` | expiry time in milliseconds, about 30 days after "Not now" or after the user cancels the browser's own install dialog. The invitation stays hidden until that time. A value further ahead than 30 days is ignored. The value stays on the device and is not sent to any server. If storage throws, the choice is kept in memory for the rest of that page view only and is not written (0.14.0) |

`site/privacy-cookie.html` (Italian) lists all of these keys since 0.11.0 (it also describes the service worker
cache and the camera catalogue, and its example format is "APS-C 1.5x"). In 0.11.0 the page also rewrites a
stored `equivFF.formato` value `mf48` (a format id that existed only in the first 0.11.0 cut) to `mf49`.

`equivFF.theme` with value `"system"` is removed (the system setting is followed).

A return visit is detected from the presence of any other `equivFF.*` key already listed above. No visit counter is stored.

### Phone kit, since 2.0.0

`localStorage` key `sensorlens.v2` holds one JSON document for the phone interface: chosen camera id, owned and wishlist lens references, optional manual lenses, the last calculation, guide cards already read, an optional EXIF count summary, kits grouped by mount, and the theme (`light` or `dark`, default `light` when the field is absent). The summary rejects file names, paths, GPS, and dates. A backup with any other theme value is rejected. The same document is mirrored in IndexedDB database `sensorlens-v2`, object store `kit`, key `state`. `localStorage` key `sensorlens.v2.extra` holds quiz progress, saved calculations (focal length, aperture, catalogue url, body id), and the last example kit id. It has no names, files, or locations. Nothing in these records is sent to a server. `?mobile=0` keeps the classic page. The phone key is written only after the phone interface has saved a kit. `localStorage` key `sensorlens.v2.bodies` holds the camera ids you own or wish for, and nothing else. It stays on the phone and is included in the backup file when a list is not empty. The 2.3.0 page does not read or write it.

## 4. `sessionStorage`

No occurrence in the code. Empty at runtime.

## 5. Service worker cache (since v9i)

`sw.js` keeps a versioned cache (`sensorlens-v9i-1-*` in v9i, `sensorlens-v9j-5-*` in 0.11.0, `sensorlens-v9m-6-*` in 0.15.0, `sensorlens-v9m-7-*` in 0.16.0, `sensorlens-v9m-8-*` in 0.17.0, `sensorlens-v2-1-*` in 2.0.0, `sensorlens-v2-2-*` in 2.1.0, `sensorlens-v2-3-*` in 2.2.0, `sensorlens-v2-4-*` in 2.3.0, `sensorlens-v2-5-*` in 2.4.0, `sensorlens-v2-6-*` in 2.5.0, `sensorlens-v2-7-*` in 2.6.0, `sensorlens-v2-8-*` in 2.6.1, `sensorlens-v2-9-*` in 2.7.0) of the page, its static files and the last JSON data,
only to open the app offline. Same origin, no identifiers, nothing sent anywhere.

## 6. Third-party resources

Content Security Policy:

```
default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline';
script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'
```

No scripts, fonts, iframes, pixels or images from other domains. Photos (hero, carousel, thumbnails, logos)
are local files or data URIs. Links to RCE Foto, Fujifilm, Wikimedia Commons, `nextcloud.davidcoen.it` and `groups.google.com` are plain `<a href>`: they open only when the user clicks them, and then those sites' policies apply. The Nextcloud link is the click-only share page for the Guida alle Pose PDF. The Google Group link is the click-only page for the Android app test.

## 7. `lenses.json` and `update-status.json`

`fetch("lenses.json", {cache:"no-cache", credentials:"same-origin"})`, same for `update-status.json`.
**Relative** paths, so they work both under `/obiettivi/` on the origin and at the root of the public host.
Same origin, no cookies, data used in memory by the calculator. The only persistent memory is `equivFF.lente`.

## 8. Conclusion

No cookies and no non-technical storage. No consent banner. Information page and footer link: yes.
The install invitation added in 0.14.0 is not a consent banner: it is shown only in browsers that can install the app. "Not now", and cancelling the browser's own install dialog, write the `equivFF.installa` key above.

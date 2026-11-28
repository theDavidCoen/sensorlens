# Lens mounts of the camera catalogue

Used by the lens filter of 0.12.0: once a camera is chosen, the lens list shows only the lenses whose mount
(field `m` of `site/lenses.json`) fits the camera natively, with no adapter. The page embeds the table
`src/v9l/mountdb.json` (`#mountdb`, by camera id); `docs/mounts.json` keeps the evidence for every body.

## Rule

- A body gets a mount only when its product family identifies the system without ambiguity
  (`src/v9l/mounts/mounts_rules.py`). Adapters are never assumed.
- Each system lists the lens mounts that fit natively (for example a Canon EF-S body takes EF and EF-S lenses,
  a Sony E full frame body takes FE and APS-C E lenses, which then use the APS-C crop).
- A body that is not in the table (for example a camera added later by the nightly camera updater) gets no
  filter: the page shows the whole catalogue and says that the mount is not verified.
- Choosing only a sensor format (no camera) never filters.

## Sources

- 286 of 312 bodies: the mount line was found in the official spec page already used for the
  sensor (`src` in `site/fotocamere.json`) and is quoted in `docs/mounts.json` (`evidence: "scheda ufficiale"`,
  field `quote`).
- 26 bodies: the official page did not contain a readable mount line; the mount comes from the
  product line only (`evidence: "linea di prodotto"`), still with the official page in `src`.
- Rebuild: `src/v9l/mounts/mount_evidence.py` (reads the saved spec pages) then `src/v9l/mounts/build_mounts.py`.
  `mount_evidence.py` takes the camera ids and spec page URLs (`src`) from `site/fotocamere.json` (override with
  `SENSORLENS_CAMERAS`), reads the pages saved as `<camera id>.html` or `<camera id>.txt` in
  `SENSORLENS_MOUNT_PAGES` (default `.build/mount-pages/`) and writes `SENSORLENS_MOUNT_HITS` (default
  `.build/mount-hits.json`).

## Systems

| System | Bodies | Native lens mounts |
|---|---|---|
| Canon EF | 16 | Canon EF |
| Canon EF-S | 31 | Canon EF, Canon EF-S |
| Canon EF (EOS 10D, before EF-S) | 1 | Canon EF |
| Canon RF | 19 | Canon RF, Canon RF-S |
| Canon EF-M | 8 | Canon EF-M |
| Fujifilm X | 29 | Fujifilm X |
| Fujifilm G (GFX) | 7 | Fujifilm G (GFX) |
| Nikon F | 44 | Nikon F, Nikon F (DX) |
| Nikon Z | 15 | Nikon Z, Nikon Z (DX) |
| Nikon 1 | 2 | none in the lens catalogue |
| Sony E | 37 | Sony FE, Sony E (APS-C) |
| Sony A | 2 | Sony A, Sony A (APS-C) |
| Micro 4/3 | 49 | Micro 4/3 |
| Quattro Terzi | 2 | Quattro Terzi |
| Leica M | 13 | Leica M |
| L-Mount | 22 | L-Mount, L-Mount (APS-C) |
| Pentax K | 6 | Pentax K, Pentax K (APS-C) |
| Pentax Q | 1 | none in the lens catalogue |
| Hasselblad XCD | 5 | Hasselblad XCD |
| Hasselblad H | 2 | Hasselblad H |
| Sigma SA | 1 | Sigma SA, Sigma SA (APS-C) |

## Brand logos in the quick result (0.17.0)

With no catalogue lens, the row under the quick result is unchanged: it lists every brand in `visCAM` for the sensor format (for APS-C 1.5x: Fujifilm, Sony, Nikon, Pentax).

With a catalogue lens, each logo stays only when that brand has cameras whose system in this table accepts the lens mount (`m`). At runtime the map is built from the copies embedded in the page (`#mountdb` and `#camdb`), not from `src/v9l/mountdb.json` or `site/fotocamere.json` on disk. Brands are the camera field `b`, grouped by system. A brand with a single body on a system where another brand has at least five bodies is left out (Fujifilm S2 Pro on Nikon F, Pixii on Leica M): that body does not make the mount theirs.

On the APS-C 1.5x row the intersection is:

| Lens mount | Logo |
| --- | --- |
| Sony FE, Sony E (APS-C), Sony A, Sony A (APS-C) | Sony |
| Fujifilm X, Fujifilm G (GFX) | Fujifilm |
| Nikon F, Nikon F (DX), Nikon Z, Nikon Z (DX) | Nikon |
| Pentax K, Pentax K (APS-C) | Pentax |

A third-party lens follows the mount, not the name on the lens (a Sigma on Sony FE still shows Sony). Canon, Micro 4/3, L-Mount, Leica M, Hasselblad, Sigma SA, Leica R and Leica S have no brand in that row, so every logo in the row is hidden and the label stays. Leica R and Leica S are not in this table at all. The same rule applies on the other format rows (full frame, Micro 4/3, and so on).

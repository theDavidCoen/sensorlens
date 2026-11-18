# Resolving-power table (SensorLens)

Data and tools behind the "Potere risolvente dell'obiettivo" (lens resolving power) card and its guide.
These tools never change the page and never publish anything.

Table version: **1.0.0**, sources consulted on **13 November 2026**. The published copy is
`site/resolving-power.json`.

Fixed rule: no invented data and no estimates presented as data. Every verdict on the page must cite an
entry of `resolving-power.json` and its source. Without an entry the level is "Dato non disponibile"
(data not available), with an explanation.

## Files

| File | Role |
| --- | --- |
| `build_table.py` | Rebuilds `resolving-power.json` in this directory. Source of truth for lists and statements. Copy the result to `site/`. |
| `logic.py` | Levels: suitable / borderline / not suitable / not in the official list / data not available. |
| `match.py` | Reproducible match against the RCE catalogue, no weak fuzzy matching. |
| `coverage.md` | Coverage report written by `match.py` (64/1823 in this version; generated text in Italian). |
| `check_sources.py` | Weekly source check. Dry run by default. |
| `source-baseline.json` | Hashes of the relevant page content, written by the check (after the first run). |
| `pending-updates.json` | Candidates found by the check, to be reviewed. |
| `guida-potere-risolvente.md` | Guide shown on the site (Italian, product content). |
| `common.py` | Sensor sizes of the engine, pixel pitch, name normalisation. |
| `fixtures/xh2-40mp-list-snippet.html` | Fragment of the X-H2 page for the parser test. |

Generated and ignored by git: `resolving-power.json` (in this directory), `coverage.json`, `uncovered.json`,
`uncovered-snapshot.json`. Tests: `tests/resolving-power/test_potere_risolvente.py`.

## How to run

```bash
cd tools/resolving-power
python3 build_table.py                                   # rebuilds resolving-power.json here
python3 match.py --catalog ../../site/lenses.json        # coverage.json, coverage.md, uncovered.json
python3 check_sources.py --table ../../site/resolving-power.json         # weekly dry run, pending-updates.json
python3 check_sources.py --table ../../site/resolving-power.json --apply-safe   # only certain additions from the official Fujifilm list
python3 ../../tests/resolving-power/test_potere_risolvente.py
```

Python 3 standard library only. `match.py` takes about 0.2 s on the 1823-lens catalogue. `SENSORLENS_CATALOG`
overrides the default catalogue path (`site/lenses.json`).

## Reference catalogue

Version 1.0.0 was matched against a snapshot of `lenses.json` dated 10 November 2026: 1823 lenses.
Coverage and matches refer to **1823**.

## `resolving-power.json` schema

Root fields:

- `version`, `schema_version`, `updated_at`, `consultation_date`
- `catalog_source`: path, date and count of the RCE catalogue used
- `sensor_formats`: sizes in mm, identical to the engine
- `pixel_pitch_formula`: `pitch_um = sqrt((w_mm * h_mm) / MP)`
- `levels`, `mtf_policy`, `dxomark_policy`: documentation of the logic
- `sources[]`: each source has `id`, `title`, `publisher`, `url`, `source_date` (if known), `consulted`, `verified_http`, `excerpt`
- `entries[]`: the entries
- `changelog[]`

Each entry:

```json
{
  "id": "fuji-xf23mmf1.4-r-lm-wr",
  "canonical_name": "FUJINON XF23mmF1.4 R LM WR",
  "aliases": ["Fujifilm XF 23mm f/1.4 R LM WR", "..."],
  "brand": "Fujifilm",
  "mount": "Fujifilm X",
  "claims": [
    {
      "type": "fujifilm_xf_40mp_list",
      "value": "listed",
      "scope": "consigliato per il sensore APS-C da 40,2 MP ...",
      "source_ids": ["fuji-xh2-40mp-list", "fuji-faq-40mp"],
      "consulted": "2026-11-13"
    }
  ],
  "notes": "optional"
}
```

Claim types (`claims[].type` and `value`) in v1.0.0:

| type | value | Meaning |
| --- | --- | --- |
| `fujifilm_xf_40mp_list` | `listed` | In the official XF 40 MP list (X-H2 page, 22 lenses). |
| `fujifilm_xf_40mp_list` | `not_listed` | Not in that list, as a verified fact. It does not mean "not suitable". |
| `manufacturer_design_resolution` | `designed_for_over_100mp` | FUJINON GF line statement, over 100 MP (cap applied: 102 MP). |
| `manufacturer_design_resolution` | `designed_for_over_100mp_individual` | Same class, also quoted on that lens's own page. |
| `manufacturer_design_resolution` | `designed_for_100mp` | Hasselblad XCD statement, 100 million pixels, 44x33 format. |
| `manufacturer_design_resolution` | `resolving_power_for_45_7mp` | Nikon press release on the Z 24-70mm f/2.8 S and the 45.7 MP Z 7. |
| `dxomark_pmix` | P-MPix number | Allowed by the schema; **no entry in v1.0.0**. Requires `tested_body.format_id` and `tested_body.megapixels`. |

## Level logic (`logic.py`)

Function: `evaluate(entry, format_id, megapixels) -> dict` with `level`, `explanation`, `source_ids`, and sensor
data (pixel pitch, indicative diffraction aperture). If the user sets no megapixels the card is not shown on
the page; in that case the function returns `dato_non_disponibile`.

The page label for the `adatto` level becomes **"Consigliato dal produttore"** (recommended by the manufacturer)
in the next version, because every `adatto` verdict in v1.0.0 comes from a manufacturer source.

### adatto (suitable)

Only when a cited source explicitly supports suitability for that class:

- Fujifilm 40 MP list, APS-C format (`apsc-fuji` or `apsc-canon`), 40 to 45 MP (X-H2 / X-T5 class, 40.2 MP).
  Below 40 MP a lens already recommended for 40.2 MP counts as suitable *a fortiori*: a declared reading rule,
  because the most demanding case is already covered. **Above 45 MP on APS-C the verdict is not extended**
  (Fujifilm stated 40.2 MP, not "40 MP and above"). In that case the level is `dato_non_disponibile`, with the
  40 MP list fact still shown.
- GF line, `gfx` format (43.8 x 32.9 mm), up to and including 102 MP.
- Hasselblad XCD with a 100 MP statement, `gfx` format, up to and including 100 MP (not extended to 102).
- NIKKOR Z 24-70mm f/2.8 S (not the II), `ff` format, up to 45.7 MP.
- Future: P-MPix on the test body, same format, MP within 5%, P-MPix / body MP ratio of at least 85%. Threshold
  declared as a reading rule.

### non_in_elenco_ufficiale (not in the official list)

XF lens missing from the official 40 MP list, on APS-C. The page must also show the Fujifilm note: every X-mount
lens can be used on X-H2 and X-T5, and unlisted lenses also benefit from the 40 MP sensor. **It does not mean
"not suitable".**

Example: XF23mmF1.4 R LM WR on APS-C 40.2 MP is `adatto`; the earlier XF23mmF1.4 R, same conditions, is
`non_in_elenco_ufficiale`. The tests pin this.

### al_limite (borderline)

Only a P-MPix reading rule: ratio between 60% and 85% of the test body MP, same format, comparable MP. v1.0.0 has
no P-MPix entries, so this level never occurs on real data.

### non_adatto (not suitable)

Only when a cited source explicitly states that the lens is not suitable, or (future) when a verified P-MPix is
below 60% of the test body MP, as a reading of that test only. **v1.0.0 has no manufacturer "not suitable" entry.**
Fujifilm does not declare unlisted XF lenses unsuitable.

### dato_non_disponibile (data not available)

No source, or the source does not cover the chosen format or MP, or no MP set. Always with an explanation, never
with an estimate.

The P-MPix thresholds (85% / 60%) are motivated by the DxOMark protocol (P-MPix typically lies between 50% and
100% of the test sensor pixels; differences below 1 P-MPix are usually not visible) and are declared as reading
rules, not as DxOMark data.

## Why MTF charts are excluded

Manufacturer MTF charts show contrast at given lp/mm, at one point of the frame, at one aperture. Turning them
into "suitable for N megapixels" is an interpretation (threshold, position, Nyquist frequency), which the fixed
rule forbids. The exclusion is documented; it is not a gap in the research. See also the guide.

## Coverage (v1.0.0, 1823-lens catalogue)

**64/1823** RCE catalogue lenses are covered (3.51%). Zero doubtful matches excluded.

By brand, among those with at least one covered lens:

- Fujifilm: 56 of 65 (21 XF in the 40 MP list, 18 XF not in the list, 17 GF). XC lenses are out, as are two Nisi /
  Risespray items filed under Fujifilm by mistake, correctly not matched.
- Hasselblad: 7 of 22 (only the XCD lenses whose official page explicitly quotes 100 MP). Earlier XCD and HC/HCD
  lenses have no verified numeric statement.
- Nikon: 1 of 194 (only the Z 24-70mm f/2.8 S, not the II).

Three table entries have no counterpart in the catalogue used (they stay for when they appear): XF33mmF1.4 R LM WR,
GF30mmF5.6 T/S, XCD 20-35E.

Coverage is low because the rule is strict. Most of the catalogue (Sigma, Canon, Sony, Tamron, manual lenses, and
so on) has no verified numeric design statement in this version.

Claims in the table (67 entries, some GF lenses have two claims):

- 22 `fujifilm_xf_40mp_list:listed` (exact official list of 13 November 2026)
- 18 `fujifilm_xf_40mp_list:not_listed`
- 18 `designed_for_over_100mp` (GF line), 5 of them also with an individual page
- 8 `designed_for_100mp` (Hasselblad XCD)
- 1 `resolving_power_for_45_7mp` (Nikon)
- 0 P-MPix

## Matching (`match.py`)

Only two strict paths:

1. **Exact**: the RCE name, once normalised (lower case, `f/`, decimal comma, `Fujinon` -> `Fujifilm`,
   `XF23mmF1.4` -> `xf 23mm f/1.4`), equals the canonical name or an explicit alias.
2. **Structural**: same series (XF, GF, XCD, ...), same focal length, same aperture, same set of suffixes (`LM`,
   `WR`, `II`, `APD`, `Macro`, ...), compatible brand from a closed list. No substrings, no Levenshtein distance.

When in doubt, no match: the case goes to `doubtful_excluded`. XF 23mm new/old, 16-55 and 16-55 II, 56mm R / R WR /
R APD, 27mm and 27mm R WR are kept distinct (automated tests).

Documented exception: the official list says `XF80mmF2.8 R LM OIS MACRO` (without WR); the product and the RCE name
include WR. It is the same model, covered by explicit aliases, not by a "tolerant" match.

## Updates over time (`check_sources.py`)

Meant for a Linux server, once a week (`sensorlens-sources.timer`). Standard library only, 30 s timeout, 2 s pause
between requests, honest User-Agent:

```
SensorLens-source-check/1.0 (weekly source monitor for the SensorLens resolving-power table; Python 3 urllib; ...)
```

What it does:

1. Downloads the official X-H2 page, extracts the 40 MP list and compares it with the table. New official names
   (or a lens moving from `not_listed` to the list) become `safe_to_apply` candidates.
2. Downloads the other URLs cited in the table (manufacturers, FAQ, DxO, methodology), hashes the relevant content
   and compares it with the baseline. Changes go to `pending-updates.json`, **never** to the table.
3. Reads `uncovered.json` from `match.py` and, against the snapshot of the previous run, reports **new lenses
   without data**. The first run does not report the whole catalogue: it only initialises the snapshot.
4. Never writes values into `resolving-power.json` without review. Only exception: `--apply-safe`, which applies
   only mechanical, certain additions from the official Fujifilm list (new name, or `not_listed` -> `listed`), with
   source, date and a backup of the previous file. Removals from the list, changes on Hasselblad/Nikon/DxO pages and
   P-MPix values are **not** applied automatically.

Exit codes (on failure the last good table stays valid):

- `0`: sources reachable, structure recognised (candidates, if any, in `pending-updates.json`)
- `2`: a source answers but its page structure changed
- `3`: a source does not answer or returns an HTTP error
- `1`: local error (missing file, and so on)

Schedule: RCE catalogue and photos daily; resolving-power sources weekly. When the daily catalogue has new lenses,
`match.py` produces an updated `uncovered.json` and the weekly check reports them as "without data". The page shows
the date of the last update of each part (catalogue, photos, resolving-power table).

## Limits and gaps

- **DxOMark P-MPix**: an admissible source, but v1.0.0 has no entries. The numeric values could not be verified
  systematically and reproducibly (each lens and body pair needs a fetch and a reading). The methodology is cited.
  `check_sources.py` may report candidate pages; numbers must be verified before entering the table.
- **Sony, Sigma, Canon, Panasonic, OM System, Nikon beyond the 24-70 S**: searched for official *numeric* design
  resolution statements. Generic marketing ("high resolution", "ultra-high-megapixel", "designed for
  high-resolution sensors") was excluded. A Sony engineer interview reported by third parties ("all FE lenses are
  designed for at least 40 MP") was not applied to the whole FE catalogue: date, scope and venue do not amount to a
  current line statement on a product page.
- **X-T5**: the official X-T5 page, consulted on 13 November 2026, **does not contain** the 40 MP list. The
  canonical list is on the [X-H2 page](https://www.fujifilm-x.com/global/products/cameras/x-h2/); the FAQ links it
  to the X-T5 too. No updated list was found on X-T50 or X-E5.
- **XF lenses released after the last visible update of the list** (XF16-55mmF2.8 R LM WR II, XF23mmF2.8 R WR,
  XF400mmF4.5, XF16-50mmF2.8-4.8 and others) are **not** in the list as of 13 November 2026. A successor does not
  inherit its predecessor's listing. `check_sources.py` will report a future addition.
- **"40 MP and above", "60 MP and above"**: wording of the original request, not of Fujifilm's text. The list refers
  to the 40.2 MP of X-H2 / X-T5. The logic does not extend "suitable" beyond 45 MP on APS-C.
- **GF55, GF80, GF500, GF45-100 and other GF lenses without an individual quote** on their product page: covered by
  the *line* statement (Photokina 2016, GFX Technologies #3, GFX 100 page, Masters of Lenses, and the sentence "Like
  all other GF lenses... over 100MP" on the [GF35-70](https://www.fujifilm-x.com/global/products/lenses/gf35-70mmf45-56-wr/)).
  A documented scope choice, not a per-lens measurement.
- **Earlier XCD and H lenses (HC/HCD)**: official pages consulted, no explicit 100 MP sentence. No entry.

## Verified URLs and URLs that could not be verified

Verified with HTTP 200 on 13 November 2026 (non-exhaustive, only sources that entered the table):
[X-H2](https://www.fujifilm-x.com/global/products/cameras/x-h2/) page,
[FAQ 000008292](https://digitalcamera-support-en.fujifilm.com/digitalcameraengpcdetail?aid=000008292&p=a065i00000975qpAAA&wd=),
[GFX 100](https://www.fujifilm-x.com/en-us/special/gfx100/),
[GFX Technologies #3](https://www.fujifilm-x.com/global/stories/gfx-technologies-3/),
[Photokina 2016](https://www.fujifilm-x.com/global/stories/changing-the-game-at-photokina-2016/),
[Masters of Lenses](https://www.fujifilm-x.com/en-gb/special/masters_of_microsite/masters_of_lenses.php),
GF 35-70, 32-64, 20-35, 110 T/S, 30 T/S pages, Hasselblad XCD 55V, 38V, 90V, 28P, 35-100E, 20-35E, 25V, 75P pages,
[Nikon press release of 14 February 2019](https://www.nikon.com/company/news/2019/0214_lens_01/),
[DxOMark protocol](https://www.dxomark.com/dxomark-lens-camera-sensor-testing-protocol/),
[Cambridge in Colour on diffraction](https://www.cambridgeincolour.com/tutorials/diffraction-photography.htm).

Failed or excluded after fetching:

- Some Hasselblad URLs with guessed slugs (`/xcd-2-5-55v/`, `/xcd-2-8-4-35-100e/`, `/x-system/cameras/x2d-100c/`):
  HTTP 404; the correct slugs (`/xcd-55v/`, `/xcd-35-100e/`, and so on) were then verified.
- GF55, GF80, GF500, GF45-100, GF50, GF63, GF23 product pages: HTTP 200, but no numeric 100 MP sentence in the body
  (navigation only). Not used as individual sources.
- Earlier XCD pages (21 mm, 30 mm, 45 mm, 65 mm, 80 mm, 90 mm f/3.2, 135 mm, 35-75, 45P): HTTP 200, no explicit
  100 MP quote.
- Individual DxOMark pages with a P-MPix: not collected systematically in this pass.
- 40 MP list on the X-T5 page: the page answers 200 but the list is not there.

## Page integration

1. If the user sets no MP, the site stays as it is and the card is not shown.
2. With MP set and a lens chosen, the entry is looked up with `match.py` (or the same logic run offline: the entry
   id can be precomputed in the catalogue).
3. `logic.evaluate(entry, format_id, mp)` is called and the page shows level, explanation and sources (title,
   publisher, URL, date). `card_copy_it()` in `logic.py` returns an Italian title.
4. The equivalence engine (focal length and aperture) is not touched. The parity test (23 mm f/1.8 on APS-C 1.5x =
   35 mm f/2.8) stays independent.

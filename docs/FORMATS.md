# Sensor formats: sources (0.11.0)

Formats added or renamed in 0.11.0 (internal name v9j.4; first cut v9j.3). Sizes come from the manufacturer's official spec
sheets or manuals, checked on 18/11/2026; the quoted line is reproduced verbatim. The crop factor is derived from
the diagonal, as for every other format: `crop = diagonal(36 x 24) / diagonal(W x H)` = 43.27 mm / diagonal.
The calculation engine (`src/v9e/script_v8.js`) is unchanged: only the format data table `F` and the search
aliases in the inlined engine copy change.

Format labels are neutral (no brand names). Internal ids stay the same for compatibility
(`apsc-canon`, `apsc-fuji`, `gfx`, `h6d`).

| Format (id) | Size (mm) | Diagonal (mm) | Crop | Cameras | Official source and quoted line |
| --- | --- | --- | --- | --- | --- |
| Super 35 1.46x (`s35`) | 26.2 x 13.8 | 29.61 | 1.46 | Canon EOS C70 | https://www.canon-europe.com/video-cameras/eos-c70/specifications/ "26.2 x 13.8 mm (29.6 mm on the diagonal): When 4096 x 2160 or 2048 x 1080 is selected" |
| APS-H 1.29x (`apsh-129`) | 27.9 x 18.6 | 33.53 | 1.29 | Canon EOS-1D Mark IV | https://global.canon/en/c-museum/product/dslr803.html "APS-H size (27.9 x 18.6 mm) CMOS sensor" |
| APS-H 1.26x (`apsh-126`) | 28.7 x 19.1 | 34.47 | 1.26 | Canon EOS-1D Mark II, Mark II N | https://global.canon/en/c-museum/product/dslr785.html and https://global.canon/en/c-museum/product/dslr790.html "APS-H-size (28.7 x 19.1 mm) CMOS sensor" |
| Medio formato 49×37 (`mf49`) | 49.1 x 36.7 | 61.30 | 0.71 | Hasselblad H4D-50; Hasselblad H3DII-39 (36.8 x 49.1 mm, grouped) | https://cdn.hasselblad.com/archive/2014/11/uk_us_h4d_range_user-manual_v16.pdf "Sensor dimensions 36.7 x 49.1 mm"; H3DII-39: https://web.archive.org/web/20090824022524/http://www.hasselblad.com/media/1342803/uk_h3dii39_datasheet_v4.pdf "Sensor dimensions 33.1x44.2 mm 36.8x49.1 mm 36.8x49.1 mm" (columns H3DII-31, H3DII-39, H3DII-50) |
| Medio formato 53×40 (`h6d`, existing, renamed) | 53.4 x 40.0 | 66.72 | 0.65 | Hasselblad H6D-100c (entry added to `camera-specs.json`; not in the RCE catalogue on 18/11/2026) | https://cdn.hasselblad.com/manuals/h6d/current/H6D_USER-GUIDE_EN.pdf "Sensor Dimensions 53.4 × 40.0mm" |

Renamed labels (sizes unchanged):

| id | Before | 0.11.0 |
| --- | --- | --- |
| `apsc-canon` | APS-C Canon | APS-C 1.6x |
| `gfx` | Medio formato 44×33 (short label "Fuji GFX") | Medio formato 44×33 (Fujifilm GFX, Hasselblad X1D, X2D, 907X) |
| `h6d` | Hasselblad 53×40 | Medio formato 53×40 |

Short labels (field `s` of the format table, used in the summary strip, chips and diagrams) for the medium
formats: "MF 44×33", "MF 49×37", "MF 53×40". The long name `n` ("Medio formato ...") is used everywhere else
(camera card, format table, guide). The short labels fit the summary strip at 1280 and 390 px also with
DejaVu Sans.

## No 48 x 36 format (H3DII-39)

The first 0.11.0 cut (v9j.3, deployed for a few hours) had a "Medio formato 48×36" format (`mf48`) for the
Hasselblad H3DII-39, based on a marketing line of the archived product page ("Kodak's 39 Mpixel sensor, measuring
36×48mm"). The official H3DII datasheet (versions 2 and 4, archived from hasselblad.com, checked on 18/11/2026)
gives "Sensor dimensions 36.8x49.1 mm" for the H3DII-39, 39 Mpixels (5412x7212 pixels), 6.8 µm pixels
(7212 x 6.8 µm = 49.04 mm). The first-generation H3D datasheet gives 36.7 x 49.0 mm. Both are within 0.1 mm of
49.1 x 36.7, so the H3DII-39 is in `mf49` and `mf48` was removed. The page migrates a stored format id `mf48`
(local storage or an old camera catalogue) to `mf49`.

## Grouping rule

A sensor is assigned to an existing format when both sides are within 0.5 mm ("a few tenths"); otherwise it gets
its own format or stays unmapped. When two formats are within the tolerance, the closest one (sum of the
differences of both sides) wins; at equal distance, the first one in the updater's `FORMATS` order. Example of grouping: Fujifilm S2 Pro, 23.0 x 15.5 mm
(https://www.fujifilm.co.jp/news_r/nrj911b.html "23.0×15.5mm") -> APS-C 1.5x (23.5 x 15.6), with a note on the
camera card.

## Still unmapped

Pentax Q7. Ricoh gives only the sensor type, "Size: 1/1.7-inch"
(https://www.ricoh-imaging.co.jp/english/products/q7/spec/), with no size in millimetres. Non-official sources
disagree (DPReview 7.44 x 5.58 mm; Imaging Resource, 1.90 µm pixel pitch on 4000 px, about 7.6 mm wide;
What Digital Camera 43.3 mm², about 7.6 x 5.7 mm). With fewer than two agreeing sources the page shows
"Misure del sensore: dato non disponibile" and does not estimate.

# Credits: photos of the depth-of-field sections

These photos are served by the site from `site/hero/` (no hotlinking). Each licence was checked on Wikimedia Commons
with the `imageinfo` / `extmetadata` API; the API answers and the wikitext are kept in
[`docs/credits/commons/`](docs/credits/commons/). The page shows the same attribution under each photo.
Other images of the site (hero carousel) are listed in `site/hero/credits.json`.

## "Apertura equivalente": series "Mitakon Zhong Yi 50mm" (same scene, 50 mm on full frame, f/0.95 to f/16)

- Author: [waiam cia](https://www.flickr.com/people/102221463@N02)
- Licence: [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)
- Source: Flickr, licence confirmed by the Commons FlickreviewR bot (status "passed")
- Changes: resized to 768 x 512 px and converted to WebP; content not retouched

| f-number | File | Commons page |
|---|---|---|
| f/0.95 | `site/hero/dof-m-f0-95.webp` | [Depth of field - Mitakon Zhong Yi 50mm @0.95 (24814728575).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@0.95_(24814728575).jpg) |
| f/1.4 | `site/hero/dof-m-f1-4.webp` | [Depth of field - Mitakon Zhong Yi 50mm @1.4 (24447070339).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@1.4_(24447070339).jpg) |
| f/2.0 | `site/hero/dof-m-f2-0.webp` | [Depth of field - Mitakon Zhong Yi 50mm @2.0 (24519184650).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@2.0_(24519184650).jpg) |
| f/2.8 | `site/hero/dof-m-f2-8.webp` | [Depth of field - Mitakon Zhong Yi 50mm @2.8 (24696841782).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@2.8_(24696841782).jpg) |
| f/4.0 | `site/hero/dof-m-f4-0.webp` | [Depth of field - Mitakon Zhong Yi 50mm @4.0 (24788420546).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@4.0_(24788420546).jpg) |
| f/5.6 | `site/hero/dof-m-f5-6.webp` | [Depth of field - Mitakon Zhong Yi 50mm @5.6 (24814675335).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@5.6_(24814675335).jpg) |
| f/8.0 | `site/hero/dof-m-f8-0.webp` | [Depth of field - Mitakon Zhong Yi 50mm @8.0 (24814918445).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@8.0_(24814918445).jpg) |
| f/16 | `site/hero/dof-m-f16.webp` | [Depth of field - Mitakon Zhong Yi 50mm @16 (24447003579).jpg](https://commons.wikimedia.org/wiki/File:Depth_of_field_-_Mitakon_Zhong_Yi_50mm_@16_(24447003579).jpg) |

## "Apertura equivalente": series "Dof blocks" (wooden blocks, f/1.4, f/4, f/22)

- Author: [Alex1ruff](https://commons.wikimedia.org/wiki/User:Alex1ruff)
- Licence: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (own work of the author)
- Changes: resized to 768 x 512 px and converted to WebP; the resized files are shared under the same licence, CC BY-SA 4.0

| f-number | File | Commons page |
|---|---|---|
| f/1.4 | `site/hero/dof-b-f1-4.webp` | [Dof blocks f1 4.jpg](https://commons.wikimedia.org/wiki/File:Dof_blocks_f1_4.jpg) |
| f/4.0 | `site/hero/dof-b-f4-0.webp` | [Dof blocks f4 0.jpg](https://commons.wikimedia.org/wiki/File:Dof_blocks_f4_0.jpg) |
| f/22 | `site/hero/dof-b-f22.webp` | [Dof blocks f22.jpg](https://commons.wikimedia.org/wiki/File:Dof_blocks_f22.jpg) |

## "Zona nitida (profondità di campo) a parità di inquadratura": depth-of-field scene

| Use | File | Commons page | Author | Licence |
|---|---|---|---|---|
| background (tree-lined avenue, sharp) | `site/hero/dof-scene-bg.webp` (960 x 640) | [Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01.jpg](https://commons.wikimedia.org/wiki/File:Promenade_des_Premiers_Ministres,_Tree-lined_promenade,_Quebec_City_01.jpg) | [Wilfredor](https://commons.wikimedia.org/wiki/User:Wilfredor), own work | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| subject (person seen from behind, face not visible) | `site/hero/dof-scene-person.webp` (560 x 605, with alpha) | [Blond woman from behind.png](https://commons.wikimedia.org/wiki/File:Blond_woman_from_behind.png) | [Alex Neman](https://commons.wikimedia.org/wiki/User:Alex_Neman), own work | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

Changes: background resized. Subject: the PNG on Commons is already cut out by its author (alpha channel); it was
cropped from the head to mid back, resized, its edge cleaned (colours of semi-transparent pixels taken from nearby
solid pixels, alpha feathered by 0.6 px) and its light matched to the overcast avenue (lower saturation and
exposure, slightly cooler tone). This modified version is shared under the same licence, CC BY-SA 4.0.
Scripts: `src/v9l/photos/`. The background blur is applied by the browser (CSS) and follows the slider: the page
declares it as an illustrative simulation. CC0 needs no attribution; the page and this file give it anyway.

The subject is a person seen from behind, with no face or other identifying feature visible, chosen to keep
personality-rights risk low (no model release is available for it). The Commons page carries no personality-rights template and is
not in any "review needed" category (`docs/credits/commons/scene.json`, fields `personality_template`,
`categories`, `identifiable`). It replaced, in v9l.1, the recognisable portrait used by the first 0.12.0 cut.

## Large versions for the zoom dialog (0.13.0)

The zoom dialog loads larger versions of the same photos, only when it opens. They come from the same Commons files,
by the same authors and under the same licences as the small versions above (licences checked again with the
`imageinfo` / `extmetadata` API; answers, thumbnail URLs and download checksums in
[`docs/credits/commons-large/large.json`](docs/credits/commons-large/large.json)). Scripts: `src/v9l2/photos/`.
The files have new names because files in `hero/` are served as immutable.

| Files | Source | Licence | Changes |
|---|---|---|---|
| `site/hero/dof-m-f0-95-1920.webp` ... `site/hero/dof-m-f16-1920.webp` (1920 x 1280) | series "Mitakon Zhong Yi 50mm", waiam cia (table above) | CC BY 2.0 | resized, WebP |
| `site/hero/dof-b-f1-4-1920.webp`, `dof-b-f4-0-1920.webp`, `dof-b-f22-1920.webp` (1920 x 1280) | "Dof blocks", Alex1ruff (table above) | CC BY-SA 4.0 | resized, WebP; shared under the same licence |
| `site/hero/dof-scene-bg-1920.webp` (1920 x 1280) | "Promenade des Premiers Ministres...", Wilfredor | CC0 | resized |
| `site/hero/dof-scene-person-1120.webp` (1120 x 1209, with alpha) | "Blond woman from behind", Alex Neman | CC BY-SA 4.0 | the same cut-out and light changes as the 560 px subject, at twice the size; shared under the same licence |

Example photos of "Quanto campo vedi" (the carousel; the page embeds 900 x 562 versions), large versions 2400 x 1500,
full width with a centred 16:10 crop, as the embedded ones:

| File | Commons page | Author | Licence |
|---|---|---|---|
| `site/hero/hf-street-2400.webp` | [2023 Amsterdam poto - Woman are walking the pedestrian crossing ... CCO.jpg](https://commons.wikimedia.org/wiki/File:2023_Amsterdam_poto_-_Woman_are_walking_the_pedestrian_crossing_over_the_city_road_Stadhouderskade_in_early_Spring_sunlight;_free_download_photo_in_high_resolutions_by_Fons_Heijnbroek_,_street_photography_in_The_Netherlands,_CCO.jpg) | Fons Heijnsbroek | CC0 |
| `site/hero/hf-ritratto-2400.webp` | [Woman in a headwrap in Quebec City.jpg](https://commons.wikimedia.org/wiki/File:Woman_in_a_headwrap_in_Quebec_City.jpg) | Wilfredor | CC0 |
| `site/hero/hf-paesaggio-2400.webp` | [Marmolada, Italy.jpg](https://commons.wikimedia.org/wiki/File:Marmolada,_Italy.jpg) | Marco Bonomo | CC0 |
| `site/hero/hf-animali-2400.webp` | [Ol Kinyei Lion.jpg](https://commons.wikimedia.org/wiki/File:Ol_Kinyei_Lion.jpg) | Stuart Price | CC0 |
| `site/hero/hf-architettura-2400.webp` | [Price Building illuminated at night in Quebec City.jpg](https://commons.wikimedia.org/wiki/File:Price_Building_illuminated_at_night_in_Quebec_City.jpg) | Wilfredor | CC0 |

Personality rights: `hf-ritratto-2400.webp` (and the smaller embedded version of the same photo) shows an
identifiable person. Its Commons page carries the {{Personality rights}} and {{Consent|full}} templates: the person
consented to being photographed and to the publication of the photo. The CC0 dedication covers the author's
copyright only, not the personality rights of the person shown, so the photo is used only as an example of the
portrait genre, with no endorsement or commercial message attached to it. Recorded in `large.json` as
`"personality_template": true, "consent": "full"`.

## OpticalLimits verdicts and logo

The judgements on the lens card come from OpticalLimits (Klaus Schroiff, [opticallimits.com](https://opticallimits.com/)).

On 2026-11-18 Klaus Schroiff gave David Coen permission, by email, to show Verdict ratings, a short quoted conclusion, and a direct link to the review in SensorLens.

That permission does not allow copying numbers (lp/mm, LW/PH and similar), test data, or charts.

For each matched lens, SensorLens shows the overall score and its label, the Optical, Build and Price/Performance ratings, one quoted sentence, and a link to the review.

The mark next to the title is the official OpticalLimits header logo
([source](https://opticallimits.com/wp-content/uploads/2024/06/logo_sx.png)). It is used for attribution only. Its use is pending confirmation from Klaus Schroiff.

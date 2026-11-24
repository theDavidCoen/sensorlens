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
| subject (portrait) | `site/hero/dof-scene-subject.webp` (640 x 424, with alpha) | [Man in denim jacket posing (Unsplash).jpg](https://commons.wikimedia.org/wiki/File:Man_in_denim_jacket_posing_(Unsplash).jpg) | [Brooke Cagle](https://unsplash.com/@brookecagle) (from [Unsplash](https://unsplash.com/photos/7iTE5rhI6lc), released as CC0 on Commons) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

Changes: background resized; portrait resized, cropped to a half bust and cut out (rembg 2.0.87, model
birefnet-portrait; edge decontaminated, eroded by 1 px and feathered by 0.5 px; the cap mesh where the sky showed
through made transparent; slightly deeper blacks and a slightly cooler tone to match the light of the avenue).
Scripts: `src/v9l/photos/`. The background blur is applied by the browser (CSS) and follows the slider: the page
declares it as an illustrative simulation. CC0 needs no attribution; the page and this file give it anyway. The
portrait shows a recognisable person: it is used only as a photographic example, not tied to any product or opinion.

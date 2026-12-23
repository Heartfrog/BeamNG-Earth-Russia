# Welcome banner

The launcher combines `welcome.dat` and `bneWelcome.lua` into `mods/bne_region_welcome.zip`. It records the ZIP hash for Restore. The BeamNG.Earth player API supplies coordinates on the client. No position is sent to a geocoder. Two consecutive samples about 0.65 seconds apart must agree. A country change wins over a simultaneous regional change. A missing location keeps the previous state.

Boundaries are simplified [Natural Earth 1:10m first-level divisions](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/) (public domain). Administrative levels and disputed borders follow the source data with code adjustments in the packer. They may differ from road signs, map checkpoints and current boundaries. Names use the English field when present and country names from pycountry. The five-degree grid loads local polygons only.

Flag thumbnails are rasterized from [AJ McKenna's iso3166-flags](https://github.com/amckenna41/iso3166-flags) ([MIT notice](flags-license.txt)). Regional artwork is incomplete. Missing regional icons use the country flag.

## Rebuild the offline data

Only maintainers need this step. Use Python 3.12 with pyshp, shapely, resvg-py and pycountry. Save [the divisions ZIP](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces.zip) as `.runtime/regions.zip` and the [flag archive](https://codeload.github.com/amckenna41/iso3166-flags/zip/refs/heads/main) as `.runtime/flags.zip`. Run `python pack_welcome.py`. Review changes to country and region codes before publishing a newer dataset.

Run `python check_welcome.py` with Lupa and Node.js installed to replay sample coordinates and check banner timing. The test uses a simulated game API and DOM.

# Regional scenery handoff

Start with [the player guide](README.md), then check `git status --short` and `git log -5 --oneline`. Keep updates in this repository. The long-term goal is worldwide coverage, with shared generators and country-specific language, designs and placement.

## Road research for every country

Include a road surface and marking review in each future country foundation. Follow [the eight-country study and its checklist](docs/road-study.md), add local and corridor locations to [the survey tool](docs/study_roads.py), and compare results with [the first sample](docs/road-samples.csv). Check national line patterns, regional exceptions, explicit unmarked roads, crosswalks, pavement quality and shoulders. Preserve local evidence and treat missing data as unknown.

### v62 experimental settings

After preparation, import `experimental` and `srvrestart` from the verified 1.11.5 runtime. Read the settings once per child launch. Use a fresh copy of the parent environment on every restart so an option can be turned off again. Keep the launcher’s install and restore operations outside the restart loop. Only the base server’s explicit restart exit code can request a new child, subject to its restart budget.

Run `check_launcher.py` for settings, restart handling and road overlap checks. Run `check_scope.py` for an offline server boot and disposable material restoration. The server log and the player's settings belong outside the repository.

### v61 road continuity

Run `continuitypatch.patch` after the road detail hooks for 1.11.5. The second UV channel measures distance from each junction cut. Keep the first UV channel in whole-way metres to preserve the alignment of road relief. Use the source way ID when available to keep split features consistent. Standard asphalt keeps its detail sites without an extra surface layer. Skip synthetic seams at feature joins.

Run `check_roadcontinuity.py` after editing pavement, markings or generated textures. The test covers a four-lane split, local marking rules, junction fades and power-of-two imports. Keep the road detail atlas at 2048 square and the six affected wear textures at 1024 by 4096. The generators scale at export so site and wheel positions keep their original dimensions.

### v60 road contact

Use `roaddetail.sites` for both visible details and physical locations. The terrain path rebuilds those sites from complete ground ways with padded cell reads. The renderer’s native random cover spots are replaced by deterministic sites. Keep the two paths aligned when changing the selection rules. The base calming and rail switches suppress duplicate add-on relief. The terrain and skin caches use the v60 key. Hump physics uses mapped nodes in all supported countries. Only the verified paint profiles draw markings.

Run `check_roadcontact.py` and `check_roadrelief.py` under both `BNGE_GROUND_SQUARE=1` and `BNGE_GROUND_SQUARE=2`. The checks read actual .ter samples and compare them to the draped mesh. A live drive remains useful for suspension feel and streaming performance.

### v59 regional road details

Run `make_roaddetail.py` to rebuild the atlas, material entries and local condition summaries from the [OSM survey](docs/road-study.md). Rebuild the sample image with `preview_roaddetail.py`. Keep the atlas indices in sync with `server/roaddetail.py`. The checked `detailpatch.py` hook follows the v58 ground patch. `check_roaddetail.py` covers placement and the real tile renderer. Run the existing paint, pavement and physics checks after changes.

The exposure weights in `regionalpavement.py` are artistic estimates for missing conditions on local roads. Survey adjustments fall off within each original observation window. Corridors and samples with fewer than 20 smoothness tags are excluded. The terrain and road cache keys both change with this version.

The first paint profiles use Russia’s [GOST R 52289, sections 6.2.33 and 1.24.2 material](https://meganorm.ru/mega_doc/dop_norm_update_01012026/0/sp_37_13330_2012_svod_pravil_promyshlennyy_transport/0/gost_r_52289-2019_natsionalnyy_standart_rossiyskoy.html), [Kazakhstan ST RK 1412, sections 6.2.27 and 6.2.29](https://vostoktranssignal.kz/upload/%D0%A1%D0%A2%20%D0%A0%D0%9A%201412-2017.pdf) and [Ukrainian marking 1.22](https://green-way.com.ua/uk/dovidniki/pdr-single/rozdil-42/punkt-22). These are visual approximations. No traffic rule is inferred from a generated decal. Hump nodes come from the base driving-feature data where available. The regional reader can request the same nodes without changing the global calming physics switch.

### v58 physical road damage

`reliefpatch.py` hooks the isolated runtime after the paint and pavement patches. The pre-cut ground sampler serves both exported terrain and draped road skins. Keep bridge and tunnel constraints downstream. The terrain and scenery cache keys include `BNE_ROAD_RELIEF` (normal, mild or off). Restart between settings. Full visual wear is the reference for physical selection because changing a rendering preference does not rebuild the terrain.

`server/roadrelief.py` samples 256 m patches using whole-feature stations, with a margin for neighbouring roads and seam continuity. Recheck the chip positions in `PITS` when changing artwork. The 1 m lattice approximates sub-metre damage with broader depressions and the height quantum can round small changes away.

Run `check_roadrelief.py` with the default ground grid and again with `BNGE_GROUND_SQUARE=2`. This checks exported terrain bytes, ground heights, rendered mesh samples, block overlap, exclusions, texture anchors and cache keys. Compare mild and normal with the same vehicle in-game before tuning amplitudes.

### v57 road surfaces

Use `server/regionalpavement.py` for selection and the existing country check in `regionalpaint.region`. `pavementpatch.py` runs after the existing paint hooks on fresh and previously prepared runtimes. Change the stamp with a migration when updating those hooks. Both tile paths have a v57 cache key, including roads-only runs. Keep the per-way condition decision stable across tile cuts. Do not infer slab construction from asphalt. Ordinary smoothness is a hint about visual condition and does not establish the date of resurfacing.

The packed textures are generated by `make_pavement.py` with stable seeds. Its materials use the native wear-variation draw order, a shared second-UV opacity mask and the existing launcher material backup. `preview_pavement.py` creates the texture sheet and `check_pavement.py` exercises real mesh geometry, grade following, country scope, road detail settings, intersection cuts and the UV seam. The data does not establish exact crack positions or real-world damage. Check in-game lighting, mip levels, close-up paint layering and dense-city frame times separately.

### v56 country marking audit

Read [the eight-country audit](docs/road-audit.md) before adding a profile. This supersedes the v55 city probability rules. Bicycle lanes, parallel spaces and two-colour crossings require map evidence. The private runtime patch remains compatible with v55. The block worker cache key is v56. It invokes `server/stoppaint.py` before painting curb spots and after stock terminal markings. Only supported urban bus stops qualify. Taxi and tram layouts need independent treatment. Keep unmapped colours and obscure arrow combinations off. Check the eight profiles with `check_roadpaint.py`. The preview is `preview_roadpaint.py`.

### v55 ground road markings

The study records the v54 baseline. The project now applies paint through `paintpatch.py` in the isolated runtime only. It hooks the ground tile, the stock arrow selector and curb parking generation. The block worker adds surviving bay markings after driveway and petrol station filtering. Use the same v55 cache key across the standard and geographic road tile paths. Bridges, tunnels, special motorway surfaces and the pavement wear settings retain their existing handling.

For every future country, review the local markings before enabling an ISO entry in `server/regionalpaint.py`. Review the crossing colours, stencil atlas, left/right convention, spacing, mapped negative tags and inference rates. Do not enable Japan by simply adding its code. It needs a left-hand layout, local symbols and lettering, and local data checks. The current hook leaves left-hand traffic alone. Extend `pack_roadpaint.py` for new city areas and regenerate its ODbL data. Unknown or merged source IDs can reduce coverage. The original city estimates were retired in v56.

Run `check_roadpaint.py` after changing the renderer and `preview_roadpaint.py` to regenerate the overhead sample. Test fixtures use real OSM IDs and crossing records on controlled geometry. The launcher applies each stamped runtime edit once. If changing an existing hook, provide an upgrade path for already patched private runtimes. Keep stock server files out of the repository. The next surface work can build on the existing wear tiers and mapped pavement types.

## Kyrgyzstan • Issyk-Kul and the eastern mountains

Road cache v54. server/issyk.py selects lodging, tests the lake outline and plans freestanding scenery. server/issykart.py draws hotels, guest houses, village details, felt yurts and beach furniture. server/kyrgyzstan.py retains the residential eligibility rules. Issyk-Kul and Naryn get more timber and veranda variants. Preserve the KG footprint guard, the terrain and road clearance checks, and the distinction between yurt sites and generic campsites.

Regenerate the atlas with make_issyk.py after make_kg_homes.py. Run check_kyrgyzstan.py to prepare the runtime, save the four Overpass exports listed in pack_issyk.py and run that packer. The offline index includes the outer shoreline of relation 1082659, 85 resort polygons, 940 lodging and yurt candidates, 64 camp locations, 29 individual yurts and 426 candidate shade placements across 69 beaches. Some categories overlap. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. No new web requests are made in the game.

Run check_issyk.py, check_kyrgyzstan.py, check_bishkek.py, check_osh.py and check_scope.py. The five footprint fixtures and the camp tests use synthetic terrain. Test Karven beach, Tamga, the Aurora site and the mountain valleys on the live terrain. docs/issyk.png is an offline model sheet.

## Kyrgyzstan • Osh and southern Kyrgyzstan

Road cache v53. server/osh.py covers the South and Batken catchments inside KG. server/oshart.py builds modular shopfronts, covered aisles, produce stands, pergolas, brick trim and mapped landmarks. Use make_osh.py after make_bishkek.py to regenerate the atlas. Rebuild server/data/kg_south.bin with pack_osh.py after saving the two Overpass exports described there and preparing the runtime with check_kyrgyzstan.py. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. No additional in-game API calls are needed for this index.

The extract contains 40 market boundaries, 69 market candidates, 385 Muslim worship sites, 38 tea houses, 29 produce outlets and four landmark footprints. Areas and sites overlap. Exclude former market way 303976423. Preserve the small-footprint exception for Babur’s prayer house only. Mosque placement requires matching use or a mapped site. The near and distant meshes share the same selector and the religious silhouettes have dedicated collision. Keep the shared residential rates unchanged. Yard depth and parcel clearance control grape trellises. Crop rows have no collision. Irrigation channels are visual features.

Run check_osh.py, check_kyrgyzstan.py, check_bishkek.py, check_scope.py and check_almaty.py. The Osh checks use four mapped outlines on synthetic flat terrain. Inspect hill slopes, the western market, gate openings and roadside fields in BeamNG.drive when testing the live map. docs/osh.png is an offline preview of the generated meshes.

## Kyrgyzstan • Bishkek and the Chüy Valley

Road cache v52. Run pack_bishkek.py with the two Overpass exports described in its docstring. The bundled kg_bishkek.bin contains 4 square polygons, 47 civic outlines, 66 market areas, 118 candidate pedestrian entrances and 199 kiosk nodes. Keep OSM credit with the data. Rebuild the city atlas with make_bishkek.py after make_kg_homes.py. No extra map requests run in game.

server/bishkek.py routes mapped sites, checks openings and places street and court modules. server/kgcityart.py renders public buildings, container frontages and street meshes. server/almaty.py shares the avenue sampler. KG supplies its own doors, gates and underpass sites. Keep the KZ orchard and entrance data in the Kazakhstan wrapper. Mapped floor counts and heights take precedence. Avoid changing the shared residential rates when adjusting district colours.

Run check_bishkek.py, check_kyrgyzstan.py, check_almaty.py and check_scope.py. Test gates, square surface seams, tree loads and the bazaar aisles in game. The offline preview is rendered from sample meshes. Entry covers do not excavate the terrain.

## Kyrgyzstan • residential foundation

Road cache v51. The KG profile in server/kyrgyzstan.py uses eight approximate style areas within the bundled country boundary. Tile selection uses footprint coordinates, tests all vertices and checks yard runs separately. Keep housing eligibility in armenia.family for parity with Kazakhstan. Dedicated Kyrgyz road and street profiles are future work.

Rebuild textures with make_kg_homes.py after make_kz_homes.py. Only unlettered cells are shared. The optional finish tuple in azerbaijan.courtyard selects Kyrgyz walls, gate patterns and metals. Gate offsets live in yards.place so solids and both visual detail levels use the same hinges. Sparse compounds use the shared terrain samples and annex meshes. Check with check_kyrgyzstan.py, check_scope.py, check_kazakhstan.py and check_azerbaijan.py. README renders use synthetic footprints. Verify street density, slopes and gates in game.

## Kazakhstan • border crossings

Road cache v50. server/data/kz_crossings.json holds 58 Kazakhstan-side anchors, one per selected road facility, with source node IDs from [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Each row holds latitude, longitude, neighbour code, local label and node ID. The [Kazakhstan State Revenue Committee update](https://www.gov.kz/org/kgd/press/news/details/1336627?lang=en) informed the choice to retain Жібек жолы despite a closure note in the map snapshot. Нұр Жолы uses the western registration point where opposing approaches are within the paired-road search radius.

Keep KZ (Russian host) separate from KZ-RU (Kazakhstan host) in server/ruborder.py. Russia's existing approach sites retain their atlas. Run `python make_kz_border.py` on Windows with Segoe UI Bold and Microsoft YaHei Bold to regenerate the baked textures. Maintain BOARDS in KZ_ROWS order. Run check_kzborder.py and check_azborder.py for anchors, languages, near and distant meshes, split roads, tile ownership, collision and mixed-host regression checks.

## Kazakhstan • vegetation and landscapes

server/kzland.py samples the base climate grid and WorldCover. blockworker.paint runs the ground treatment before natural overrides, fields, lots and roads. The border check uses the bundled country index with a padded sample grid for dense local batches and per-point classification on mixed patches. Vegetation cache identity includes kzland=1. prepare.py patches both older prepared runtimes and the base 1.11.5 vegetation module. Test with check_kzland.py, check_azland.py and check_amland.py.

The measured canopy pass precedes orchard removal and distant clumping. Keep natural leaf codes and the water mask aligned with the original tops. Packed tile headers must retain the birch, pine and fir group IDs even when optional natural features are off. Windbreaks require farmland polygons and road context. Sparse seasonal bale groups use continuous mapped crops when the land-use layer has no farmland polygons. Missing inputs suppress extra planting. Visual examples in the README come from offline raster tests with simplified road masks and no DEM.

## Kazakhstan • street life and transit

Road cache v49. Run the Overpass query in pack_kz_street.py, then run `python pack_kz_street.py result.json` for the offline ODbL site index. Run `python make_kz_street.py` with Pillow, NumPy and Segoe UI Bold to regenerate the 32-cell atlas. The material registration lives in server/ps_assets/materials.json.

server/kzstreet.py handles native replacements, POIs and seeded apartment grounds. The tile worker runs it after kzhighways so it can avoid existing service sites. Retain native props until mesh attachment succeeds. server/kzstreetart.py uses the shared kzhighart exporter and opaque painted reflections for glass. Gate art and gas arches use the shared courtyard hinges in azerbaijan.py. poleprofiles.py resolves each concrete pole by country, then runetwork and gestreet connect spans and add lower wires. Test with check_kzstreet.py, check_kzhighways.py, check_kazakhstan.py, check_network.py and check_azstreet.py.

## Kazakhstan • open highways and rural roads

Road cache v48. pack_kz_highways.py lists the four Overpass queries. It reads the settlement index from pack_kz_guides.py and uses Shapely to sample farmyard boundaries. The compressed site index contains candidate samples, including multiple points per farm and fence. Do not treat the row count as a spawn count. The Bozaygyr screen placement uses the KAZ02 warning corridor recorded in the guide packer.

server/kzhighways.py dresses the stock edge runs, adds draped farm approaches and parking before the road mesh, then checks roadside objects against roads, buildings, traffic furniture, native fuel sites, transmission towers and access lanes. Keep the native rail crossing props and kzindustry.bundle. server/kzhighart.py provides near, distant and collision meshes. make_kz_highways.py rebuilds the material and atlas. Test with check_kzhighways.py, check_highways.py, check_kzroads.py and check_kzindustry.py.

## Kazakhstan • road signs and highways

Road cache v47. pack_kz_guides.py documents the three Overpass queries used for .runtime/kztowns.json, kzways.json and kzhaz.json. Run with a prepared server. kzrefs.py normalizes mixed Cyrillic and Latin road references. Preserve leading zeros in E routes. The path sampler follows one-way edges in reverse from mapped settlement approaches. Distances are approximate and missing paths stay blank. Marker values come from mapped milestones.

server/kzguides.py gates the guide, warning and plaque systems to interior Kazakhstan tiles. signstream.py and ruguides.py handle dynamic faces. buildings.py handles traffic meshes and street plaques. prepare.py requests Kazakh and Russian road aliases in fresh Overture cells. make_kz_signs.py creates the two atlases and material entries. Run check_kzroads.py --preview for the contact sheet and check_azroads.py, check_gesigns.py and check_highways.py after shared changes.

## Kazakhstan • industry, agriculture and transmission

Road cache v46. Run pack_kz_industry.py after preparing the runtime and fetching the four Overpass extracts named in QUERIES. The packer uses Shapely and the runtime country mask. server/data/kz_industry.bin stores sorted candidate rows and equipment footprint matches. Do not ship the raw extracts. Keep the OSM attribution with the index.

server/kzindustry.py extends the shared azoilart kit. Building replacements use the same shape for near, distant and collision meshes. The standalone pass uses azoil.prepare after native props, with the Kazakhstan profile, then filters substations and wind cabinets before attaching. Keep pumpjacks in the existing oil_wells channel when animation is enabled. Twin conductors share both endpoints and culling metadata with their parent wire. Preserve wire vertex limits. Run check_kzindustry.py and check_azoil.py when changing either profile.

## Kazakhstan • cultural sites

Road cache v45. server/kzculture.py uses the country mask, matched sites and eligible building classes. The four LANDMARKS share the early parent-footprint pass with Astana. Keep the forecourt open in the Grand Mosque model. The mosque and tomb modules reuse the lathe, dome and hall geometry from azculture.py with their own atlas. Church models require Orthodox evidence. Preserve non-Orthodox buildings and generic housing.

pack_kz_culture.py reads four offline Overpass extracts to generate server/data/kz_culture.bin. The site index holds 1,641 candidate records. Geographic cells contain monument positions and procedural cemetery candidates. The latter use a four-metre inward buffer, ground sampling and local clearance checks. make_kz_culture.py builds the texture atlas. Run check_kzculture.py, check_azculture.py and check_astana.py after edits.

## Kazakhstan • Almaty and the south

Road cache v44. server/almaty.py handles the South and Almaty profiles. Walk geometry is sampled beyond the pavement, with explicit cuts for gates, inferred doors, ramps and drives. Use the rendered road terrain for tree bases and grades. Mature trees use the native deciduous group. The geroadart path exports visual channels and covers. Retaining walls reuse the existing solid mesh. Mountain-facing balconies use the south-facing edge of eligible foothill apartments. Preserve the base residential selection rates.

pack_almaty.py consumes two Overpass JSON extracts and writes server/data/kz_south.bin with 176 market outlines, 387 pedestrian tunnel endpoints and 67 orchard polygons. Entries and planting still require local clearance. make_almaty.py generates the Kazakh atlas. Use check_almaty.py for both building and roadside checks.

## Kazakhstan • Astana

Road cache v43. The tile_buildings parent match runs before building parts. It checks the centre and area, then lets the owning tile emit one model per site. Keep the full parent for Nur Alem (OSM way 454857501), whose sphere is mapped as a part. server/astana.py supplies near, distant and collision shapes, plus civic and retail façades. make_astana.py builds the low-roughness glass atlas. Use check_astana.py to verify matching, neighbouring tiles, distant meshes and road clearances.

The median planner uses azinfra.medians with wide=True only within the Astana profile. Pass native rail rows through euguardrails._rail_segments. The geroadart path supplies near and simplified meshes. Keep lamps and planting off the carriageways.

## Kazakhstan • residential foundation

Road cache v42. server/kazakhstan.py defines eight approximate regions behind the KZ country mask. The buildings.py integration checks the footprint, routes both mesh detail levels, and preserves the default roof and collision for holed apartment blocks. Reuse armenia.family for the same residential rates as Armenia and Azerbaijan. The separate street kit remains disabled in KZ.

make_kz_homes.py builds the atlas with Kazakh shop lettering, ram horns, timber and damaged plaster. The gate builder in azerbaijan.py accepts a separate material and palette. yards.py tries extra rear clearance for sparse Kazakh plots. gardens.py samples terrain before attaching sheds or yurts. Keep seed-based placement, yard checks and open-gate collision aligned. Use check_kazakhstan.py and check_scope.py after changes.

## Azerbaijan • border stations

Road cache v41. server/data/az_crossings.json holds 13 approach anchors checked against [OpenStreetMap](https://www.openstreetmap.org/copyright) road geometry. The station planner in server/ruborder.py samples the Azerbaijani country mask even on mixed tiles. Keep bare AZ (Russian host) distinct from AZ-RU (Azerbaijani host). The southern latitude guard includes Astara. AZ-AM mirrors AM-AZ with closed signals and an unobstructed road.

Regenerate the atlas with make_az_border.py on Windows. It shares the Persian renderer and atlas layout with make_am_border.py. Keep BOARDS in AZ_ROWS order. Run check_azborder.py and check_amborder.py to verify signs, clearances and mixed tiles.

## Azerbaijan • vegetation and landscape

Road cache v40. prepare.py patches both fresh and previously prepared vegetation modules and updates the vegetation cache identity. server/azland.py handles the country mask, ground materials before mapped overlays, scatter, canopy mix and field planting. Keep plant rows out of the road, paved, water and building masks. server/azflora.py adds the close models through the existing road atlas and level-of-detail exporter. The terrain uses native ground layers, so aerial imagery can affect the result. Roadside details run with detailed buildings.

pack_az_crops.py contains the Overpass query used for server/data/az_crops.json. The extract has 28 tea polygons and 10 apple or mixed apple-and-pear polygons. There were no explicit citrus plots in this extract. Use check_azland.py to exercise real mapped fields, the native vegetation builder, field holes, roads, country boundaries and mesh export. The preview is an offline model sheet.

## Azerbaijan • street furniture and trade

Road cache v39. make_az_street.py calls the shared atlas builder for 12 ads, four mosaic designs and 16 local labels. The resulting bne_az_street material is appended to the building palette. server/azstreet.py uses the common roadside placement and shelter replacement passes. The AZ profile selects one of three fuel fascia colours per station ID. Keep the existing pumps and triggers.

The road tile worker selects the Azerbaijan-only branch using azguides.interior. Pole pairs reuse runetwork.repair and gestreet.cables with a terrain clearance check. Short spans can receive four extra wires, longer spans two. Pipes use the residential road width and sidewalk setback. Yard pipes follow the front wall, with the gate hinge and collision geometry unchanged. Household fittings are near-detail meshes on suitable flat roofs. Run check_azstreet.py and check_azerbaijan.py after changing the kit. The preview is an offline mesh sheet.

## Azerbaijan • streets and mountain infrastructure

Road cache v38. server/azinfra.py places the city kit on generated sidewalks, fixed deck ribbons and opposing one-way pairs. server/azroadart.py shares the bne_ge_roads atlas and geroads geometry exporter. Native bridge geometry and physical kerbs stay in place. Added flyover trim, lanterns, footbridges, underpass mouths and landscaping are visual. Barriers, retaining walls and lookout platforms use simplified collision. The AZ terrain branch disables Georgian cultural extras. Highway posts avoid the new obstacles.

pack_az_infra.py contains the Overpass queries for server/data/az_infra.bin. The offline index has 429 straight bridge spans, 293 tunnel endpoints and 2,500 possible track ends before runtime filters. These are map candidates, not spawn counts. Where a separate track already exists, clearance checks can suppress the gravel approach. Run check_azinfra.py for country scope, divided roads, driveway gaps, slopes, decks, crossings, collision and access strips. The preview shows meshes offline, without native roads or ambient lighting.

## Azerbaijan • road signs and highway details

Road cache v37. The AZ profile uses a nine-point country check independent of the Russia scenery switch. Keep the existing launcher mode. The shared sign stream, gantries and roundabout renderer call server/azguides.py. It uses blue M1–M8 and R1–R66 shields and green E60, E99, E119 and E002 shields. The 16 traffic rules use shared silhouettes with a separate AZ atlas. Plaques use the Azerbaijani street field when available, with matching OSM address points for numbers.

Run check_azroads.py --preview with the prepared environment to regenerate docs/azerbaijan-signs.png. make_az_signs.py rebuilds the two texture atlases and material entries. pack_az_guides.py documents the Overpass inputs and rebuilds server/data/az_guides.json, az_paths.bin and az_km.bin. The bundled extract has 2,666 localities, 185 route and town combinations, 15 candidate distance boards, one tagged milestone and 67 derived markers. Negative marker IDs mean approximate chainage. The 15 supplemental boards follow continuous M-road geometry. Junction distances use reverse shortest paths on mapped numbered ways and omit disconnected matches. The offline tests use synthetic roads and real map samples. Check in-game rendering after release.

## Azerbaijan • oil fields, industry and ports

Road cache v36 includes BNE_AZ_PUMP_ANIMATION. server/azoil.py plans static hardware and extra native well rows before driveway draping. blockworker attaches meshes and well rows after guardrail and rail checks. server/azoilart.py builds visual, simplified and collision geometry. Eligible mapped industrial buildings use the workshop and tank renderer. No stock client assets are bundled. The environment switch changes the extra field pumps only.

pack_az_industry.py uses Shapely offline. It records source IDs for site-derived candidates, mapped pipeline spans, substations, tank centres and perimeter runs. make_az_industry.py builds one material atlas. check_azoil.py covers both pump modes, obstacles, water, country scope, collision and serialized meshes. A separate offline sample of roads and building ways around Bibi-Heybat on flat ground yielded 15 pumps, two derricks, four racks and six gravel approaches across 16 tiles. Live terrain, data and tile alignment can change coverage. No live game capture was used.

## Azerbaijan • religious architecture and caravanserais

Road cache v35. server/azculture.py checks mapped points inside the ring or way and relation bounds centres, then checks building use, geometry and terrain. The category overrides Baku streets and residential replacement. Generic religious tags alone are insufficient. A point is a placement hint, not a guaranteed building. Include server/data/az_culture.json in releases. Coordinates, type and source ID are from the Overpass exports listed in pack_az_culture.py. The atlas generator is make_az_culture.py.

check_azculture.py verifies the style pools, special sites, near and skyline meshes, country exclusions and gate clearance. Offline OpenStreetMap tests matched both Şəki relations (3724124 and 4819263), Təzəpir, Şah Abbas, the two Heydar footprints, the Şamaxı hall and separate minarets, and Möminə Xatun. The narrow irregular Multani footprint (299450010) intentionally retains the standard model. Inspect near streets in game after restarting. Terrain and local map revisions can differ.

## Azerbaijan • Baku and İçərişəhər

Road cache v34. server/baku.py matches six sites using the actual footprint bounds centre and area. The tile centre is only a coarse filter. The surrounding podium stays separate. Keep named landmarks out of random pools and preserve their rings through _sky_simplify. The special skyline renderer draws the silhouettes in _sky_mesh as well as build. The Crescent Hotel uses a continuous arch for near, far and collision geometry.

The approximate Old City polygon selects shutters, gallery and shopping façades. The central district adds mansions, projecting bays and arcades. Known post-1940 buildings skip the historic styles. Other eligible high-rises use ribbon, crown and setback variants. Existing Azerbaijani homes remain the fallback. Rebuild with make_baku.py and test with check_baku.py.

Verified the actual [OpenStreetMap](https://www.openstreetmap.org/copyright) ways 253081850, 253082095, 253081914, 299418016, 901738189 and 1067699501 through tile_buildings with flat test terrain. Podium 687226634 did not match. No downloaded geometry is bundled. The automated fixtures use synthetic polygons. docs/baku.png is an offline mesh preview, not a game capture.

## Azerbaijan • residential foundation

Road cache v33. server/azerbaijan.py uses the existing AZ country mask and eight approximate regional style pools. Buildings and yard corners are checked against country data. The default launcher mode stays russia. No separate Azerbaijani road or sign pack yet. Rebuild the texture with make_az_homes.py. The gallery in docs/azerbaijan-homes.png shows offline mesh previews.

Armenia and Azerbaijan share armenia.family. Generic eligible footprints use 85% for one storey, 93% for small two-storey homes, 76% for larger two-storey blocks and 94% for three or more storeys. Compatible tagged homes bypass the random cutoff. check_azerbaijan.py compares each seed bucket against Armenia, checks all 16 designs at both detail levels and exercises gate collision. Reuse yards.place, elevations and solids without other countries’ garden props.

In a small offline OpenStreetMap sample of 276 closed building ways, 131 were selected including 22 of 23 apartment ways, all three detached homes and 106 of 195 generic ways. Flat terrain, building class, available heights, levels and roof shapes only. This includes nonresidential and ineligible shapes and does not measure nationwide coverage.

## Armenia • replacement coverage

Road cache v32. server/armenia.py expands the fallback for generic footprints. The seed is stable. Explicit residential and mixed-use subtypes take priority, and compatible central buildings use amheritage first. check_amdensity.py exercises the six profiles and guards against inappropriate building uses and foreign placements.

An offline comparison used closed OSM building ways of at least 4 m² in six areas (Yerevan twice, Gyumri, the Ararat Valley, Vanadzor and Goris). Input attributes were building class, numeric height and levels, and roof shape when present. Local ENU rings, no neighbouring walls and flat terrain. Selected 741 then 1,222 of 1,564. Verified the 481 additions using near, distant and collision mesh serialization. See docs/armenia-coverage.png for the Gyumri sample (310 m around 40.787, 43.840). This test does not predict a nationwide percentage.

## Armenia • border crossings

Road cache v31. server/ruborder.py uses AM_START after the Georgian sites, checks each footprint and selects separate textures when two hosts share one tile. The regional latitude prefilter includes Agarak. Keep AM_ROWS in the order of make_am_border.BOARDS. Rebuild bne_am_border with make_am_border.py. Persian captions are pre-shaped for the basic Pillow layout engine. Red signals and closed panels for AM-TR and AM-AZ are visual, with lane clearance retained.

OSM placement sources in file order are nodes 5004660622, 1174190635, 1184479555, 13674759667, 3450729709, way 1222067276 and node 1883179531. check_amborder.py checks both sign faces, terrain, collision, the real border mask, mixed host materials and exclusions. Separately tested seven OSM road layouts with nominal widths and level ground. Check live terrain, actual widths and existing terminals in BeamNG.

## Armenia • landscapes

Road cache v30, vegetation identity amland 1. prepare.py patches only the isolated 1.11.5 vegetation runtime. server/amland.py applies point-level country checks to canopy, shrub, rock and orchard changes. Preserve the native masks, provenance and mapped vines. Additional native deciduous trees simulate orchard crops, with poplars at some field edges. Generic farmland needs a road nearby, clear pixels, an eligible region and a deterministic parcel selection. The road-tile hook in rutransit and amstreet adds non-colliding grass after drawn ground resolves. Region thresholds are separate from the building profile to avoid changing residential models.

check_amland.py covers a synthetic native vegetation build, missing neighbour fallback, country and terrain bands, field holes, road and building exclusions, repeatability and street meshes. docs/armenia-landscape.png plots the test coordinates. Check long-distance blending and seasonal appearance in BeamNG.

## Armenia • street furniture and roadside trade

Cache v29. server/blockworker.py passes am_roads into rutransit.apply after mountain geometry. Require amguides.interior and keep the generic estate and courtyard passes off for Armenia. server/amstreet.py uses ENU for clearance and tile-local positions for mesh generation. ruhomes.station_mesh decorates three existing canopy types. Do not mutate fuel props or remove shelter rows before successful mesh attachment.

make_am_street.py regenerates bne_am_street and registers the material. Tiles 0–11 are ads, 12–15 mosaics and 16–31 lettering. The kit adds 16 to artwork indices. check_amstreet.py exercises near and far geometry, collision, parked vehicles, access roads, slopes, country gating, both fuel colours and canopy types. Check real placements in game after restarting the launcher.

## Armenia • roads and guides

Cache v28. Keep Armenia independent of the broad Russian street furniture switch. server/amguides.py checks nine tile locations, normalizes references and generates heritage and summit boards. pack_am_guides.py builds the offline index from four Overpass exports, including the two faith and monastery exports documented in pack_am_culture.py. The current bundle contains 947 town spellings, 73 monastery sites and 11 passes. prepare.py prefers Armenian locality names in new queries.

signstream routes eligible tiles through ruguides and dirsigns. uajunction uses the same bilingual renderer. buildings and rusigns share the 16 compatible traffic symbols. blockworker requests the Armenian mode of geroads, which excludes Georgian stalls and crosses and selects Armenian tunnel panels and reflector posts. check_amroads.py covers the prepared runtime, generated DDS files, synthetic roads near Tatev and Selim, negative controls, terrain and collision meshes. Preview boards are illustrative. Verify actual road coverage and sightlines in game.

## Armenia • churches and memorials

Cache v27. server/amculture.py handles building classification, faith exclusions, geometry and the shared carving palette. server/ammonuments.py places individual mapped stones after terrain and parking resolve. Keep the AM footprint and denomination checks when extending. make_am_culture.py rebuilds the atlas from bne_am_homes. pack_am_culture.py takes the three Overpass exports in its docstring in order as .runtime/amstones.json, amfaith.json and amvank.json. check_amculture.py exercises all six forms, gate clearance, near and far meshes, collision, non-target faith and country exclusions and monument spacing. OSM smoke checks covered Etchmiadzin and Hovhannavank outlines plus two monument points with flat ground. Check live terrain and placement in BeamNG.

## Armenia • historic centers

Cache v26. server/amheritage.py selects eight district styles before the regular Armenian housing pass. Keep am_zone as the footprint boundary gate. The dates and radii in CENTRES are scenery heuristics. Commercial subtypes outside the historic districts fall back to stock. Run make_am_heritage.py to rebuild the extra signs, doors, medallions and glazing. check_amheritage.py covers both cities, year and slope exclusions, frontage, signage, LOD, collision and mode. Verify real-world density, façade setbacks and performance in game.

## Armenia • residential foundation

Cache v25. server/armenia.py checks AM in the existing ru_lookup.bin and uses six approximate style regions. buildings.plan sets am_zone independently of ru_site. The tile planner validates all footprint vertices. Keep streetkit and other language-specific systems off in Armenia until localized. make_am_homes.py rebuilds bne_am_homes and its material. check_armenia.py exercises 14 families and 14 primary colors. check_scope.py checks housing independently of street coverage. Test live density, road setbacks and performance in Yerevan before adding city detail.

## Current scope

* Russia, Belarus, Ukraine and Georgia have scenery profiles. Armenia currently has residential coverage. The welcome banner has wider coverage. Country boundaries gate additions. Keep the normal BeamNG.Earth fallback for other countries and for unsuitable footprints.
* The shared library covers older panel blocks, modern towers, historic centres, shops, schools, houses, fenced gardens, garages, churches, industry and border stations. Preserve variation, low polygon counts, simplified collision and drivable gate openings.
* Streets include grass verges, paths, trees, shelters, courtyards, utility lines, advertising and regional details for villages, industrial districts and highways. Prefer stable seeds and mapped features. Avoid placing clutter on fast roads.
* The original repository name, launcher name and mode value `russia` are retained for compatibility. All seven countries use the same launcher.

## Where to edit

| Area | Source |
| --- | --- |
| Runtime overlay | `prepare.py` builds from BeamNG.Earth 1.11.5 beta and the tracked files in `server/`. Edit the tracked files. Generated `.runtime/` content gets replaced. |
| Country and buildings | `server/russian.py` for scope and regional kits, `belarus.py` and `ukraine.py` for profiles, `buildings.py` for selection and materials, `yards.py` for fencing |
| Roadside meshes | `streetkit.py`, `rutransit.py`, `rudetail.py`, `runetwork.py` and `estate.py` |
| Signs | `ruguides.PROFILES` for localization, `uajunction.py` for shared diagrams, `roundaboutnames.py` for destination matching, `rusigns.py` for regulatory signs |
| Assets | `textures/` and `server/ps_assets/materials.json` ship together. Run `make_ua_folk.py` to regenerate the Ukrainian rural atlas. |
| Cache | Review the affected keys in `server/blockworker.py` when changing generated geometry or signs. |

## Verification and upgrades

Use Python 3.12 from the prepared environment at the repository root. Run `check_guides.py` and `check_ukraine.py` first. Run the remaining `check_*.py` scripts sequentially as several rebuild the same runtime. Check the country boundary, neighboring profiles, near and distant meshes, collision and material paths. Keep personal paths, the source archive, generated runtime and restore state out of commits.

Close BeamNG.drive and stop the server with Ctrl+C. Wait for restoration before replacing or deleting an installation. If interrupted, use Restore.cmd from the same folder. Preserve trial-state until recovery completes. Start Russia.cmd prepares the next session.

## Latest changes and open checks

Georgia crossings bumped the tile cache to v24. server/ruborder.py appends ten GE anchors after UA. Keep GE_ROWS in sync with make_ge_border.py. The separate bne_ge_border texture uses the existing 2-column UV layout and green arrow cell 26. The Russian-side Verkhny Lars checkpoint keeps the original bilingual atlas. Run check_geborder.py for paired signage, country bounds and collision. OSM footprint smoke test used approximate widths and flat ground. Live terrain and client appearance still need in-game testing.

Georgia street scenery was added in cache v23. See server/gestreet.py for meshes, parking selection, pergola clearance, wire spans and residential drainage. streetkit places kiosks and posters. rutransit reserves ordinary parking only after the mesh fits and applies ruhomes canopy trim. Keep the GE atlas mapping and the stock fuel props. make_ge_textures.py calls make_ge_ads.decorate for the existing Georgian street atlas. Cells 112–127 are reserved for dedicated artwork. Run check_gestreet.py with the prepared environment. In-game checks still needed for van orientation, parked traffic, road drainage seams, wire clearance and fuel interaction.

Georgia road scenery is attached after transit in `server/blockworker.py` with building cache v21. `server/geroads.py` uses near_roads, generated tunnel ribbons, terrain and road_flags from the already loaded road cells. `server/geroadart.py` supplies LOD and simplified collision. Run `make_ge_roads.py` after rebuilding the Georgian heritage atlas and run `check_geroads.py`. Scene coverage depends on map flags, eligible widths and existing obstacles. The preview is a set of synthetic fixtures. Check density, sharp turns, portal fit, steep grades and actual is_covered availability on the Gudauri approach in game.

Georgian signs use `server/georgia.py` for routes and DDS lettering, `server/gesigns.py` for elevation and brown attraction boards, and `server/rusigns.py` for the 16 GE traffic roles. Rebuild that atlas separately with `make_ge_signs.py`. The signs are rendered through two streams. Direction boards use regional-guides revision 5 and building meshes including traffic signs and address plaques use cache v20. Run `check_gesigns.py`, `check_guides.py` and `check_georgia.py`. The README preview uses offline fixtures. Check actual mountain road alignment and Overture attraction coverage in game. Jvari uses Georgia Travel's published 2,379 m road elevation.

The Georgian coast uses `server/gecoast.py` and `make_ge_coast.py` for six building forms, the glass and hospitality atlas and low-poly palms. Cache version 19. Batumi tower eligibility begins at 14 floors. Small coastal catchments are approximate. `ruverge.boulevard` reserves existing tree props and `rutransit.apply` removes those props only when the palm mesh fits. Keep both passes on the same walk and prop objects. Run `check_gecoast.py` for footprint choices, collision, LOD, country checks and palm rows. Test in game near 41.636, 41.612 for skyline density and 41.841, 41.777 for coastal hotels. Preview images are offline renders of generated meshes.

Georgian cultural additions use `server/geculture.py` through `geheritage.py`, sharing the existing atlas and mesh export. Cache v22. Prefer explicit class and name because the standard Overture building columns do not include religion or denomination. Only use those fields if present. Adjara is an approximate style area. `geroads.py` samples uphill terrain for rare crosses and `geroadart.py` renders them. Run `check_geculture.py`, `check_geheritage.py` and `check_geroads.py`. Verify actual coverage and appearance in game, especially complex footprints and gate access.

Georgian heritage uses `server/geheritage.py` for nine procedural forms, the OLD and SVAN neighbourhood circles and low-detail collision shells. `server/buildings.py` selects ge_form once for both levels of detail. Mapped tower heights include the cap. Keep the laundry exclusion in `gelaundry.py`. Rebuild the atlas with `make_ge_heritage.py` and check with `check_geheritage.py` and `check_georgia.py`. Cache version 18. The README preview uses synthetic map fixtures. Check gallery clearances in Sololaki and tower density in Mestia and Ushguli in game. Church matching depends on available tags and names.

Georgian apartment details use `server/geurban.py` for modern façades, exposed frames, rooftop objects, climbing vines and stepped hillside shells. `server/gelaundry.py` handles same-tile clotheslines. `yards.py` and `gardens.py` reserve and furnish enclosed plots. Run `check_geurban.py` for material export, hillside dimensions, rooftop placement and line clearance. Check the appearance of retaining walls on sloping streets and the density of laundry in game. The first release's residential preview is an earlier sample.

Georgia uses `server/georgia.py` for bilingual signs, route parsing, street names, regional zones and assets. `server/gehomes.py` provides four low-rise styles and modular apartment extensions. `make_ge_textures.py` rebuilds eight materials on Windows with Segoe UI Bold. The launcher overlays Georgian name selection and town entry rendering on the supported base version in `prepare.py`. Check both upgrades and fresh builds when changing those patches. Run `check_georgia.py`, `check_guides.py`, `check_scope.py` and the remaining scripts. In game, check gallery clearance on tight streets and paired names on the E60. Later work includes checkpoints. Moldova is on hold.

`server/derelict.py` selects rare single-storey rural houses by tile density, hub distance, footprint and seed. `server/ruverge.py` assigns grass slots 0, 1, 2, 5 and 6. Slots 3 and 4 are pavement. Regenerate the three new materials with `make_decay.py`. Run `check_decay.py`, `check_districts.py` and `check_verges.py` after changes. Check visibility and material blending from road level in game.

Roundabouts accept names alone or alongside route shields. Use posted OSM exits first, then nearby mapped facilities, then aligned Overture towns. Bearings cannot verify a full route. Future profiles need localized landmark labels and a country-specific sign test. Ukrainian regional scenery adds painted house trim, Podillia stonework, mosaic shelters and tree mixes. Regional zones are approximate.

Offline fixtures cover the sign layouts and rural meshes. For a driving check, enable direction signs and detailed scenery, inspect a three-arm junction from several approaches, and compare rural stops in western Ukraine with those in Belarus. Capture coordinates and approach direction for misplaced labels.

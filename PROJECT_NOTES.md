# Regional scenery handoff

Start with [the player guide](README.md), then check `git status --short` and `git log -5 --oneline`. Keep updates in this repository. The long-term goal is worldwide coverage, with shared generators and country-specific language, designs and placement.

## Road research for every country

Include a road surface and marking review in each future country foundation. Follow [the eight-country study and its checklist](docs/road-study.md), add local and corridor locations to [the survey tool](docs/study_roads.py), and compare results with [the first sample](docs/road-samples.csv). Check national line patterns, regional exceptions, explicit unmarked roads, crosswalks, pavement quality and shoulders. Preserve local evidence and treat missing data as unknown.

### v120 Chișinău historic center

The Centru band in server/chisinau.py uses the footprint coordinates. It adds historic options to ordinary 1–5 floor outlines up to 5,500 m², including irregular blocks and flat courtyard buildings. Dated postwar buildings, dedicated uses and mapped industrial sites retain their previous paths. Eligible unclassified medium blocks close to the boulevard can also receive shops. server/mdcityart.py uses the Moldovan atlas for seven deterministic bay layouts. The existing roof, inner courtyard wall and collision paths follow the original outline.

Run check_md_oldtown.py and check_chisinau.py for model and landmark checks. preview_md_oldtown.py builds the illustration from the actual meshes. The street composition is illustrative.

Offline comparison of v119 and v120 using a local Moldova extract © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. A sample of 1,557 valid closed ways of at least 70 m² within 38 m of selected downtown street centerlines returned 1,281 and 1,472 custom model selections respectively. The 77 nearest to Ștefan cel Mare in that sample went from 48 to 73. This compares the planner with building class, levels, height and roof shape where available, with flat terrain and no inferred neighbors. Live tile data, building parts, terrain and landmarks can change the result. The test extract is excluded from the release.

### v119 Moldovan highway shields

The Moldovan branch in georgia.board uses mdguides.route_column for roadside and overhead signs. The roundabout generator calls the same plate renderer. Use SHIELD_REV to refresh both sets of DDS keys after artwork changes. The route parser and guide data are unchanged. The example M14 shield tests artwork only. The current mapped corridor uses M5.

Run check_md_signs.py for sign geometry, legibility and localization, preview_md_signs.py for the exported texture sheet, and replay_mdsigns.py with the existing .runtime/mdrawways.json for the optional road replay.

### v118 Moldovan border crossings

- server/data/md_crossings.json records latitude, longitude, neighbor, local label, OSM ID, anchor type and opposite town for Romanian sites. A way is represented by the mean of the mapped outline. Three road nodes approximate the approaches at Larga, Grimăncăuți and Tudora. Keep internal Dniester checks separate from international stations.
- Regenerate textures and the material entry with make_md_border.py after changing the Romanian site list. The order controls the paired canopy and secondary panel tiles. The Ukrainian pair shares a bilingual panel set. The booth accent uses slot 18 and the Romanian and Ukrainian customs panel uses 19. Existing Ukraine-side stations retain their own material. On split Moldovan approaches the planner checks both roof outlines for clearance.
- Run check_mdborder.py and preview_mdborder.py. Optional validate_mdborder.py uses pyosmium and .runtime/md106.osm.pbf. Use --reuse for the subsequent local geometry replay. The simulation uses representative widths, mapped buildings and bridge lines, and level terrain.

### v117 Moldovan vegetation and landscapes

- Rebuild server/data/md_land.bin from the Moldova PBF at .runtime/md106.osm.pbf with extract_md_land.py (pyosmium) then pack_md_land.py. The second step also reads the v111 Gagauzia boundary from south_estates. Include attribution to OpenStreetMap contributors under ODbL. The compact index has land-cover bits at about 12 m resolution and 26,228 single-ring vineyard and orchard outlines. Larger plots and holes remain available to the native placement system.
- prepare.py upgrades existing and fresh vegetation.py files. The mdland=1 cache revision covers forest composition, orchard and vine placement, river buffers and avenue rows. The mdnorth and mdsouth helpers retain legacy defaults for other callers. Terrain painting and color adjustment run in both server paths. The original elevation grid, bridges and road geometry remain unchanged.
- mdsun uses the existing road-adjacent field planner and the neutral material tile from Sughd. Only unclassified fields or sunflower-compatible crops qualify. At most 32 strips per tile, 26,112 vertices nearby and 1,536 farther away. No solid mesh. Keep the northern depot model when the industrial fallback only indicates a generic warehouse.
- Run prepare.py then check_mdland.py and preview_mdland.py. The optional validate_mdland.py uses the field export and the road samples from validate_mdindustry.py. The replay uses level ground, OSM parcels and representative road widths. Live Overture coverage can differ.

### v116 Moldovan industrial and agricultural sites

Rebuild using `extract_md_industry.py` then `pack_md_industry.py` with pyosmium 4, Shapely 2 and the same `.runtime/md106.osm.pbf` as the v114 guide data. Both scripts are build-only. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). The compressed map index includes 6,661 areas, 9,089 facility and footprint records and 6,542 equipment candidates. These are overlapping inputs. A candidate still has to pass live placement checks.

`mdindustry` combines map-based assignments on compatible footprints with equipment on industrial and farm plots. Direct site types and smaller plots take precedence. Keep the separate southern farm and winery models. The port and hydroelectric stations use multipolygons, including internal exclusions. The native powerline layer supplies the pole locations, height and wire endpoints. The existing Turkmen equipment placement function accepts a country profile and retains its original default. `make_md_industry.py` repacks neutral industrial finishes with regional masonry and product symbols. Other countries retain the original shared material.

Use `check_mdindustry.py` for export, collision, fallback, country and clearance tests, and `preview_mdindustry.py` to render the models. The optional `validate_mdindustry.py` replay samples mapped footprint, track, road and power geometry at 57 locations. Run it without arguments for a fresh extract or with `--reuse` for a cached sample. The replay uses flat terrain and estimated widths. Some samples overlap.

### v115 Moldovan street furniture

Run `pack_md_street.py` with pyosmium and the same `.runtime/md106.osm.pbf` extract as v114. The prebuilt street index includes 17,894 observations including 98 explicitly unsheltered stops. Source data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). No extract is needed for normal play.

`make_md_street.py` builds the padded billboard, mosaic, shop and fuel atlas using existing neutral surface tiles. `mdstreetart` provides near, distant and collision meshes, with alternate Russian labels selected by the Dniester profile. The glass is tinted artwork. Tricolor decorations are omitted in the Dniester profile. Wash, winery and building supply tenants are sign-only. The additional gas runs are decorative and stay off the road. Flowers and trim have no new collision.

`mdroads` passes earlier highway placements to `mdstreet` so it can skip occupied stops and businesses. The shared street planner checks props, parking, walks, obstacle geometry, building limits and foreign tiles. Active station areas and fuel triggers stay intact. Earlier yard wells reserve space near mapped wells. Concrete distribution spans use `runetwork` and `gestreet.cables`, with endpoint and terrain checks.

Run `check_mdstreet.py` for collision, export, placement, language and utility fixtures. `preview_mdstreet.py` renders the model sheet. The optional `validate_mdstreet.py` replays 187 sample areas with OSM roads, paths and buildings, estimated widths and flat elevations. Samples overlap and do not represent a count of unique in-game props.

### v114 Moldovan road signs

Use the [national road list](https://midr.gov.md/files/shares/Lista_drumurilor_publice_na__ionale_din_Republica_Moldova.pdf#page=2) and [sign catalogue, 5.71](https://scoala-auto.md/storage/documents/pages/legislatie/anexa-3-rcr-indicatoare-rutiere.pdf#page=16) as references. M uses red, R blue and E green. Blue G and slate L are visual conventions for the add-on. The 16 local traffic faces share existing placement logic with matching exclusions in signstream. Keep the stock fallback for the other sign roles.

To rebuild from [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html), place the extract at `.runtime/md106.osm.pbf` and run `extract_md_guides.py` with pyosmium 4, then `pack_md_guides.py` with the prepared server available. The four md data files are derived from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The release includes 1,715 localities, 615 approach candidates, 6,493 numbered marker records and 591 tourist sites including 52 wineries. Address data loads by cell. No extract is needed to play.

`mdrefs` normalizes Romanian diacritics and validates route and address tokens. `mdguides` uses the Dniester region for language and the existing country boundary for placement. The distance graph follows mapped road direction and shared route references. It can miss destinations on disconnected sections. The shared clearance and spacing filters can skip signs. Gantries use the shared divided-road geometry checks.

Run `make_md_signs.py` for static artwork, `check_md_signs.py` for server integration, and `preview_md_signs.py` for a sheet of sign textures. The diagram and service layouts on the sheet are examples. `replay_mdsigns.py` uses the extracted road geometry, estimated widths and flat terrain. It reproduced 583 candidate panels including 70 in the Russian-language region.

### v113 Moldovan road environment

`pack_md_roads.py moldova-latest.osm.pbf` rebuilds the local road index with pyosmium and Shapely. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). The current index includes 2,838 industrial polygons, 1,730 way conditions and candidate service, stop, parking and memorial sites. Use the same snapshot as the other Moldovan packs to reproduce the exact index.

`regionalpaint` enables Moldova without inferring colored crossings or stop zigzags. `mdpavement` preserves existing materials and smoothness tags, filling missing conditions with way records and regional defaults. Untagged paved factory access roads can use slab textures. The existing opaque paint pass handles fresh asphalt. Industrial wheel wear uses cropped strips. `roadrelief` shares the visual classifier and existing contact and rut routines. Country selection uses a nine-point tile check and skips mixed border tiles.

`mdroads` and `mdroadart` use the existing Moldovan atlas, native tree props, optional stand-ins for mapped services, draped parking pads and modular barriers. The ditch profile sits on the terrain. Culvert mouths are decorative and leave the native driveway surface intact. Roadside sites are candidates, subject to available space, active service props and terrain. Barrier and tree distribution is procedural. Run `check_md_roads.py` for coverage including an R30 geometry replay on level ground, and `preview_md_roads.py` for the near model sheet.

### v112 Moldovan religious and cultural architecture

`pack_md_culture.py` uses pyosmium and Shapely with a Geofabrik Moldova PBF. Geometry and tags derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. [Curchi Monastery](https://moldova.travel/en/experiences/178-curchi-monastery) informed the design of the Nativity church. The catalog excludes existing dedicated landmarks including the Tkachenko hall, the Chișinău cathedral and the Old Orhei churches.

`mdculture.py` checks national boundaries and uses the shared site placement and tile ownership code. The current offline replay renders 509 parish churches, 31 chapels, 239 cultural halls and 16 monastery structures. These are individual models at mapped coordinates. Their proportions and details are artistic approximations. No interiors. Keep the base of gate 617885915 open over the service way. `mdmemorial.py` screens mapped cross points and cemetery polygons against nearby roads, terrain, obstructions and water, with a per-tile budget. It uses plain stones for unclassified cemetery plots. The asset pack reuses the existing Moldova atlas.

Run `check_md_culture.py` for placement, gate clearance, collision export, duplicate checks and roadside detail tests. Run `preview_culture.py` to render the model sheet.

### v111 Southern Moldova

`pack_md_south.py` builds three local layers from a Geofabrik Moldova PBF with pyosmium, Shapely, Pillow and NumPy. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Relations 1699032 and 1699034 supply the Gagauzia and Cahul boundaries. The broad extract includes 5,185 closed vineyard ways and 359 site outlines, including 30 wine-related outlines. These are candidates before country and regional filtering. The [Valul lui Traian wine region](https://valulluitraian.com/) informed the visual direction. Individual buildings are modular interpretations.

`mdsouth.py` and `southart.py` select production halls, cellars, sheds and barns on existing building outlines. Preserve housing, shops and civic uses. Rectangular silo and press compounds have an individual collision envelope. `mdsteppe.py` supplements native vine rows, skips blocked and already planted areas and checks row spans. The 18 m protection grid keeps open-land drying away from mapped settlements, wetlands, orchards and woods. Both terrain workers call the same paint function. The independent prepare hook upgrades already prepared northern Moldova installations.

Run `check_md_south.py` and `check_scope.py` for placement, terrain, collision, preparation and cross-border tests. `preview_south.py` renders actual meshes and plots the generated vine segments over simulated obstacles on flat terrain. The grass diagram uses synthetic grass cover at real coordinates.

### v110 Orhei, Soroca and central Moldova

The shared Moldova placement code handles six landmarks. `server/mdcentral.py` holds the catalog, detailed and collision meshes, hill polygon and porch variations. The renderer shares the existing Moldova material and window atlas. The hill filter only runs on residential candidates in Moldova’s North profile. Mapped floor counts take precedence. Orhei and Codrii bias existing homes toward local limestone.

Soroca's five towers follow the mapped ring and covered approach. The church, bell tower, two cliff façades and fragmentary Butuceni walls are stylized exteriors. Keep the ruins south of service way 72300030. Map positions and the hillside polygon derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, via Geofabrik Moldova. Inputs include relation 12593748 and ways 1368628367, 619554117, 905987143, 776777976, 125002446 and 72300025.

References include [Soroca Fortress](https://turism.gov.md/en/obiective_turistice/cetatea-soroca/), [Old Orhei](https://orheiulvechi.com/en/cultural-heritage/) and [Soroca’s hill district](https://lim.md/en/explore/roma-hill/). Run `check_md_central.py` to check mesh detail levels, collision, service road clearance, tile ownership and regional eligibility. Run `preview_orhei.py` to render the model sheet.

### v109 Bălți and northern Moldova

`server/mdnorth.py` builds on the existing North and Bălți style zones inside Moldova. Keep Dniester and Chișinău out of this profile. Retail evidence uses mapped businesses within Bălți building outlines and matches the streamed footprint by position and approximate area. Explicit housing and civic uses take priority over district inference. `baltiart.py` uses modular façades and lightweight far meshes. `moldova.py` reuses the northern porch, shutter and apartment end-wall variants. The Romanian atlas uses the existing window night masks. Industrial fences share the concrete panel geometry from `dniesterstreet.py` through its perimeter-only mode. No checkpoints, flags or Russian signs are added by that path.

`prepare.py` hooks `mdorchards.landscape` into the vegetation worker. Supplementary rows use its native orchard generator. Reserve existing trees, orchards, roads, buildings, water, vines and other mapped vegetation before adding trees. Skip extra trees if terrain is incomplete. The plate shows a synthetic flat-terrain clearance test on a real orchard outline west of Bălți. Most plots lack species tags, so the renderer uses the existing deciduous orchard group.

The footprint evidence, districts, orchard polygons and wire spans derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). Run `python pack_md_north.py moldova.osm.pbf` with osmium and shapely to recreate the two compressed JSON files and wire data. Run `python make_md_north.py` for the textures. Visual inspiration includes the [Bălți shopping centre study](https://monumentalmodernism.com/entry/shopping-centre-balti). The ornament patterns are original designs.

Test with check_md_north.py, check_chisinau.py, check_dniester.py, check_moldova.py, check_windows.py and check_scope.py. Render with preview_balti.py.

### v108 Moldova • Dniester profile

`server/dniester.py` tests OpenStreetMap relation 65335 inside the existing MD country mask. This replaces the rough Dniester longitude cutoff. It preserves the interior ring and declines regional buildings that straddle the boundary. No international borders, country codes or border UI changed. The 13 internal checkpoint nodes in `pack_dniester.py` are a reviewed subset. Avoid selecting all border_control nodes. A post needs a generated road and free space, with the barrier fixed upright. The mapped industrial edges are candidates for concrete wall sections, subject to clearance and slope filters. Trolleybus wires share the Chișinău planner with a separate network and older pole style.

Bender’s inner citadel uses eight perimeter towers and a separate outer gate. Its collision geometry leaves the courtyard and gate passages open. The mapped museum and stage keep their own footprints. See the [Bender Fortress assessment](https://www.mec.gov.md/sites/default/files/09_twmd_activity3.6_report_benderfortress_2019_final_web.pdf#page=10) and [Tiraspol city centre reference](https://moldova.be/en/sights/tiraspol-centrum/). Models are simplified interpretations. Heights, walls, square paving and pole positions are approximate.

Site positions, boundaries, contact spans, industrial edges and checkpoint points derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). Regenerate `server/data/dniester.json` and `dniester_wires.json` with `python pack_dniester.py moldova.osm.pbf` using osmium and shapely. Run `python make_dniester.py` after updating the Moldova atlas. The two atlases share window mask coordinates. Run check_dniester.py, check_moldova.py, check_chisinau.py, check_windows.py and check_scope.py, then preview_dniester.py for the model sheet.

### v107 Chișinău

`server/chisinau.py` selects modular façades and owns the fixed sites. The eight Dacia sections use separate elevations and local axes directed away from the centreline. Check the combined parent and split building parts before changing their overlap test. The four corners of the arch leave the middle open. `server/mdcityart.py` uses the Moldova housing atlas and existing night masks. Geometry and dimensions are approximate. See the municipal [City Gate reference](https://visit.chisinau.md/en/obiective_turistice/portile-orasului/).

The site positions, footprint measurements and `server/data/chisinau.json` derive from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) © OSM contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). Rebuild the wire data using Python with osmium and `python pack_chisinau.py moldova.osm.pbf`. Each row stores two endpoints with latitude and longitude in ten-millionths of a degree, two normal components in thousandths per endpoint, then the one-way flag. Only trolley_wire=yes is included. Bridges and tunnels are skipped. `mdboulevard.py` also checks the generated road heading, proximity, terrain and post clearances. Avenue trees use the stock street tree and respect mapped trees where enabled.

Run `python check_chisinau.py` and `python preview_chisinau.py` with the same base package as the Moldova checks. The Dacia fixture uses reconstructed roads and flat terrain. Check terrain alignment and contact wire continuity again in game after a map update.

### v106 Moldova residential foundation

`server/moldova.py` uses the existing MD boundary index, checks footprint vertices and picks from nine approximate regional mixes. The shared `armenia.family` function preserves the previous eligibility rules and replacement probabilities. Keep the residential renderer independent of the other country street and road profiles. The apartment renderer in `tajikistan.py` shares the balcony and window geometry. The six shop tiles and painted gates are in `bne_md_homes`. The matching night masks reuse the same window UVs as Uzbekistan.

`mahalla.py` reserves neighboring plots, roads, driveways and walks. A roadside well may be just outside the wall or inside if there is room. Do not let the front wall veto its own well. A vine canopy requires a wide open gate and a clear approach. `gardens.fit` samples all four corners and the center. `yards.solids` and spawn guards follow the collision shapes. Regional names are style weights, not administrative borders.

Rebuild the atlas with `make_md_homes.py`. Run `check_moldova.py`, `preview_moldova.py`, `check_windows.py`, `check_scope.py` and the Turkmen, Uzbek, Tajik and road checks sequentially. To replay real layouts run `validate_md_homes.py path/to/moldova.osm.pbf` with pyosmium. Source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik Moldova](https://download.geofabrik.de/europe/moldova.html). The raw extract and sample are excluded from the add-on. An offline sample with assumed road widths and level terrain replaced 1,042 of 1,176 residential-tagged footprints and 4,184 of 6,360 total footprints including outbuildings and nonresidential uses. Actual Overture classification, terrain and local settings can change those counts.

### v105 Fresh asphalt paint

The original Arkadag g17_86676_50526 skin already had the lines. Comparing the exported triangle centroids to overlapping fresh pavement showed about 28% below the surface. The stock paint and the regional overlay also used translucent materials. The v99 flat-road median test missed both issues.

Keep line_white until after snowroad remapping. regionalpavement.faded flags only white lane, center and edge paint on new asphalt. pavementpatch.fresh_paint carries the flag through _chunk and swaps the remaining ground paint at roadmesh.build time. The dedicated opaque bne_rs_fresh_white is exempt from local alias creation. Raise it 9 mm after ground fitting and before vertex deduplication. No change to physics. make_pavement.fresh_paint generates the new texture and material.

Run check_tmroads.py for the curved six-lane road with 1/128 m terrain rounding, export, snow override and lane suppressions. Run check_junctions.py, check_roadcontinuity.py, check_pavement.py, check_roadpaint.py, check_arkadag.py, check_launcher.py and check_scope.py sequentially. Recheck Akhan şaýoly visually after restarting the launcher and game.

### v104 Turkmen border stations

`server/data/tm_crossings.json` contains one OSM anchor per yard in latitude, longitude, neighboring country, local label and node ID order. Sourced from the Geofabrik Turkmenistan extract (© OpenStreetMap contributors, ODbL). Excluded railway and inland posts and a restricted approach tagged access=no. Serhetabat needs the 35.1° latitude floor. Keep the end of the Uzbekistan slice at TM_START. Turkmen stations use the shared road fit, collision and cross-tile ownership checks plus tmguides.interior. Do not put separate anchors on each carriageway.

Run `make_tm_border.py` to rebuild the bilingual atlas. The Afghan row uses Dari and the Iranian row uses Persian, shaped before rasterization. Run `check_tmborder.py`, then `preview_tmborder.py`. Run `validate_tm_sites.py path/to/turkmenistan.osm.pbf` with the osmium Python package for an optional road and footprint replay. The development extract yielded 11 pairs of one-way canopies and two shared two-way canopies on flat test terrain with estimated widths. Different map versions or slopes may affect the result. Run tests sequentially because they rebuild the same runtime. The launcher owns the packaged texture and material, with no extra downloads.

### v103 Turkmen landscape

- Run `pack_tm_land.py` with the [Geofabrik Turkmenistan extract](https://download.geofabrik.de/asia/turkmenistan.html) at `.runtime/tm100.osm.pbf`. The compressed planting atlas uses independent 256 by 256 pages and a bounded cache. The game needs only the packed data. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.
- The snapshot includes 104 open sections tagged as the main canal. Centerline buffers are estimates. Separate water polygons and the client's water mask keep new plantings off the water. The greenery and texture pass does not excavate channels or add a water surface. Keep it paired with v102's irrigation meshes. Exclude drainage collectors, buried sections and industrial land.
- `prepare.py` connects the planting pass to the native vegetation cache. `server/earthd.py` and `server/blockworker.py` share the terrain and aerial tint functions. Overture farmland supplies the field geometry. The local index adds crop exclusions and supplemental orchard rows. Unknown crops use the parcel ID for stable regional variation. Coastal salt-tolerant scrub is represented by shorter native desert shrubs.
- Run `check_tmland.py` for terrain, crop meshes, country scope, vegetation export and clearances. Run `validate_tmland.py` for the optional OSM bridge replay. It tests 31 bridge samples in this extract against a buffered roadway and simulated dry cover on flat ground. `preview_tmland.py` draws the [offline illustration sheet](docs/tm-land.jpg). Run `check_scope.py` to check offline startup and restoration.

### v102 Turkmen industry and agriculture

- Run `pack_tm_industry.py` with the [Geofabrik Turkmenistan extract](https://download.geofabrik.de/asia/turkmenistan.html) at `.runtime/tm100.osm.pbf`. The builder uses osmium and Shapely. The runtime only needs `server/data/tm_industry.bin`. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.
- The snapshot contains 987 areas, 832 point or footprint records, 2,651 equipment candidates and 3,402 corridor segments before terrain and access filtering. These layers overlap. No national spawn total is implied. The index uses OSM nodes and ways. Untyped wells outside the western oil region receive neutral collection equipment. Buried lines, offshore platforms and pipelines without above-ground evidence are excluded.
- The TM industry pass uses the shared Caspian industrial material and existing low-detail and collision exports. It owns surface pipes and regional transmission upgrades across Turkmenistan, including the Karakum. The legacy desert index can still contain pipe records. Do not emit them a second time. Keep the native pylon if the replacement cannot be exported.
- Run `check_tmindustry.py`, `check_turkmenistan.py`, `check_karakum.py`, `check_tmstreet.py` and `check_scope.py`. Run `preview_tmindustry.py` for the [mesh sheet](docs/tm-industry.jpg). The optional `validate_tmindustry.py` replay samples 75 locations using OSM footprints, road and rail geometry, estimated widths and flat ground. It does not simulate live streaming or terrain.

### v101 Turkmen street furniture

- Run `make_tm_street.py` to rebuild the atlas, `check_tmstreet.py` for placement, materials, collision and wiring checks, and `preview_tmstreet.py` for the [model sheet](docs/tm-street.jpg). Run `check_scope.py` to test offline startup, texture installation and restoration.
- Run `pack_tm_street.py` with the v100 [Geofabrik extract](https://download.geofabrik.de/asia/turkmenistan.html) at `.runtime/tm100.osm.pbf` and the build-only osmium dependency. The game only needs the packed index. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0.
- `validate_tmstreet.py` replays roads, paths and buildings near 45 locations in this snapshot with estimated widths and flat ground. It does not run the game. The source includes 1,456 bus stop candidates and 16 explicit no-shelter locations. These are placement inputs, not guaranteed spawn counts.
- `tmstreet.py` uses the shared street planner. Keep the Arkadag, motorway and Karakum placement records ahead of this pass so their shelters and stations take priority. Preserve the native station collision and pump triggers. Only supported existing canopies receive fascia trim. TM flags, banners, stall variants and the mix of playgrounds and shaded seating are procedural.

### v100 Turkmen signs

- Run `check_tmsigns.py --preview` after preparing the local client. It checks bilingual DDS rendering, measured distances, roundabouts, motorway and airport boards, kilometre plates, the Turkmen alphabet, localized Overture street labels and OSM address matches. `make_tm_signs.py` rebuilds the four plaque palettes. The TM sign pass shares the existing regional pole, service, airport, diagram and gantry systems.
- The offline data covers 2,019 localities, 767 candidate advance boards including 63 motorway approaches, 119 tourist sites, 11 passenger terminal locations, 1,169 services, 4,917 addresses and 596 estimated kilometre positions per carriageway. Distances can be missing on ambiguous routes. A roundabout's names can come from posted destinations, nearby facilities or the bearing of a single clear departure. Warnings are sparse procedural cues.
- For a rebuild use the [Geofabrik Turkmenistan extract](https://download.geofabrik.de/asia/turkmenistan.html) as `.runtime/tm100.osm.pbf` with build-only osmium 4. Run `extract_tm_guides.py`, then `pack_tm_guides.py` and `replay_tmsigns.py`. Check the two motorway chains for disconnected or branched ways after a data refresh. Existing toll locations from v99 provide the canopy exclusions. The replay uses real mainline geometry, 11.25 m widths and flat terrain. Packed files are sufficient at runtime. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0.

### v99 Turkmen roads and dark asphalt markings

- Run `check_tmroads.py` for white-line elevation and order, suppression tags, surface selection, missing lane counts, collision geometry, .ter round trips and sand contact. Run `check_junctions.py` to check all registered countries. `preview_tmroads.py` renders the motorway kit and illustrative road strips at independent scales.
- `pavementpatch.py` applies the fresh-asphalt hook after Arkadag. `server/tmpavement.py` handles geographic treatments, drift heights and native SAND pixels in both ground generation paths. `server/tjpavement.py` supplies the shared physical profiles. Stronger distress stays off motorways. Verify handling on a live client before tuning amplitudes.
- To rebuild the offline motorway index, save Overpass responses to QUERY and TOLL_QUERY from `pack_tmroads.py` as `.runtime/tmroads99.json` and `.runtime/tmtoll99.json` respectively. Run that script with Shapely 2 then `replay_tmroads.py` for a flat-terrain clearance replay using the source alignments. The reference snapshot pairs 18 toll nodes into nine plazas. Check counts again when refreshing. Players need only the packed data. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.
- `make_karakum.py` builds the shared atlas and track material. `server/tmroads.py` checks site ownership, approach geometry and clearances. `server/tmawtart.py` generates open-span toll collisions and service models. The tolls are decorative.

### v98 Rural Turkmenistan and the Karakum

server/karakum.py supplies the common ground displacement, dry-pixel tint, terrain classes and tile placements. Keep earthd.py and blockworker.py aligned. The roadrelief key invalidates the previous terrain. prepare.py trims vegetation scatter in open desert. server/karart.py supplies modular scenery and the inner crater skin. bneWelcome.lua manages engine emitters and lights within 475 m and checks ground height after rebases. The terrain owns crater collision. Do not place a solid cap over it.

Run make_karakum.py for the two textures. For a data refresh, save the four Overpass responses named in pack_karakum.py in .runtime/ as kar98.json, lines98.json, darvaza98.json and high98.json, then run the packer with Shapely 2 and NumPy. The derived server/data/karakum.bin is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. The runtime does not require the extracts.

Run check_karakum.py with Lupa for the simulated Lua lifecycle and terrain tests. replay_karakum.py optionally uses high98.json to check a north–south strip of highway on flat ground. preview_karakum.py renders actual mesh geometry without the game particles. In game, check a night approach to Darvaza, the camp tracks and the spacing of isolated services. Placement uses approximate regional masks and building clearances. Dunes are limited to the central core and require active road grading.

### v97 Turkmen heritage

server/tmheritage.py indexes server/data/tmheritage.json and handles tile ownership. server/tmhart.py builds the near, distant and collision geometry with shared Silk Road primitives. The cached placement data derives from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. To rebuild, save the four Overpass responses listed in pack_tmheritage.py as .runtime/tm{key}97.json and run that script with NumPy and Shapely 2. Run make_tmheritage.py for the texture atlas, check_tmheritage.py for coverage and preview_tmheritage.py for the contact sheet.

The ramparts use sampled terrain at both ends. Cemetery clusters are illustrative placements inside mapped plots. Individual building heights and ruins are estimates. Keep the Beni Makhan override as long as the map tags it as an active mosque. In game, check terrain around Old Nisa, the Dayahatyn gateway and road clearances near the horse monuments.

### v96 Türkmenbaşy and Awaza

The local TM coastal profile in server/tmcoast.py handles footprint classes and tile-owned outdoor props. server/tmseaart.py shares the city glass, marble and night masks. The extra sign atlas uses stable slots sorted by map ID. Keep the sign art and server/data/tmcoast.json together. The packaged data derives from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. Furniture positions are generated candidates. Crane and navigation light positions use mapped points.

To rebuild, save the MAIN and DETAIL Overpass query responses from pack_tmcoast.py as .runtime/tmsea96.json and .runtime/tmcoast96.json respectively. Run pack_tmcoast.py with Shapely 2 and NumPy, then make_tmcoast.py. The runtime uses the small prepared JSON only. Run check_tmcoast.py for normal tests. Add --replay for the optional map sample on level ground. Run preview_tmcoast.py --mapped after replay to use map outlines for the hotels, or omit --mapped to use rectangular fixtures.

Recheck check_turkmenistan.py, check_arkadag.py, check_ashgabat.py, check_windows.py and check_scope.py before packaging. Test the resort approach at night, coastline water masks and terminal clearances in game. Ship and cargo operations are outside this update.

### v95 Arkadag

The reusable DistrictGrid in server/neighborhood.py rotates geographic centers into local meters and groups them by street dividers. Arkadag uses a 48-degree alignment and approximate avenue boundaries. The grouping does not depend on tile origins, generation order or the seed used by individual buildings. The planned development uses server/arkadag.py and server/arkart.py with the existing Ashgabat material, glass roughness map and day/night atlas. The approach roundabouts use the circular clearance option of the shared planner.

The pavement hook upgrades the existing runtime after the v94 width pass. Keep the change local to Arkadag. It adds a pavement-only profile and skips the regional wear details that need a paint plan. Stock markings, road physics and traffic stay with BeamNG.Earth. The shelter replacement preserves the curb pose and removes its stock counterpart only after mesh attachment succeeds.

Run check_arkadag.py, check_ashgabat.py, check_turkmenistan.py, check_windows.py, check_scope.py and preview_arkadag.py. For the optional map test save the Overpass JSON response to QUERY in check_arkadag.py as .runtime/ark95.json and run check_arkadag.py --replay. The sample contains 137 apartment and 120 house footprints on simulated level ground. The civic test treats mapped public buildings as generic outlines. The map extract is excluded from the distribution. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.

### v94 Ashgabat

The capital profile in server/ashgabat.py uses the TM country and city checks, the common boulevard planner and the Tashkent underpass fitter. server/ashart.py generates three independent landmark meshes and five modular facade families. Upstream road geometry gets the width adjustment before measurements. pavementpatch.uz_widths also upgrades a prepared v93 runtime. Preserve both the spec cache version and the blockworker cache version when changing placement.

The fixture data in server/data/ashgabat.json derives from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. Run the Overpass query stored in pack_ashgabat.py and pass the resulting JSON file as its first argument to rebuild the candidate list. The landmark and square centers correspond to ways 257737556, 259552289, 257735550 and 250283294. Underpass positions approximate outer tunnel endpoints. Roundabouts require complete rings. Ground, slope and road checks can remove candidates.

Run make_ashgabat.py to rebuild the atlas, roughness map and night masks. Test with check_ashgabat.py, check_turkmenistan.py, check_windows.py, check_tashkent.py, check_dushanbe.py and check_scope.py. Run preview_ashgabat.py for the model sheet. In-game verification should cover a night drive, a pair of divided avenues and the three landmark approaches.

### v93 Turkmenistan housing

The building planner uses the TM country index and checks footprint vertices before applying the ten approximate style zones in server/turkmenistan.py. Keep TM separate from the UZ street, culture and industry layers. The shared Central Asian facade builder in server/tajikistan.py handles modular bays and glazing. The TM profile supplies wall finishes, carpet panels, parapets, rooftop details, gates and rear buildings. server/mahalla.py fits neighboring fronts to street geometry. server/gardens.py fits annexes to terrain and server/yards.py handles collision.

Run make_tm_homes.py to reproduce the Turkmen facade and carpet atlases. Keep the shared window UVs and night mask alias in make_windows.py. Run check_turkmenistan.py, check_windows.py, check_scope.py and preview_turkmenistan.py against the prepared runtime. Keep regression coverage for Uzbekistan and Tajikistan.

For optional map replay, save the response to QUERY in validate_tm_homes.py under .runtime/tmhomes.json and run that script. It uses public [OpenStreetMap](https://www.openstreetmap.org/copyright) footprints and roads with assumed widths and level terrain. The total includes nonresidential footprints. No map extract is needed by the preview or included in the package.

### v92 Uzbekistan border crossings

Run make_uz_border.py to rebuild the atlas. The renderer uses Segoe UI Bold and Arial Bold and joins Dari glyphs before baking. Keep the BOARDS order aligned with UZ_ROWS in server/ruborder.py. Run check_uzborder.py and preview_uzborder.py after changes. Recheck TJ, KG and KZ stations whenever paired host logic changes.

server/data/uz_crossings.json records one anchor per Uzbek compound with latitude, longitude, neighboring country, display label and node ID. Source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Jartepa uses the [western entrance gate](https://www.openstreetmap.org/node/4351191542). For offline replay, save the Overpass response to QUERY from validate_uz_sites.py as .runtime/uztestborder.json. The replay uses flat elevations and estimates widths when missing. Check actual streaming and slopes separately.

### v91 Uzbekistan vegetation and terrain

Run prepare.py before check_uzland.py and preview_uzland.py. The preview renders offline test plots with controlled elevation and ground cover. The terrain tests compare split tiles, protected surfaces and mixed-country edges. Vegetation tests exercise the native exporter, crop priority, disabled mode and space around roads, existing trees and industrial sites.

server/uzland.py shares terrain rules between blockworker and earthd. The vegetation patch in prepare.py upgrades existing installations and uses native groups for tree and shrub variation. New groves require elevation samples and are capped at 190 trees per cell. Keep the UZ country mask inside the broad activation bounds. Use 64-bit cumulative indices for the northern waterways even though the packed deltas are 32-bit.

To rebuild server/data/uz_land.bin, use the uzindustrial response from pack_uz_industry.py and save the Overpass responses from pack_uz_land.py under .runtime/<key>.json. Then run pack_uz_land.py. The packaged snapshot includes 3,549 river and canal ways, 579 park outlines and 363 vineyard plots. Source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.

### v90 Uzbekistan industry and agriculture

Run prepare.py first. To rebuild the bundled index, save each Overpass response for PREFIX plus QUERIES[key] in .runtime/<key>.json and run pack_uz_industry.py. The compressed index derives from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0. Its 54,203 candidate modules include 43,790 solar blocks. The 10,841 path records split into short spans on demand. Counts represent placement candidates and path fragments.

The building pass uses the existing Uzbek farm slot. A works/ prefix selects the industry mesh for close, distant and collision exports. Existing silk and textile kits retain their Uzbek signs. Nearby equipment follows rotated plot boundaries and must clear native equipment, roads, walks, yard walls, water and building footprints. Successful placements reserve space in the following rural and street passes. Substations and oil wells defer to native equipment. New pumpjacks and trucks are static.

Only gas pipelines explicitly marked overhead or overground receive exposed pipe models. Small irrigation channels with an unknown width use a narrow profile on unnamed stretches. Skip larger named channels with unknown widths. Water and mine benches are local geometry. The pass leaves hydrology and terrain unchanged.

Run check_uzindustry.py for mesh, collision, country, clearance and fallback checks. validate_uz_industry.py replays 19 flat-ground OSM samples with its two query files. preview_uzindustry.py generates the model sheet. The cache version is uz90.

### v89 Uzbekistan street furniture

The Uzbekistan profile in server/uzstreet.py uses kgstreet for stock prop replacement, spacing, terrain checks, forecourts and apartment courtyards. server/uzstreetart.py draws local modules and shares the shelter, stall and playground geometry. The blue, white and green rail panels use the real sidewalk runs. Yellow pipes share the courtyard builder in tajikistan.py with extra clearance for Uzbek arches. The pole selector uses country boundaries and the wire pass checks both endpoints and terrain. Block cache version uz89 invalidates older tiles.

Run make_uz_street.py to rebuild the padded atlas on Windows. Run prepare.py before using pack_uz_street.py with its Overpass response at .runtime/uzstreet.json. The bundled index has 15,683 eligible records from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Of these, 576 fuel records have an explicit CNG tag or a matching name or operator. A fuel seed with remainder 2 modulo 3 selects the green canopy. Unmatched active stations use one of the other two colours. An active station keeps its triggers and existing fuel types.

Run check_uzstreet.py for map lookup, exclusion zones, gates, wiring, stock prop fallback, collision and export tests. The optional validate_uzstreet.py replays six areas of Nukus and Tashkent with flat terrain using its own Overpass query. preview_uzstreet.py renders the model sheet. Run each check separately since they share the prepared runtime.

### v88 Uzbekistan roads and A373 / A380

Use pack_uz_highways.py with the v87 ways and notices queries plus its own public Overpass query in .runtime/uzhigh.json. The derived OSM pack contains 14,069 way records, four tunnel bore paths represented by their endpoints, two pass board anchors and 100 candidate roadside stops including pull-offs. Rebuild the material atlas and sand using make_uz_highways.py. The pass signs sit on the approaches outside the tunnels. The illustrative roofs follow two separated approach alignments for 45 m each. Runtime road clearance and cut geometry can shorten or suppress them.

The road specifications hook in pavementpatch.py runs before measured widths. It only adjusts inferred two-way residential and living-street widths inside Uzbekistan, skipping explicit lane, width, parking and cycle data. uzpavement.py uses mapped surfaces and condition where available. Long highway wear patterns use location to avoid changes at every way split. The terrain relief and existing wear settings still apply. uzhighways.py and uzhighart.py handle ground placement, clearance, meshes and collision. Western transmission towers reuse existing power-line anchors and preserve conductor endpoints.

Run check_uzhighways.py for the offline terrain, collision and border fixtures. validate_uzhighways.py uses the local v87 Overpass road extract on flat test terrain. preview_uzhighways.py renders the meshes and texture swatches. check_scope.py exercises offline startup and restore. Verify the real A373 tunnel mouths and A380 shoulder blending in game.

### v87 Uzbekistan road signs

The Uzbekistan profile in ruguides.py uses uzrefs.py for route families and spelling, uzguides.py for map lookups and the shared board, gantry, roundabout and plaque builders. Nearby OSM and Overture points supplement the offline data. A separate cache key keeps Karakalpak names inside the mapped regional boundary. Unknown translations stay blank. The airport symbol without an arrow indicates a nearby terminal. Only tagged turns receive airport arrows.

The pack contains 6,847 settlements, 1,544 advance board candidates for 270 destinations, 113,686 route samples, 172 kilometer records, 28 terminal points, 462 attractions, 10,717 service points and 289,209 street and number records. The route graph respects one-way segments and uses shared node IDs. Tashkent’s radial roads can end at the ring up to 10 km from the city label. Two conflicting milestone values on the M34 and M39 overlap were excluded. Marker placement merges nearby posts facing the same way. Warnings are inferred and do not represent a survey of existing signs.

For a data refresh, use the Overpass queries in pack_uz_guides.py, then run that script after preparing the server. The pack includes derived OSM data under ODbL 1.0. Address cells are loaded individually. Run make_uz_signs.py for the plaque texture and check_uzroads.py --preview to regenerate the sign sheet and exercise the placement fixtures. The v87 tile revision invalidates old building and marker caches.

### v86 Aral Sea and Kyzylkum

- `server/aral.py` reads 13 vessel outlines, eight ruin outlines, 40 camp points and 453 named canal ways split into short lookup runs. The site index `server/data/uz_aral.bin` contains gzip-compressed JSON derived from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). To refresh the index and atlas, save the two Overpass responses specified in `make_aral.py` and run `python make_aral.py`. Check for map changes before releasing.
- The ship generator replaces matching duplicate industrial footprints, including across tile seams. Each hull uses its mapped axis and dimensions. Model details and the two optional quay placements are artistic interpretations. The fortresses use approximate walls along selected site boundaries with gaps for erosion and mapped access. The canals use width tags when present, a 6 m default and a 12 m visual cap. They skip existing mapped water, roads and buildings. The model kit shares the Uzbek building passes for ships and derelict workshops. Pen openings stay outside the building guard boxes.
- The two ground painters use the same world coordinates. The vegetation hook reduces inferred scatter and edge trees while preserving measured canopy and planted rows. Ground profiles are approximate and keep the lower Amu Darya agricultural corridor separate. The Kyzylkum profile retains the shared housing eligibility rates. Derelict variants favour explicit disuse tags. On anonymous industrial footprints a small seeded share receives the same treatment, weighted towards the former coast.
- Run `python check_aral.py` for geometry, country masks, vegetation, tile ownership and collision checks. Run `python preview_aral.py` for the model sheet. Optional `python validate_aral.py` replays the two map samples listed in the file on flat ground with estimated road widths. Also run the Fergana, Uzbekistan, Silk Road, Tashkent, Tajikistan, vegetation, night window and launcher checks sequentially.

### v85 Fergana and rural Uzbekistan

- `server/fergana.py` selects footprints using the country mask, building class, local land use and offline POIs. The `uz_hall` rectangle is relative to the same tile origin as the building ring. Keep hollow bazaar aisles and farmyards out of the closed-building guard boxes. The collision mesh still covers counters, posts and buildings. The shapes are modular interpretations.
- `server/mahalla.py` allows smaller front setbacks on narrow lots and extra room for channels on deeper ones. `server/osh.py` shares market, crop and clearance logic. The Uzbek channel planner supplies real walks and offset guides on eligible local roads without walks. Gate and door positions use world coordinates. Skip unsuitable slopes, water and blocked plots. Field rows and channels use visual meshes. The crop selector works within the near-road budget of 56 field pieces per tile and uses stable parcel IDs when species data is missing. Mulberry crowns use a broadleaf proxy. The orchard hook in `prepare.py` must work on upgraded and freshly extracted servers.
- `server/data/uz_rural.bin` is gzip-compressed JSON derived from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The game uses the packaged file offline. To regenerate, save the two Overpass QUERIES in `make_fergana.py` as `.runtime/uzrural.json` and `.runtime/uzfarm.json` in order, then run `python make_fergana.py`. The atlas reuses original Silk Road tiles and Windows Arial Bold.
- Run `python check_fergana.py`, `python preview_fergana.py`, the Uzbekistan, Tashkent, Silk Road, Sughd, Osh and Tajik vegetation checks and `python check_scope.py` sequentially. Optional `python validate_fergana.py` uses the QUERY in that file saved to `.runtime/uzrcheck.json`. It replays road and building samples on flat ground with estimated widths. Nearby test windows overlap, so counts are per window.

### v84 Uzbek Silk Road districts

- `server/silkroad.py` contains the five local profiles, 29 site anchors, wall sampling and Registan paving. Each site is emitted only by its owning tile. The capital renderer and the shared housing rates still apply outside these districts. Keep mapped names and historic usage ahead of inferred storefronts. Generic old-town shops are approximate. The site table stores OSM IDs, geographic coordinates, local X angle from east and estimated dimensions in metres.
- `server/silkart.py` uses real openings in portal, gate, courtyard and trading dome geometry. Keep the lane open in the collision model and exclude hollow shapes from the solid-building player guard. Each wall section uses two sampled endpoint elevations. Registan’s decorative paving samples the drawn ground separately and adds no collision. Keep the tile center coordinates independent of Azerbaijan’s per-building bounds in the shared selector.
- `server/data/uz_silk.json` contains OSM-derived use hints and manually traced wall centerlines clipped around access routes. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The file is used offline. To reproduce it, save the two Overpass responses from QUERIES in `validate_silkroad.py` under the names in its docstring. The optional replay needs Shapely. Use `python validate_silkroad.py --write` only for a map refresh. Review changed road clearances and anchor IDs. Without the flag, the script verifies the stored dataset, replays the mapped footprints, compares adjacent tile ownership and checks collision against sampled road corridors.
- Rebuild original artwork with `python make_silkroad.py`. Run `python check_silkroad.py`, `python preview_silkroad.py`, `python check_uzbekistan.py`, `python check_tashkent.py` and `python check_scope.py` sequentially. Tests use a disposable runtime.

### v83 Tashkent

- `server/tashkent.py` gates city forms by country and approximate metro area. The 11 anchors replace matching mapped outlines, including component parts with a different tile owner. Only the anchor's tile exports the mesh. Keep coordinates and the long axis aligned with `server/tashart.py`. The shared city facade and avenue functions in dushart and dushanbe still default to Tajikistan.
- Apartment block seeds select one of 64 original panels from a separate 8 × 8 atlas in the Tashkent residential region. End walls share a material, with the same UVs at both detail levels. Only the glazed cells in the city atlas have emission masks. The metro stair canopies are exterior models. The 140 entrance candidates use OSM subway entrance nodes in the city area and are filtered by space, ground and water. Reserve memorials and fountain footprints before tiling public squares.
- Rebuild with `python make_tashkent.py` and `python make_windows.py`. Run `python check_tashkent.py`, `python check_uzbekistan.py`, `python check_dushanbe.py`, `python check_windows.py` and `python check_scope.py` sequentially. Use `python preview_tashkent.py` for the architecture and mosaic sheets.
- Optional real geometry replay uses QUERY in `validate_tashkent.py`. Save the Overpass JSON as `.runtime/tashgeom.json`, then run `python validate_tashkent.py`. The ten building sites include sixteen overlapping outlines at Nest One. The eleventh anchor is an OSM monument node, tested separately in the synthetic split-tile checks. Entrance data and site coordinates © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Raw query responses stay outside the distribution.

### v82 Uzbekistan homes and mahallas

- The country index gates Uzbekistan. The nine style zones in `server/uzbekistan.py` are approximate architectural mixes. Keep the shared housing eligibility rules and stable footprint seeds. The Uzbek atlas, balcony and roof details, mosaic ends, sun screens and shop graphics use the existing Tajik geometry with a separate Uzbek kit. The Tajik default path remains available.
- `server/mahalla.py` projects frontages onto minor roads. Adjacent tiles query neighboring outlines with a 42 m margin. Only reciprocal neighbors on the same side can each contribute half a gap up to 12 m. Each plot owns its gate and collision. Check roads, walks, driveways, garage ramps, buildings and slopes before adding runs. A frontage can survive without a rear enclosure. The first three runs of an enclosed lot are its returns and back, followed by up to two connectors. A frontage alone has at most two connectors. Keep gardens off those connectors.
- Rebuild with `python make_uz_homes.py` then `python make_windows.py`. Run `python check_uzbekistan.py`, `python check_windows.py`, `python check_scope.py` and `python preview_uzbekistan.py` from the launcher folder. The street test checks six frontages in both orders, a tile seam, crossings and driveways.
- For optional footprint replay, submit QUERY from `validate_uz_homes.py` to Overpass and save the JSON response in `.runtime/uzhomes.json`. Run `python validate_uz_homes.py`. Nine samples selected 675 of 921 mapped buildings including nonresidential footprints, with 107 fitted gates on flat test terrain and estimated road widths. This sample cannot predict the replacement rate nationwide. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The raw response is excluded from the release.
- Keep country-specific highway and road layers disabled here pending separate review.

### v81 Tajik border crossings

Run `python check_tjborder.py` and `python check_kgborder.py` for both sides of the shared border. Run `python make_tj_border.py` to rebuild the texture and material with Segoe UI Bold, Microsoft YaHei Bold and Arial Bold. The Dari captions reuse the Persian joining helper and are baked once. Run `python preview_tjborder.py` to inspect the actual mesh and sign faces.

The 21 anchors in server/data/tj_crossings.json use latitude, longitude, neighbour code, local name and source node ID. Pin one checkpoint or approach per compound. The coordinates and the Darvoz bridge endpoint in server/ruborder.py are derived from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Compare the [Kyrgyz border list](https://www.mfa.tj/en/main/view/151/tajik-kyrgyz-state-border), [Uzbek border list](https://www.mid.tj/index.php/en/main/view/152/tajik-uzbek-state-border) and [Panj bridge locations](https://the.akdn/en/resources-media/whats-new/news-release/tajik-and-afghan-officials-inaugurate-vanj-bridge-built-akdn-part-cross-border). The Afghan boards use [Dari](https://embassy.mfa.gov.af/en/afghanistan/). No live border or customs data is required.

For the optional offline replay, save the Overpass response to QUERY in validate_tj_sites.py as .runtime/tjtestborder.json and run `python validate_tj_sites.py`. It tests local roads, buildings and bridge decks on flat terrain with estimated missing widths. All 21 anchors fit that fixture. Check live slopes and streaming separately. The station planner checks the entire host footprint and separates opposing Kyrgyz and Tajik pins. Keep terrain, prop, deck and country checks active even on mixed tiles. The service windows, posts and raised booms sit outside the through lanes.

### v80 Tajik vegetation and landscape

Run `python check_tjland.py` to test the native vegetation build, road and reservoir masks, country scope, terrain seams, orchard export and farm mesh fitting. `python preview_tjland.py` renders the offline comparison. The samples use synthetic heights, land cover and test roads with the packed river data. They are illustrations of the rules. Check a streamed drive separately for density and distant tree transitions.

Both server terrain paths use tjland.paint after kgland and retain pamirland.paint. The launcher's prepare.py patches vegetation.py and bumps the vegetation cache. Existing measured crowns keep their positions, mapped leaf types remain authoritative and the eastern plateau keeps its earlier scatter reduction. The new road rows follow long segments next to cropland or riparian grass. They share the native tree grid with additional bank stands, capped together at 170 trees per cell. The server skips this extra planting without usable elevations or when the cell is incomplete.

The northern field planner also runs in fields-only mode for Khatlon and Hisor. Crops use the existing Sughd material. At most 56 strips share a batch, with 215 quads per near cotton strip and 15 at distance. They have no building collision boxes. The current OSM extract had no explicit cotton tags. Between 150 and 1,000 m the parcel thresholds are 58% for Khatlon, 39% for Sughd and 29% for Hisor, before geometry and exclusion checks. These are visual tuning choices. Ground crop textures remain native beyond the modeled roadside rows.

For an optional data refresh, concatenate PREFIX and each QUERIES value in pack_tj_land.py. Save the corresponding Overpass JSON responses as .runtime/tjriver.json and .runtime/tjcrop.json and run `python pack_tj_land.py`. The shipped server/data/tj_land.bin contains approximate 28 m riparian bands from 2,481 river and irrigation ways and 27 crop outlines. This derived database is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The game needs no live Overpass requests.

The [UNEP-WCMC Pamir landscape description](https://world-heritage-datasheets.unep-wcmc.org/datasheet/output/site/tajik-national-park-mountains-of-the-pamirs/) guided the contrast between high desert and river valleys. The [cotton suitability study](https://thedocs.worldbank.org/en/doc/9340f23764f23898c9ae90d64c24baac-0080012026/original/101-paper-AN-taj.pdf#page=12) guided the lowland preference.

### v79 Tajik industry and agriculture

Run `python check_tjindustry.py` for near and far meshes, collision export, building classes, barn and potroom fit, dam clearance and pylon fallback. `python preview_tjindustry.py` produces the model sheet. The optional `validate_tj_industry.py` map replay uses its Overpass QUERY saved as .runtime/tjindustry_test.json. It fits simplified roads and buildings on a nearly flat ground fixture. A live drive is still needed to judge terrain and reservoir alignment.

The new server/tjindustry.py profile uses the shared weathered industrial atlas, building footprint renderer and azoil placement checks. Buildings fall back to the stock model on unsuitable shapes. Dedicated Pamir and cultural sites take precedence. The index contains 3,471 areas, 68 point matches, 6,342 candidate equipment positions and seven dam alignments. One plant can have several candidates. At most 26 freestanding equipment jobs are selected per tile before the additional dam and pylon work. Keep the native pylon until its mesh attaches successfully. When changing the tower, recheck all six insulator positions against powerlines.ARMS and the height scale. Simplified low-detail collision covers solid structures and preserves open bays.

To refresh the index, run each PREFIX + QUERIES entry in pack_tj_industry.py through Overpass, save to .runtime/<key>.json and run the packer after the launcher has prepared the server. The compressed derived database server/data/tj_industry.bin is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Raw extracts stay outside the package.

### v78 Tajik street furniture

The shared kgstreet placement code accepts a regional profile. tjstreet supplies the map index, style choices, markets, apartment courts and channels. tjstreetart renders the near, distant and collision meshes with one material. Keep the station, shelter and billboard replacements transactional. Suppress the stock prop only after a successful mesh attachment. Active station triggers and pump geometry belong to the base mod.

The street layer runs after Tajik highway, Pamir and Sughd scenery. Pass the original building box count to distinguish a business within a footprint from a second stall at the same spot. Leave northern channels to Sughd. Gas lines follow the existing front yard and clear the gate. Utility wiring uses the concrete pole profile, cross-tile span repair and terrain-checked lower bundles. Respect the Tajik interior check and the existing road, water, slope, guardrail and access exclusions.

Run `python check_tjstreet.py` and `python preview_tjstreet.py`. Rebuild the atlas with `make_tj_street.py`. For an optional map refresh, save the Overpass QUERY from `pack_tj_street.py` as .runtime/tjstreet.json and run the packer. The initial tj_street.bin contains 3,153 candidate records including shelter exclusions. The separate optional `validate_tj_street.py` replay uses its QUERY saved to .runtime/tjstreet_test.json. Neither raw download ships in the add-on. The derived database is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

### v77 Tajik road signs

Run `python check_tjroads.py --preview` to regenerate the face sheet, then `python check_tjhighways.py` for the existing pass and herd infrastructure. The sign renderer uses the Tajik country mask, shared Central Asian gantries, service symbols, junctions and road graph. The Tajik plaque atlas has four styles and includes Ғ Ӣ Қ Ӯ Ҳ Ҷ. Rebuild it with `make_tj_signs.py`. The launcher adds name_tg to Overture roads. An offline OSM address point still requires a corresponding road and footprint before it can produce a house number.

`pack_tj_guides.py` contains the Overpass queries and consumes .runtime/tj{towns,ways,notices,addr}.json. The compressed tj_guides, tj_paths, tj_km and tj_addresses datasets in server/data are derived from [OpenStreetMap](https://www.openstreetmap.org/copyright) under ODbL 1.0. The initial build has 1,853 settlements, 421 candidate distance boards, 72 tourist sites, 8 terminal clusters and 20,192 address records. Route distances use the directed graph in pack_kg_guides.py. Shared node IDs prevent shortcuts between grade-separated roads. Kilometer 236 and 237 on РБ01 anchor 34 additional estimated positions along continuous sections. Recheck these anchors when refreshing data. Keep ambiguous legacy M references unassigned.

For a live test, compare an unobstructed approach with a constrained one, verify signs on both sides of a gallery and check that only one regional sign system is active at a time. The offline checks exercise generated textures, geometry and mocked tiles. They do not verify the live game camera or all mapped locations.

### v76 Tajik mountain roads

Run `check_tjhighways.py` after preparing the local runtime. It exercises both terrain resolutions, terrain export, adjacent tiles, junction protection, toll and gallery openings, deck edges, sign direction and the relief switches. `preview_tjhighways.py` renders the mesh sheet. For an optional data rebuild save each Overpass query in `pack_tj_highways.QUERIES` as `.runtime/<key>.json`, run the packer and regenerate the atlas with `make_tj_highways.py`. Keep the OSM attribution. Run `validate_tj_corridor.py` with the same local inputs to replay toll and gallery centre lines on flat ground.

The mountain passes reuse the Kyrgyz and Georgian placement code with Tajik country, site and artwork providers. The current index has six grouped toll sites within 35 m of a tagged toll road vertex, 45 elevation candidates and 23 short РБ01 covered alignments inferred from map geometry. Use actual tunnel ends for nameplates. Retain existing deck width and avoid duplicating native toll islands. The Pamir kit continues to supply the hydro, shop and fuel details.

`regionalpaint` enables the TJ road pass without inferred bus zigzags or coloured crossings. `tjpavement` selects the treatment and stamps shallow terrain details in ground coordinates. `roadrelief` combines the strongest positive and negative offsets with the existing terrain pass. Keep the relief cache revision and scenery version in sync when changing geometry. The continuity patch upgrades both old and fresh prepared servers.

### v75 Pamir valleys and plateau

Run `check_pamir.py` for near, simplified, skyline and collision export, country boundaries, flat and steep sites, ground cover, mapped camps and power, farmland clearance and native fuel/bridge overlap. Run `preview_pamir.py` to render the shipped meshes. Regenerate the atlas with `make_pamir.py`. For an optional map refresh, use the Overpass queries in `make_pamir_map.py`, save each response as `.runtime/<key>.json`, and run the compiler with Shapely 2. The runtime reads the packed data only. Retain OSM attribution and recheck map-dependent samples after a refresh.

`pamirland` stores district boundary crossings at 0.0002° latitude intervals, tests TJ membership with the shared country lookup and styles native surfaces. `prepare.py` hooks inferred vegetation only. `pamir` uses the Tajik residential selector plus specific mapped uses and fits independent jobs to the drawn terrain. `pamirart` uses one 2048² atlas. Kyrgyz felt dwellings reuse the Issyk-Kul mesh. Deck checks use the base footbridge height test and road clearance. No road profile or refuelling logic changes.

### v74 Khujand and northern Tajikistan

Run `check_sughd.py`, `check_osh.py`, `check_tajikistan.py`, `check_dushanbe.py` and `check_scope.py`. Use `preview_sughd.py` for the mesh sheet and `make_sughd.py` for the atlas. The shipped `server/data/tj_sughd.bin` contains 486 site records, 22 market polygons, 41 possible stops and three fortress wall paths. These counts overlap. To regenerate it, save each Overpass query in `make_sughd_map.py` with the prefix `[out:json][timeout:150];` to a corresponding JSON file named by its key, then pass that directory to the script. Map source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

Keep the site anchors in `server/sughd.py` independent of generic building classification. The shared planner in `server/osh.py` receives the northern profile only inside the Tajikistan pass. Market and farm details share the same fit, driveway, terrain and clearance tests. The gatehouse collision meshes leave an opening, while the decorative courtyard arch sits above the existing yard gate collision.

### v73 Dushanbe

Use `check_dushanbe.py` to test tile ownership, mapped-outline replacement, mode-off handling, city routing, render distances, collision export and boulevard clearance. Regenerate the atlas with `make_dushanbe.py` and the mesh sheet with `preview_dushanbe.py`. The player guide lists site references and coordinates.

`server/dushanbe.py` adds the six sites in the shared building tile path, including tiles without building footprints. Keep point anchors independent of Overture building tags. The anchor owner emits the model while neighboring tiles suppress overlapping stock parts. The palace, Navruz Palace and Somoni heights are artistic estimates. Keep landmarks in the distant skyline and use simplified geometry for collisions. The reusable city kit in `server/dushart.py` uses the same atlas for façades, plaza tiles, fountains and boulevard details. The Dushanbe gate uses the Tajikistan profile's approximate urban bounds. Median and sidewalk planning reuse the existing road clearance checks.

### v72 Tajik residential foundation

Run `check_tajikistan.py`, `check_kyrgyzstan.py`, `check_estates.py` and `check_scope.py`. Use `preview_tajikistan.py` for the model sheet and `make_tj_homes.py` to regenerate the atlas from the shared housing cells. The floral patterns are original designs inspired by [Tajik Chakan embroidery](https://ich.unesco.org/en/RL/chakan-embroidery-art-in-the-republic-of-tajikistan-01397).

`server/tajikistan.py` uses the country lookup before applying approximate Dushanbe, Hisor, Sughd, Khatlon, Zeravshan, Rasht, western Pamir and eastern Pamir weights. Keep the whole-footprint checks in `buildings.py` and pass the same wall height to rendering, collision and spawn guards. Reuse the shared family selector for future countries.

For optional footprint testing, save the public Overpass response to QUERY in `validate_tj_homes.py` as `.runtime/tjhomes.json` and run that script. Source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This offline check uses flat terrain and individual building ways. Counts include nonresidential and ineligible buildings and can differ from live Overture tiles.

### v71 Kyrgyz border stations

Run `check_kgborder.py`, `check_kzborder.py` and `check_scope.py`. Use `make_kg_border.py` to rebuild the atlas with Segoe UI Bold and Microsoft YaHei Bold, then run `preview_kgborder.py` to inspect the signs. Increase the regional road cache version on layout changes.

`server/data/kg_crossings.json` stores latitude, longitude, neighbour, a local label and the source node ID. Coordinates come from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Use one pin per compound. Karamyk uses the mapped entrance gate beside [the control building](https://www.openstreetmap.org/way/237758443). Compare names with the [Kyrgyz border service](https://digitalborder.gps.gov.kg/ru/home/checkpoints). The generator resolves adjacent one-way roads and keeps nearby Kyrgyz and Kazakh facilities on opposite sides of the midpoint between their pins. For optional offline clearance checks, save the Overpass result of QUERY from `validate_kg_sites.py` to `.runtime/kgtestborder.json` and run the script. This replay uses flat ground and estimated widths where OSM omits them.

### v70 Kyrgyz landscape

Run `check_kgland.py`, `check_kzland.py`, `check_amland.py`, `check_azland.py` and `check_scope.py`. Both terrain callbacks in `server/earthd.py` and `server/blockworker.py` use the height grid already generated. Apply regional ground before mapped natural features, fields and roads. `prepare.py` upgrades existing and clean vegetation runtimes. Increment the kgland identity when changing vegetation. Apply the canopy pass before Kazakhstan can remove candidates so leaf codes and water masks stay aligned. The shared parcel helper in `kzland.py` retains its original Kazakhstan defaults.

The [Central Asian ecosystem profile](https://aarhus.kg/wp-content/uploads/2017/11/2_eng.pdf#page=7) informed the elevation bands. The [Jalal-Abad regional description](https://www.jalal-abadobl.gov.kg/en/tourism/places/arstanbap-walnut-forest) informed the mixed walnut and fruit woodland. The Arslanbob area and dry valley limits are approximate. Test points use © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) road geometry and [OpenTopoData SRTM](https://www.opentopodata.org/datasets/srtm/) sample heights. No new runtime network service is required.

### v69 Kyrgyz street furniture

Run `check_kgstreet.py`, `check_kzstreet.py`, `check_kghighways.py`, `check_bishkek.py`, `check_osh.py`, `check_issyk.py` and `check_scope.py`. Use `preview_kgstreet.py` for the near-mesh contact sheet. The street pass runs after the existing market, residential and highland modules. Keep the starting box count before those passes so a mapped building may still receive a vendor sign while a generated stall is skipped. Never drop a stock prop unless the replacement mesh attaches. The fascia only fits the default s_fuel_structure_06 slab and has no extra collision.

To rebuild `server/data/kg_street.bin`, save the public Overpass result for QUERY in `pack_kg_street.py` as `.runtime/kgstreet.json` and run the packer. The index uses © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) data under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Run `make_kg_street.py` with the existing Kazakhstan street texture available to rebuild the atlas. The pylon fuel labels and solid tint share cell 7. Invalidate the regional road cache on placement changes.

### v68 Kyrgyz signage

Run `check_kgroads.py --preview`, `check_kzroads.py`, `check_guides.py`, `check_roadside.py` and `check_kghighways.py`. Confirm that `.runtime/server/overture.py` contains `name_ky`. The Kyrgyz profile shares the Cyrillic plaque atlas and 16 traffic pictograms with Kazakhstan. Keep the existing atlas order when editing country sign codes. Only kilometer plates use highwaydetail in Kyrgyzstan because the mountain module already supplies the delineators.

To refresh the offline index, save the Overpass results for PREFIX plus each query in `pack_kg_guides.py` under `.runtime/kg<key>.json`. Run `prepare.py` and then the packer. The derived databases `kg_guides.bin`, `kg_paths.bin` and `kg_km.bin` use © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) data under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Review landmark labels and rerun the preview after refresh. Invalidate the regional guide and road caches when placement or data changes.

### v67 Kyrgyz mountain roads

Run `prepare.py` and `check_kghighways.py` for country scope, pass orientation, gallery clearance, native tunnels, shoulders, service sites and exported collision and LOD meshes. Run `preview_kghighways.py` to render the model sheet. Use `check_geroads.py`, `check_amroads.py`, `check_azinfra.py` and `check_kzhighways.py` after changing shared logic.

The offline index in `server/data/kg_highways.bin` is derived from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). To refresh it, save each Overpass query result from `pack_kg_highways.py` as `.runtime/<key>.json`. Run that script and then `make_kg_highways.py` together. Pass labels and atlas slots must agree. Keep the atlas below 61 pass labels, or expand the layout before adding more. Bump the road cache version on a data refresh.

### v66 road decals and roadside objects

Run `check_roadside.py`, `check_roaddetail.py`, `check_ukraine.py` and `check_scope.py`. The decal generator writes separate linear opacity maps. Keep the launcher file list and the material paths in sync. Check final lamp colliders after lamp localisation and before lens generation in `server/furniture.py`. Pass the buildings setting through both sign worker paths. Only suppress shared stock sign rules where the regional building layer supplies signs. Keep the original sign system dictionary immutable.

### v65 junction surfaces and manhole covers

Run `check_roadcontinuity.py` to verify the mesh fade coordinates and atlas transparency. The preparation step `pavementpatch.connect` runs after the v64 hooks for existing installations. In `regionalpavement.Tile.connect`, the through road takes precedence at side streets. Road class, width and a deterministic tie-break select the through texture at crossings. Keep these visual rules separate from the collision cuts in `roadrelief.py`. Rebuild the detail atlas with `make_roaddetail.py`.

### v64 junction paint and road continuity

Run `check_junctions.py` after preparing the private runtime. It checks the installed tile worker, all eight regions, signal crossings, inbound bars, service drives, asphalt and an excluded country. The tile worker in `server/blockworker.py` supplies local infrastructure evidence to `regionaljunctions.py`. Keep that integration in the source worker because preparation copies it over the base worker after the runtime patches. `junctionpatch.py` only patches native files. The road cache key in `server/roadrelief.py` must change when generated paint changes.

### v63 night windows

Run `make_windows.py` to bake the evening, late and early morning emissive maps and their manifest. Each grid cell follows the corresponding facade atlas. Localized sheets share the same masks. The launcher creates occupied variants with the original daytime maps and registers the light schedules through the packaged Lua extension. No changes to the original night controller are needed. The mesh writer assigns paired triangles together and skips collision meshes.

Run `check_windows.py` with the developer LuaJIT dependency `lupa` for mask, geometry and Lua cycle checks. Use `preview_windows.py` for an offline visual comparison.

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

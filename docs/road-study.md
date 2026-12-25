# Road markings and pavement in eight countries

**First priority** is to stop painting lane dividers on explicitly unmarked roads, then improve the spacing of dashes and the transitions between different surfaces. Keep white as the ordinary starting colour in these eight countries. Use local evidence for exceptions such as yellow double lines on selected streets in Almaty.

This is a research and implementation guide for the v54 project and BeamNG.Earth 1.11.5 beta. The examples are design proposals. This study leaves the live road generator and driving physics unchanged.

![Scaled comparison of current and proposed line spacing, with four illustrative paving materials](road-markings.svg)

## What a driver would notice

| Setting | Proposed result | Evidence to use |
| --- | --- | --- |
| Resurfaced through road | Dark asphalt with fine aggregate and crisp edges. A newer strip can run along one lane. | A recent resurfacing record or confirmed imagery. Good smoothness alone is insufficient to date a road. |
| Older urban asphalt | Faded grey aggregate, isolated dark utility cuts, manhole repairs and differently aged paint. | Road function, service density and surface quality. Keep wheel paths aligned with the actual lanes. |
| Repaired rural road | Long sealed seams, short patches and occasional shoulder repairs. Allow fresh paint on older asphalt. | Require an asphalt surface. Use the reported condition where available. |
| Concrete highway | Light grey slabs, transverse joints, long sealed seams and occasional darker repairs. | Match concrete sections individually. Exclude asphalt bridge decks and ramps where mapped differently. |
| Historic street | Rectangular stone setts, irregular cobbles and modular paving should look distinct. | Use the actual surface tag. Keep marked crossings and tram tracks where present. |
| Steppe, pasture or mountain access | Compacted wheel paths, looser edges and a thin middle strip on quiet tracks. | An unsealed surface, road class and surrounding land cover. A mountain road can be a paved trunk road. |

A practical first texture set would include fresh, weathered and repaired asphalt, two concrete finishes, setts, block paving, compacted gravel and earth. Use shared materials, rotate repair masks and vary paint wear independently. Keep visually deep potholes out of this pass because the terrain would still drive flat.

## What the generator does today

I tested the prepared 1.11.5 beta runtime with a straight 250 m, 8 m wide, two-way paved secondary road and two mapped lanes. For each country, `roads.extras` returned 14 white centre dashes out of town and 28 in town. The nominal patterns are 6 m of paint and 12 m of gap, or 3 m and 6 m in town. Setting `lane_markings=no` on the rural test left those same 14 dashes in place in all eight countries. This is a function-level test. It does not measure how many roads display the issue in game.

* `markings.style` gives all eight the same white fallback. `railtags.LANE_COLUMNS` already includes `lane_markings`. The normal lane plan and its fallback in `roads.extras` need to respect a negative tag together. Returning no plan alone can cause the fallback to redraw the paint.
* When the map explicitly rules out lane markings, suppress inferred centre and lane separators. Decide edge stripes, kerbs, stop bars and crossings independently. Preserve explicit controls and flag contradictory inputs for inspection. Check the short four-lane and no-passing cases because a double-line request can collapse into one white line in the current renderer.
* `roads._map_surface_value`, `roads.merged_surface` and `roadsurf` already interpret OSM, Overture and cached imagery. Preserve this ordering. A generic paved tag cannot resolve asphalt versus concrete. Verify nearby way and Overture segment boundaries before applying a change to a long merged segment.
* `roadwear.tile_chunks` already uses concrete joints, repairs, tyre polish and the mapped smoothness value. Its fallback varies by class and along the road. `roadwear.verges` already uses land cover. Reuse those passes and respect the player's Off, Basic and Full choices. Keep additional details batched into the road tile mesh.
* The runtime comes from the base archive. Put future overrides in the add-on source, leave generated `.runtime` files disposable and bump the relevant cache key when behaviour changes. Preserve dash phase on the original road before tile clipping.

## Field sample

[Download the 40 sample rows](road-samples.csv) · [Repeat the survey](study_roads.py)

The sample contains 8,635 OpenStreetMap ways in 32 local windows, 610 more on eight selected routes, and 5,971 crossing nodes within the local windows. These are **counts of mapped features**. A single street may be split into many ways and a divided crossing may have multiple nodes. These deliberately different windows cannot estimate national road quality or percentages of kilometres. The sample measures available OSM evidence. The game may receive different or fewer tags through its Overture joins and cached extracts.

| Local windows only | Ways | Surface tag | Recognised smoothness | Lane paint explicitly absent | Crossing nodes | Two-colour zebra tag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Russia | 1,069 | 925 | 206 | 14 | 663 | 10 |
| Belarus | 1,015 | 833 | 154 | 69 | 730 | 5 |
| Ukraine | 1,460 | 1,333 | 479 | 86 | 1,159 | 4 |
| Georgia | 1,313 | 1,134 | 393 | 340 | 834 | 0 |
| Armenia | 1,365 | 1,082 | 558 | 117 | 889 | 1 |
| Azerbaijan | 1,060 | 347 | 12 | 23 | 333 | 0 |
| Kazakhstan | 829 | 391 | 23 | 10 | 708 | 28 |
| Kyrgyzstan | 524 | 274 | 31 | 6 | 655 | 0 |

Across all 9,245 ways, 6,912 had a surface tag, 2,236 had a recognised [smoothness value](https://wiki.openstreetmap.org/wiki/Key:smoothness) and 909 explicitly described [lane markings](https://wiki.openstreetmap.org/wiki/Key:lane_markings). Of the 665 unmarked ways, 145 were tertiary or higher, where automatic dividers are especially worth checking. Many of the others are residential roads which the base code already often leaves unmarked. Missing tags mean unknown.

Only 118 ways had a recognised smoothness of bad or worse. Use smoothness to suggest wear severity. It represents ease of travel and cannot identify a pothole or its exact position. A well-maintained gravel road can be smooth. A sett street can be bumpy while intact.

Of 5,971 crossings, 749 explicitly reported no markings, 48 indicated a two-colour zebra and only [one node](https://www.openstreetmap.org/node/11010383073) specified the actual pair using `crossing:markings:colour`. Start with the explicit no-paint exclusions, then the type and colour if known. Where only a two-colour type is known, check that country's documented variants. Keep ordinary white zebras for conventional marked crossings without a stronger signal. Avoid adding paint to every pedestrian crossing node.

## Regional choices and test drives

### Russia

[ГОСТ Р 51256-2018, Appendix A](https://www.mos.ru/upload/documents/files/1106/GOSTR51256-2018TehnicheskiesredstvaorganizaciidorojnogodvijeniyaR_.pdf) specifies a 1 to 3 paint-to-gap ratio for ordinary line 1.5. At up to 60 km/h, examples are 1/3, 2/6 or 3/9 metres. Above 60 km/h the pair is 4/12. Line 1.6 reverses the emphasis before a solid boundary, with 3/1 or 6/2 at lower speeds and 9/3 above 60 km/h. Choose by confirmed posted speed and line function. Never substitute the warning pattern for the full road. The standard permits yellow on some lines and a yellow-filled zebra variant. [Russian road rules](https://www.consultant.ru/document/cons_doc_LAW_2709/8b4d779e30a40c4f48df8edd7c7d2e1a12e91d77/) distinguish yellow stopping and parking restrictions from orange temporary guidance.

Try the M-11 near Zavidovo, where all 32 selected ways reported asphalt. Contrast it with Vladivostok's [Sukhanov ring](https://www.openstreetmap.org/way/178089508) using explicit lane tags. In the Khandyga sample, the four unpaved ways were tracks. The main R-504 ways lacked a surface tag. Avoid treating all of Yakutia as gravel.

### Belarus

[Appendix 3](https://propdd.by/theory/prilozhenie-3) distinguishes white permanent markings, specific yellow markings, yellow elements in crossing 1.14.2 and yellow temporary guidance. Verify temporary activity before adding construction paint. Test white stripes over light concrete west of Minsk, where all 82 selected M14 ways were tagged concrete. Compare with Brest, where 245 of 249 sampled ways were asphalt. Keep concrete seams distinct from black crack repairs.

### Ukraine

[Section 34](https://pdr.infotech.gov.ua/theory/rules/34) specifies red and white for designated crossings, blue for 1.33 and yellow for temporary guidance and several controls. [Crossing 1.14.2](https://pdr.infotech.gov.ua/theory/road-markings/1.14.2) is associated with higher pedestrian risk. Use special treatments only with site evidence. Central Lviv had 308 sett ways and 70 paving-stone ways in 596. Reproduce the transition to patched asphalt at the ends of stone streets. Around Yaremche, 16 of the 17 gravel ways were residential. The M-06 sample west of Kyiv had 279 asphalt ways with good smoothness. Avoid blanket damage effects.

### Georgia

[Georgia's 2026 amendment](https://www.matsne.gov.ge/ka/document/download/6814224/0/ge/pdf#page=2) identifies the ordinary white treatment, yellow exceptions 1.4, 1.10 and 1.17, and red hydrant marking 1.28. A hydrant alone cannot establish that a marking was installed. Tbilisi had 213 explicit unmarked ways. Batumi had 109 sett ways and 11 concrete-plate ways. Mestia had 69 gravel ways, including 61 residential. On the S1 near Gori, 72 ways were concrete, 44 asphalt and one unknown. This is a good route for testing changes between materials on the same highway.

### Armenia

[Armenian traffic rules, horizontal markings](https://www.arlis.am/hy/acts/212587) allow specific yellow markings and orange temporary guidance. Separate municipal parking from the centreline system. [Yerevan's announced parking scheme](https://arka.am/en/news/society/yerevan_introduces_new_color_coded_parking_zones/) describes red Zone A and blue Zone B bays. Verify current painted bays before applying those colours. In Yerevan, 447 of the 455 ways with recognised smoothness were good or excellent. In Dilijan 19 of 79 were bad or worse. Test cleaner arterial asphalt, repaired village pavement and earth tracks by road class. On the M4 near Sevan all 57 selected ways were asphalt.

### Azerbaijan

[Article 69](https://frameworks.e-qanun.az/3/f_3423.html) lists white horizontal markings with specific yellow exceptions. A strong site-specific example is the [yellow keep-clear grid at approaches to 20 Yanvar in Baku](https://az.trend.az/azerbaijan/society/4112873.html). Fit it to the documented junction areas and leave other roundabouts alone. Baku had 331 asphalt and 14 sett ways. The Quba, Lankaran and Şəki windows lacked surface tags. On M3 by Salyan only 2 of 18 ways specified a surface. Where evidence is sparse, preserve the base surface decision and vary the shoulder with land cover.

### Kazakhstan

[Kazakhstan's traffic rules](https://law.gov.kz/api/documents/183572/rus/download/pdf#page=129) allow white and yellow and specify a long-dash approach marking. [Almaty reporting with photographs and city comment](https://tengrinews.kz/autoroads/jltaya-dvoynaya-sploshnaya-poyavilas-na-dvuh-ulitsah-almatyi-599877/amp/) documents yellow double centre lines on Zharokov between Al-Farabi and Tole Bi and on Serkebayev Avenue. Test the bounded Zharokov segment first. Preserve white lines separating same-direction lanes. Never assign the exception to the entire city. On KAZ06 east of Almaty, six selected motorway ways were concrete and four asphalt. On the steppe use pale dust on exposed shoulders where appropriate and keep long stretches visually consistent.

### Kyrgyzstan

[The Kyrgyz traffic police](https://guobdd.kg/trafficregulationsitem/26) specify white markings with yellow exceptions 1.4, 1.10 and 1.17, and a three-to-one warning dash before certain solid lines. Use mapped bus stops and verified stop bays to place yellow details. The Issyk-Kul south shore sample on ЭМ-10 had 15 asphalt ways, four with intermediate smoothness. Compare patched asphalt with the [compacted feeder road М-048](https://www.openstreetmap.org/way/27426599) visible in the same search window. In Karakol, only 55 of 114 sampled ways specified a surface. Model exposed gravel edges where roads have room and keep the aryk openings clear. Do not remove paint just because a road climbs.

## Default workflow for the next country

1. **Record the evidence.** Add the ISO code, legal sources, date, ordinary centre and lane styles, direction of traffic, dash and gap by function and speed, edge treatments, stop lines, special crossings, bus stops and temporary markings. Leave unsupported fields unset. Do not copy the nearest country's exceptional colours.
2. **Sample multiple settings.** Include a city centre, a second region, a smaller town, a contrasting rural or mountain area and a main road. Separate missing data from explicit negatives. Inspect real imagery before making a street-specific override.
3. **Resolve the actual road first.** Use the mapped surface, lane count, direction, width, edge, change and overtaking tags. Distinguish an undivided road from separated carriageways. Check the location along the road, especially across borders. When the city rule matches a street, constrain it by geometry, direction and distance along the road.
4. **Vary appearance without inventing restrictions.** First choose the surface. Then choose its wear, shoulder treatment and paint freshness independently. Keep wear stable from one visit to the next and across tile boundaries. Use climate, slope and vegetation for subtle shoulder colours. Require positive evidence for extreme distress, special paint or a change of surface type.
5. **Test on actual routes.** Check a negative-marking example, a difficult junction, a bridge or tunnel, a divided motorway, one long road crossing multiple tiles and a border. Compare low and high detail, day and night, old and rebuilt caches, mesh counts and driveability. Confirm that unsupported countries retain base behaviour.

### Repeating the sample

The CSV includes coordinates, search radii, route filters and UTC snapshots. Source © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0, via [Overpass](https://overpass-api.de/). The extract was taken on 25 December 2026 UTC. Counts are by OSM way or node, with no duplicate IDs within each feature type. The local samples use 1.1 km radii except the rural window north of Minsk at 3.4 km. Corridor queries use a 14 km radius and retain only the stated exact route reference. Selected surface columns omit uncommon values. Blank crossing counts mean the corridor had no crossing query. The М-048 comparison uses the broader query before the ref filter.

Run `python docs/study_roads.py --queries` to print the grouped queries with filenames. Save each response as JSON in a separate research directory and run `python docs/study_roads.py DIRECTORY` to print a new CSV. New snapshots may differ. The tool only reads local exports. Add new locations to `PLACES` for future countries.

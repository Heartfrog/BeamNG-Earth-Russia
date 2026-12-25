# Road paint review • v56

The eight countries use similar families of road markings. Their colours, symbols and placement differ. This page describes what the add-on draws on ground roads. It is a scenery guide, not a guide for drivers.

![Test tile, yellow bus stop marking and paint details](road-paint.png)

## What the map can confirm

A parking lane is different from a row of painted spaces. A cycle track that crosses a street is different from a cycle lane on that street. A bus stop point identifies a service location but rarely specifies the paint. A turn-lane tag describes movements and does not guarantee an actual painted arrow. The renderer uses mapped features as placement evidence. The shapes and precise positions remain approximations.

| Country and reference | Parking | On-road cycling | Pedestrian crossings | Arrows and stop paint |
| --- | --- | --- | --- | --- |
| [Russia, Appendix 2](https://www.consultant.ru/document/cons_doc_LAW_2709/8b4d779e30a40c4f48df8edd7c7d2e1a12e91d77/) | Skip paid zones, which can use blue 1.7 | White symbol, 1.23.3 | White, with yellow infill at mapped two-colour sites, consistent with [GOST R 51256](https://www.mos.ru/upload/documents/files/1106/GOSTR51256-2018TehnicheskiesredstvaorganizaciidorojnogodvijeniyaR_.pdf) | 1.18 arrows. Yellow 1.17.1 covers route-service stops and taxi ranks. Tram 1.17.2 is separate. |
| [Belarus, Appendix 3](https://allsmile.by/pdd/prilozhenie-3/) | Ordinary white bays, omit restricted spaces | White bicycle symbol inspired by 1.29 on the cycling facility | Yellow elements in [1.14.2](https://propdd.by/theory/prilozhenie-3) | 1.18 series. Yellow 1.17.1, separate tram marking. |
| [Ukraine, horizontal markings](https://pdr.infotech.gov.ua/theory/road-markings/1) | Skip conditional spaces with blue 1.33 | White 1.36 symbol and wider 1.2 separator | Red and white at mapped special sites under [section 34](https://pdr.infotech.gov.ua/theory/rules/34) | 1.18 arrows. 1.17.1 bus, 1.17.2 tram and 1.17.3 taxi are distinct. |
| [Georgia, technical regulation](https://www.matsne.gov.ge/ka/document/view/6057321) | Ordinary parallel spaces only | Separator only. [Tbilisi examples](https://sputnik-georgia.ru/20170921/novaya-jizn-ulici-pekina-sovremenniy-tbilisi-237423666.html) include both roadside and sidewalk routes | White | 1.18 arrows. Yellow 1.17, see [colour amendment](https://www.matsne.gov.ge/ka/document/download/6814224/0/ge/pdf#page=2). |
| [Armenia, government rules](https://www.arlis.am/hy/acts/212587) | Require explicit free parking near Yerevan due to [municipal paid markings](https://www.yerevan.am/en/news/a-new-procedure-of-organization-of-paid-car-parking-will-be-operated-in-the-capital-since-july-1/) | Separator only. A 1.15 crossing alone never creates a lane | White | 1.18 arrows. Yellow 1.17. |
| [Azerbaijan, Article 69](https://www.ehm.az/qanun/yol-hereketi-haqqinda/69) | Ordinary 1.1 boundaries | Separator only. [Green conflict areas in Baku](https://en.apa.az/social/green-bike-lanes-on-baku-streets-seek-to-improve-cyclist-safety-420317) do not justify green panels along every road | White | 1.18 arrows. Yellow 1.17. |
| [Kazakhstan, Appendix 2](https://old.adilet.zan.kz/rus/docs/V2300033003) | Ordinary 1.1 boundaries | White stencil on mapped lanes, informed by [Almaty](https://www.gov.kz/memleket/entities/almaty/press/news/details/661613?lang=ru) | White and [documented yellow and white](https://www.gov.kz/org/mvd-vko/press/news/details/838656) | 1.18 arrows. Yellow 1.17. |
| [Kyrgyzstan, traffic police](https://guobdd.kg/trafficregulationsitem/26) | Ordinary parallel bays only | Separator only. [Bishkek](https://24.kg/obschestvo/378776_vbishkeke_velodorojki_nachali_otdelyat_otproezjey_chasti/) illustrates why a sidewalk path should stay off the road | White | 1.18 arrows. Yellow 1.17. |

## Placement limits

* White curbside bays need parallel parking evidence, width and an eligible stock parking space. Suppress known payment, access or time restrictions and explicit negative markings. Missing payment information can still hide local exceptions. Yerevan uses a conservative 15 km radius, not an exact municipal zone boundary.
* Cycle lanes need a lane or opposite-lane tag and a spare strip beside the driving lanes. Tracks, shared bus lanes and bicycle crossings alone do not qualify. No country gets random green panels. The stencil and arrow shapes are shared low-detail art, not full national drawing templates.
* The two-colour treatment requires a mapped crossing record. The generator infers the local pair from a generic bicolour tag where supported. Plain white remains the fallback. It does not infer pedestrian risk, school zones or traffic signal timing.
* Only simple mapped left, straight and right movements and combinations are drawn. Omit unsupported U-turn, merge and diagonal combinations. Stock junctions, lot stripes, bus terminal meshes, bridge and tunnel systems are outside this pass.
* The yellow zigzag uses an approximately 18 m long strip beside an eligible urban bus stop. The source is BeamNG.Earth's infrastructure layer. The generator checks road side, width, curvature, nearby roads, entrances and paint. It skips explicit off-road bus bays, shelters without a stop, tram stops, ambiguous locations and separate taxi ranks. It removes conflicting curbside parking from accepted strips. The extent and presence of paint are inferred.

## Offline sample

The [offline database](../server/data/roadpaint.bin) contains selected tags from 20 urban samples of radius 3.5 km. These are counts of OSM ways or nodes, not distinct lanes or national coverage. Ways often split at intersections. The counts precede geometry, fee, side and orientation checks.

| Country | Ways with lane or opposite-lane cycle tags | Ways with parking lane or parallel tags | Two-colour crossing records | Explicitly unmarked crossing records |
| --- | ---: | ---: | ---: | ---: |
| Russia | 429 | 1,193 | 166 | 507 |
| Belarus | 7 | 44 | 27 | 376 |
| Ukraine | 570 | 207 | 19 | 744 |
| Georgia | 58 | 167 | 0 | 621 |
| Armenia | 1 | 282 | 4 | 566 |
| Azerbaijan | 96 | 34 | 0 | 12 |
| Kazakhstan | 113 | 49 | 35 | 171 |
| Kyrgyzstan | 5 | 7 | 0 | 12 |

The four Armenian bicolour records lack a verified colour pairing, so they cannot trigger a coloured crossing. One [Almaty crossing](https://www.openstreetmap.org/node/11010383073) explicitly records white and yellow. Supplementary road tags depend on matching the OSM source way and its orientation. Outside the sample, base turn-lane data and the infrastructure pass can still operate.

Map data [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [pack_roadpaint.py](../pack_roadpaint.py) for extraction queries and [check_roadpaint.py](../check_roadpaint.py) for reproducible road mesh and exclusion tests.

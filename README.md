# 3D-Modelle: Busse, Autos, Züge, Trams, Spielgeräte, Brunnen und der Kölner Dom

> ### 🏙️ Diese Modelle fahren und stehen in den 3D-Stadtwelten von **[3dcity.live](https://3dcity.live)**
> Schau sie dir dort in Bewegung an: **https://3dcity.live**

**[Galerie mit 3D-Ansicht und Download](https://mvb78.github.io/3dcity-assets/)**

Freie, leichte 3D-Modelle im Format glTF (`.glb`), selbst gebaut (Blender, die Kölner Wahrzeichen als Code), ohne Fotos, Scans, Texturen oder fremde Modelle.
Du darfst sie in eigenen Projekten verwenden, auch kommerziell. Bitte nenne Michael van Bonn und [3dcity.live](https://3dcity.live) als Quelle ([Lizenz](#lizenz)).

*Free, lightweight, self-built 3D models (glTF) of buses, cars, trains, trams, playground equipment, fountains, pedal boats and Cologne Cathedral. Models CC BY 4.0 (pedal boats CC0), scripts MIT. Used in the 3D city worlds of [3dcity.live](https://3dcity.live).*

Für Programme und KI-Assistenten: [`llms.txt`](llms.txt) und [`models.json`](models.json).

## Verwenden

Lade die gewünschte `.glb` aus [`models/`](models/) herunter und importiere sie, zum Beispiel in Blender, three.js, Godot oder Unity.

- Die meisten Modelle gibt es schlank (`name.glb`) und fein (`name-max.glb`), die Bilder zeigen die feine Fassung. Die Kölner Wahrzeichen haben eine Datei.
- Maße in Metern, Y zeigt nach oben. Fahrzeuge und Züge blicken nach +X, Brunnen nach +Z.
- Keine Texturen und keine UVs. Farben ändert man über die Materialnamen (zum Beispiel `paint`).
- Die Teile heißen `rolle-material`, zum Beispiel `glass-glass` oder `lit-lamp`.
- Die Fahrzeuge und Züge sind markenlose Formen ohne Logos. Die Brunnen sind freie Nachbildungen, keine maßgetreuen Kopien.

## Busse

Dateien: [`models/buses/`](models/buses/), Skript: [`scripts/build_bus.py`](scripts/build_bus.py)

### Solobus, 12 m

![Solobus, 12 m](img/solo-bus.jpg)

Niederflur-Stadtbus mit zwei Türen auf der Bordsteinseite, Dachaufbauten, Spiegeln und Liniendisplay. Lack und Zierstreifen lassen sich frei einfärben.

[`solo-bus.glb`](models/buses/solo-bus.glb) (5.237 Dreiecke) · [`solo-bus-max.glb`](models/buses/solo-bus-max.glb) (29.441)

### Gelenkbus, 18 m

![Gelenkbus, 18 m](img/articulated-bus.jpg)

Wie der Solobus, mit Faltenbalg, drei Achsen und drei Türen.

[`articulated-bus.glb`](models/buses/articulated-bus.glb) (7.654 Dreiecke) · [`articulated-bus-max.glb`](models/buses/articulated-bus-max.glb) (42.690)

## Straßenbahn

Dateien: [`models/trains/`](models/trains/), Skript: [`scripts/build_trains.py`](scripts/build_trains.py)

### Straßenbahn, dreiteilig

![Straßenbahn, dreiteilig](img/tram.jpg)

Ein Zug aus zwei Endwagen und einem Mittelwagen mit Stromabnehmer. Niederflur, Doppeltüren auf beiden Seiten, Farben frei wählbar.

### Endwagen

![Endwagen](img/tram-cab.jpg)

Gerundete Fahrerkabine mit großer Frontscheibe, Display, Scheinwerfern, Rücklichtern und Wischer.

[`tram-cab.glb`](models/trains/tram-cab.glb) (1.804 Dreiecke) · [`tram-cab-max.glb`](models/trains/tram-cab-max.glb) (9.028)

### Mittelwagen

![Mittelwagen](img/tram-mid.jpg)

Mit Faltenbälgen an beiden Enden, Klimageräten und Stromabnehmer.

[`tram-mid.glb`](models/trains/tram-mid.glb) (1.820 Dreiecke) · [`tram-mid-max.glb`](models/trains/tram-mid-max.glb) (8.304)

## Züge

Dateien: [`models/trains/`](models/trains/), Skript: [`scripts/build_trains.py`](scripts/build_trains.py)

### Elektrotriebzug

![Elektrotriebzug](img/emu.jpg)

Regional- und Fernzug aus zwei Steuerwagen und Mittelwagen. Mittelwagen lassen sich beliebig oft einfügen, die Farben sind frei wählbar.

### Steuerwagen

![Steuerwagen](img/emu-cab.jpg)

Schräge Nase mit Führerstand, Zugzielanzeige, Kupplung, Drehgestellen und Unterflurkästen.

[`emu-cab.glb`](models/trains/emu-cab.glb) (4.096 Dreiecke) · [`emu-cab-max.glb`](models/trains/emu-cab-max.glb) (26.308)

### Mittelwagen

![Mittelwagen](img/emu-mid.jpg)

Durchgehendes Fensterband, zwei Doppeltüren je Seite und Wagenübergänge.

[`emu-mid.glb`](models/trains/emu-mid.glb) (3.264 Dreiecke) · [`emu-mid-max.glb`](models/trains/emu-mid-max.glb) (24.224)

### Doppelstockzug

![Doppelstockzug](img/deck.jpg)

Zwei Fensterreihen und Niederflur zwischen den Drehgestellen, aus zwei Steuerwagen und Mittelwagen.

### Doppelstock-Steuerwagen

![Doppelstock-Steuerwagen](img/deck-cab.jpg)

Doppelstöckiger Wagen mit Führerstand, Zugzielanzeige und Stromabnehmer.

[`deck-cab.glb`](models/trains/deck-cab.glb) (5.944 Dreiecke) · [`deck-cab-max.glb`](models/trains/deck-cab-max.glb) (25.052)

### Doppelstock-Mittelwagen

![Doppelstock-Mittelwagen](img/deck-mid.jpg)

Zwei durchgehende Fensterbänder, Türen tief am Bahnsteig und Wagenübergänge.

[`deck-mid.glb`](models/trains/deck-mid.glb) (5.568 Dreiecke) · [`deck-mid-max.glb`](models/trains/deck-mid-max.glb) (23.404)

### Güterzuglok

![Güterzuglok](img/loco.jpg)

Vierachsige Ellok mit zwei Führerständen, Lüftungsgittern, Puffern und zwei Stromabnehmern.

[`loco.glb`](models/trains/loco.glb) (3.956 Dreiecke) · [`loco-max.glb`](models/trains/loco-max.glb) (24.972)

### Containerwagen

![Containerwagen](img/wagon.jpg)

Tragwagen mit 40-Fuß-Container. Der Container ist ein eigenes Teil und lässt sich einzeln einfärben.

[`wagon.glb`](models/trains/wagon.glb) (1.784 Dreiecke) · [`wagon-max.glb`](models/trains/wagon-max.glb) (23.512)

### Kesselwagen

![Kesselwagen](img/tank.jpg)

Vierachsiger Kesselwagen mit Dom, Leitern und Gefahrgutband.

[`tank.glb`](models/trains/tank.glb) (1.880 Dreiecke) · [`tank-max.glb`](models/trains/tank-max.glb) (15.840)

## Autos, Transporter und Lkw

Dateien: [`models/vehicles/`](models/vehicles/), Skript: [`scripts/build_cars.py`](scripts/build_cars.py)

### Limousine

![Limousine](img/sedan.jpg)

Viertürige Limousine mit Stufenheck.

[`sedan.glb`](models/vehicles/sedan.glb) (2.074 Dreiecke) · [`sedan-max.glb`](models/vehicles/sedan-max.glb) (20.060)

### Sportlimousine

![Sportlimousine](img/sedan-sports.jpg)

Flachere und längere Limousine.

[`sedan-sports.glb`](models/vehicles/sedan-sports.glb) (2.118 Dreiecke) · [`sedan-sports-max.glb`](models/vehicles/sedan-sports-max.glb) (20.204)

### Coupé

![Coupé](img/coupe.jpg)

Zweitüriges Coupé mit niedrigem Dach.

[`coupe.glb`](models/vehicles/coupe.glb) (2.072 Dreiecke) · [`coupe-max.glb`](models/vehicles/coupe-max.glb) (19.758)

### Kleinwagen

![Kleinwagen](img/compact.jpg)

Kurzer Fünftürer mit Steilheck.

[`compact.glb`](models/vehicles/compact.glb) (1.992 Dreiecke) · [`compact-max.glb`](models/vehicles/compact-max.glb) (19.700)

### Sportlicher Kompaktwagen

![Sportlicher Kompaktwagen](img/hatchback-sports.jpg)

Kompaktwagen mit Schrägheck und flacher Front.

[`hatchback-sports.glb`](models/vehicles/hatchback-sports.glb) (2.032 Dreiecke) · [`hatchback-sports-max.glb`](models/vehicles/hatchback-sports-max.glb) (19.990)

### Kombi

![Kombi](img/estate.jpg)

Langes Dach und großer Laderaum.

[`estate.glb`](models/vehicles/estate.glb) (2.152 Dreiecke) · [`estate-max.glb`](models/vehicles/estate-max.glb) (21.392)

### SUV

![SUV](img/suv.jpg)

Höherer Aufbau mit mehr Bodenfreiheit.

[`suv.glb`](models/vehicles/suv.glb) (2.116 Dreiecke) · [`suv-max.glb`](models/vehicles/suv-max.glb) (21.458)

### Großer SUV

![Großer SUV](img/suv-luxury.jpg)

Längere und breitere SUV-Variante.

[`suv-luxury.glb`](models/vehicles/suv-luxury.glb) (2.143 Dreiecke) · [`suv-luxury-max.glb`](models/vehicles/suv-luxury-max.glb) (21.496)

### Van für Familien

![Van für Familien](img/mpv.jpg)

Hoher Fünftürer mit kurzer Motorhaube.

[`mpv.glb`](models/vehicles/mpv.glb) (2.254 Dreiecke) · [`mpv-max.glb`](models/vehicles/mpv-max.glb) (20.644)

### Transporter

![Transporter](img/van.jpg)

Geschlossener Kastenwagen.

[`van.glb`](models/vehicles/van.glb) (2.072 Dreiecke) · [`van-max.glb`](models/vehicles/van-max.glb) (19.902)

### Lieferwagen

![Lieferwagen](img/delivery.jpg)

Langer Kastenwagen für die Zustellung.

[`delivery.glb`](models/vehicles/delivery.glb) (2.080 Dreiecke) · [`delivery-max.glb`](models/vehicles/delivery-max.glb) (19.356)

### Taxi

![Taxi](img/taxi.jpg)

Limousine mit Dachschild.

[`taxi.glb`](models/vehicles/taxi.glb) (2.098 Dreiecke) · [`taxi-max.glb`](models/vehicles/taxi-max.glb) (20.436)

### Polizeiwagen

![Polizeiwagen](img/police.jpg)

Streifenwagen mit Lichtbalken, ohne Wappen oder Schriftzüge.

[`police.glb`](models/vehicles/police.glb) (2.348 Dreiecke) · [`police-max.glb`](models/vehicles/police-max.glb) (22.376)

### Rettungswagen

![Rettungswagen](img/ambulance.jpg)

Hoher Kastenwagen mit Streifen und Blaulicht.

[`ambulance.glb`](models/vehicles/ambulance.glb) (2.468 Dreiecke) · [`ambulance-max.glb`](models/vehicles/ambulance-max.glb) (21.008)

### Lkw

![Lkw](img/truck.jpg)

Verteiler-Lkw mit Fahrerhaus und Kofferaufbau.

[`truck.glb`](models/vehicles/truck.glb) (2.080 Dreiecke) · [`truck-max.glb`](models/vehicles/truck-max.glb) (19.356)

### Müllwagen

![Müllwagen](img/garbage-truck.jpg)

Drei Achsen, Presscontainer und Schüttung am Heck, in Orange.

[`garbage-truck.glb`](models/vehicles/garbage-truck.glb) (3.032 Dreiecke) · [`garbage-truck-max.glb`](models/vehicles/garbage-truck-max.glb) (21.628)

## Spielplatz

Dateien: [`models/playground/`](models/playground/), Skript: [`scripts/build_playground.py`](scripts/build_playground.py). Die Farben liegen als Vertexfarben im Modell, die Vorderseite zeigt nach +Z.

### Spielturm mit Rutsche

![Spielturm mit Rutsche](img/playground-slide.jpg)

Holzturm mit Satteldach, Sprossenleiter und gebogener Rutsche.

[`playground-slide.glb`](models/playground/playground-slide.glb) (604 Dreiecke) · [`playground-slide-max.glb`](models/playground/playground-slide-max.glb) (1.224)

### Doppelschaukel

![Doppelschaukel](img/playground-swing.jpg)

Zwei Bretter an Ketten in einem Holzgestell.

[`playground-swing.glb`](models/playground/playground-swing.glb) (384 Dreiecke) · [`playground-swing-max.glb`](models/playground/playground-swing-max.glb) (1.660)

### Nestschaukel

![Nestschaukel](img/playground-basketswing.jpg)

Geflochtenes Rundnest an Seilen in einem Holzgestell.

[`playground-basketswing.glb`](models/playground/playground-basketswing.glb) (288 Dreiecke) · [`playground-basketswing-max.glb`](models/playground/playground-basketswing-max.glb) (940)

### Kletterpyramide

![Kletterpyramide](img/playground-climb.jpg)

Seilnetz an einem Stahlmast.

[`playground-climb.glb`](models/playground/playground-climb.glb) (244 Dreiecke) · [`playground-climb-max.glb`](models/playground/playground-climb-max.glb) (1.128)

### Wippe

![Wippe](img/playground-seesaw.jpg)

Rundholzbalken mit Sitzen, Haltegriffen und Gummipuffern.

[`playground-seesaw.glb`](models/playground/playground-seesaw.glb) (304 Dreiecke) · [`playground-seesaw-max.glb`](models/playground/playground-seesaw-max.glb) (592)

### Federpferd

![Federpferd](img/playground-springy.jpg)

Wipptier auf einer Spiralfeder.

[`playground-springy.glb`](models/playground/playground-springy.glb) (468 Dreiecke) · [`playground-springy-max.glb`](models/playground/playground-springy-max.glb) (1.374)

### Drehkarussell

![Drehkarussell](img/playground-roundabout.jpg)

Holzboden, Haltestangen und Mittelrad.

[`playground-roundabout.glb`](models/playground/playground-roundabout.glb) (444 Dreiecke) · [`playground-roundabout-max.glb`](models/playground/playground-roundabout-max.glb) (1.072)

### Spielhaus

![Spielhaus](img/playground-playhouse.jpg)

Bretterhaus mit Tür, Fenstern, Bank und Satteldach.

[`playground-playhouse.glb`](models/playground/playground-playhouse.glb) (308 Dreiecke) · [`playground-playhouse-max.glb`](models/playground/playground-playhouse-max.glb) (664)

### Sandkasten

![Sandkasten](img/playground-sandpit.jpg)

Rundholzrahmen mit Sitzecken, Sandhaufen, Eimer und Schaufel.

[`playground-sandpit.glb`](models/playground/playground-sandpit.glb) (268 Dreiecke) · [`playground-sandpit-max.glb`](models/playground/playground-sandpit-max.glb) (448)

### Balancierstrecke

![Balancierstrecke](img/playground-balance.jpg)

Rundholzbalken mit Stufenpfosten.

[`playground-balance.glb`](models/playground/playground-balance.glb) (234 Dreiecke) · [`playground-balance-max.glb`](models/playground/playground-balance-max.glb) (484)

### Seilbahn

![Seilbahn](img/playground-zipwire.jpg)

16 m Drahtseil zwischen zwei Holzböcken mit Sitzteller.

[`playground-zipwire.glb`](models/playground/playground-zipwire.glb) (174 Dreiecke) · [`playground-zipwire-max.glb`](models/playground/playground-zipwire-max.glb) (314)

### Bodentrampolin

![Bodentrampolin](img/playground-trampoline.jpg)

Ebenerdiges Sprungtuch mit Randpolster.

[`playground-trampoline.glb`](models/playground/playground-trampoline.glb) (200 Dreiecke) · [`playground-trampoline-max.glb`](models/playground/playground-trampoline-max.glb) (600)

## Brunnen

Dateien: [`models/fountains/`](models/fountains/), Skript: [`scripts/build_fountains.py`](scripts/build_fountains.py)

### Brander Stier, Aachen

![Brander Stier, Aachen](img/stier.jpg)

Stehender Stier mit erhobenem Kopf auf einer flachen Steinplatte. Eigener Entwurf, keine Nachbildung des Originals (Urheberrecht).

[`stier.glb`](models/fountains/stier.glb) (2.724 Dreiecke) · [`stier-max.glb`](models/fountains/stier-max.glb) (30.376)

### Bauersfrau und Teufel, Aachen

![Bauersfrau und Teufel, Aachen](img/teufel.jpg)

Die Lousbergsage: Der Teufel, gebeugt unter seinem Sandsack, trifft die Bauersfrau mit dem Korb voll durchgelaufener Schuhe. Eigener Entwurf, keine Nachbildung des Originals (Urheberrecht).

[`teufel.glb`](models/fountains/teufel.glb) (4.200 Dreiecke) · [`teufel-max.glb`](models/fountains/teufel-max.glb) (45.328)

### Seepferdchenbrunnen, Aachen

![Seepferdchenbrunnen, Aachen](img/seepferdchen.jpg)

Rundes Becken aus dunklem Stein, vier Seepferdchen um eine Säule mit Schalenaufsatz. Eigener Entwurf, keine Nachbildung des Originals (Urheberrecht).

[`seepferdchen.glb`](models/fountains/seepferdchen.glb) (4.570 Dreiecke) · [`seepferdchen-max.glb`](models/fountains/seepferdchen-max.glb) (43.268)

### Karlsbrunnen, Aachen

![Karlsbrunnen, Aachen](img/karlsbrunnen.jpg)

Achteckiges Steinbecken, Bronzeschale auf einem Schaft, darauf die Kaiserfigur mit Krone, Reichsapfel und Zepter. Vier wasserspeiende Fische.

[`karlsbrunnen.glb`](models/fountains/karlsbrunnen.glb) (7.674 Dreiecke) · [`karlsbrunnen-max.glb`](models/fountains/karlsbrunnen-max.glb) (93.228)

### Tritonenbrunnen, Düsseldorf

![Tritonenbrunnen, Düsseldorf](img/tritonenbrunnen.jpg)

Balustrade mit Vasen, langes Becken, ein Triton mit Lanze über einem großen Fisch und zwei Putten mit Muscheln.

[`tritonenbrunnen.glb`](models/fountains/tritonenbrunnen.glb) (8.416 Dreiecke) · [`tritonenbrunnen-max.glb`](models/fountains/tritonenbrunnen-max.glb) (97.646)

Kölner Modelle: Dateien in [`models/koeln/`](models/koeln/). Eigene Modellierung als Code in der [3dcity-engine](https://github.com/mvb78/3dcity-engine/blob/main/web/src/monuments/koeln.ts) und [koelnChurches.ts](https://github.com/mvb78/3dcity-engine/blob/main/web/src/monuments/koelnChurches.ts), ohne Fotos, Scans oder fremde Modelle. Grundrisse nach dem LoD2-Gebäudemodell von Geobasis NRW ([dl-de/zero-2-0](https://www.govdata.de/dl-de/zero-2-0)). Maße: Meter, Y oben, -Z zeigt nach Norden. Je Modell eine Datei.

### Heinzelmännchenbrunnen, Köln

![Heinzelmännchenbrunnen, Köln](img/heinzelmaennchenbrunnen.jpg)

Reliefwand mit kleinen Figuren, darüber die Schneidersfrau mit Laterne. Stark vereinfachte Nachbildung des Brunnens von 1899.

[`heinzelmaennchenbrunnen.glb`](models/koeln/heinzelmaennchenbrunnen.glb) (1.613 Dreiecke)

### Jan-von-Werth-Brunnen, Köln

![Jan-von-Werth-Brunnen, Köln](img/jan-von-werth-brunnen.jpg)

Achteckiges Becken, Pfeiler mit dem Reitergeneral obenauf und zwei Figuren am Fuß. Stark vereinfachte Nachbildung des Brunnens von 1884.

[`jan-von-werth-brunnen.glb`](models/koeln/jan-von-werth-brunnen.glb) (580 Dreiecke)

## Boote

Dateien: [`models/boats/`](models/boats/), Skript: [`scripts/build_pedal_boats.py`](scripts/build_pedal_boats.py). Modelle und Bilder der Boote stehen unter [CC0 1.0](models/boats/LICENSE).

### Schwanentretboot

![Schwanentretboot](img/swan-boat.jpg)

Geformte Fiberglas-Schale mit dunkler Scheuerleiste, versenktem Cockpit, zwei Sitzen und dickem S-Hals mit schwarzer Gesichtsmaske. CC0 1.0.

[`swan-boat.glb`](models/boats/swan-boat.glb) (4.752 Dreiecke) · [`swan-boat-max.glb`](models/boats/swan-boat-max.glb) (39.932)

### Drachentretboot

![Drachentretboot](img/dragon-boat.jpg)

Langer Hals mit offenem Maul und Hörnern, Rückenzacken und kleine Flügel am Heck. CC0 1.0.

[`dragon-boat.glb`](models/boats/dragon-boat.glb) (5.756 Dreiecke) · [`dragon-boat-max.glb`](models/boats/dragon-boat-max.glb) (43.048)

### Klassisches Tretboot

![Klassisches Tretboot](img/classic-boat.jpg)

Weißer Rumpf, gelbe Schale mit zwei hohen Sitzen und blauer Haube über dem Schaufelrad. CC0 1.0.

[`classic-boat.glb`](models/boats/classic-boat.glb) (3.332 Dreiecke) · [`classic-boat-max.glb`](models/boats/classic-boat-max.glb) (27.270)

### Sportboot-Tretboot

![Sportboot-Tretboot](img/runabout-boat.jpg)

Motorboot-Form mit spitzem Bug, rotem Rumpf, Lenkrad, Haltebügel, zwei Vordersitzen und Rückbank. CC0 1.0.

[`runabout-boat.glb`](models/boats/runabout-boat.glb) (3.722 Dreiecke) · [`runabout-boat-max.glb`](models/boats/runabout-boat-max.glb) (29.062)

### Elektro-Sloep

![Elektro-Sloep](img/sloep-boat.jpg)

Offenes Grachtenboot mit dunklem Rumpf, Tau-Stoßleiste, Sitzbänken an den Seiten, Tisch, Ruderpinne und Elektro-Außenborder. CC0 1.0.

[`sloep-boat.glb`](models/boats/sloep-boat.glb) (3.070 Dreiecke) · [`sloep-boat-max.glb`](models/boats/sloep-boat-max.glb) (26.466)

## Gebäude

Dateien: [`models/buildings/`](models/buildings/). Aus Programmcode erzeugt, ohne Fotos oder fremde Modelle.

### Kölner Dom

![Kölner Dom](img/cologne-cathedral.jpg)

Westtürme mit durchbrochenen Helmen, Lang- und Querhaus mit Strebebögen, Chor mit Kapellenkranz, Vierungsturm und Sakristei. Freie Nachbildung, keine maßgetreue Kopie. Der Name „Kölner Dom“ bezeichnet nur das nachgebildete Bauwerk; es besteht keine Verbindung zur Hohen Domkirche oder zur Dombauhütte. Grundriss nach dem amtlichen LoD2-Gebäudemodell (Geobasis NRW, dl-de/zero-2-0), Turmhöhen 157,4 m und 109 m, x zeigt nach Osten.

[`cologne-cathedral.glb`](models/buildings/cologne-cathedral.glb) (32.732 Dreiecke) · [`cologne-cathedral-max.glb`](models/buildings/cologne-cathedral-max.glb) (40.602)

Kölner Modelle: Dateien in [`models/koeln/`](models/koeln/). Eigene Modellierung als Code in der [3dcity-engine](https://github.com/mvb78/3dcity-engine/blob/main/web/src/monuments/koeln.ts) und [koelnChurches.ts](https://github.com/mvb78/3dcity-engine/blob/main/web/src/monuments/koelnChurches.ts), ohne Fotos, Scans oder fremde Modelle. Grundrisse nach dem LoD2-Gebäudemodell von Geobasis NRW ([dl-de/zero-2-0](https://www.govdata.de/dl-de/zero-2-0)). Maße: Meter, Y oben, -Z zeigt nach Norden. Je Modell eine Datei.

### Groß St. Martin, Köln

![Groß St. Martin, Köln](img/gross-st-martin-koeln.jpg)

Romanische Kirche mit drei Konchen, Zwerggalerien und dem 75 m hohen Vierungsturm mit vier Ecktürmen. Turmhöhe veröffentlicht, übrige Maße geschätzt.

[`gross-st-martin-koeln.glb`](models/koeln/gross-st-martin-koeln.glb) (30.189 Dreiecke)

### Hahnentorburg, Köln

![Hahnentorburg, Köln](img/hahnentorburg.jpg)

Mittelalterliches Stadttor mit zwei halbrunden Türmen, Durchfahrt und Zinnen.

[`hahnentorburg.glb`](models/koeln/hahnentorburg.glb) (3.078 Dreiecke)

### Severinstorburg, Köln

![Severinstorburg, Köln](img/severinstorburg.jpg)

Eckiger Torturm mit Zeltdach, Anbauten und Zinnen.

[`severinstorburg.glb`](models/koeln/severinstorburg.glb) (3.650 Dreiecke)

### Eigelsteintorburg, Köln

![Eigelsteintorburg, Köln](img/eigelsteintorburg.jpg)

Torhaus zwischen zwei Flankentürmen mit Basaltsockel und Zinnen.

[`eigelsteintorburg.glb`](models/koeln/eigelsteintorburg.glb) (3.922 Dreiecke)

### Rathausturm und Rathauslaube, Köln

![Rathausturm und Rathauslaube, Köln](img/rathausturm-koeln.jpg)

Der 61 m hohe Ratsturm mit barocker Haube und die zweigeschossige Renaissance-Laube. Turmhöhe veröffentlicht, übrige Maße geschätzt.

[`rathausturm-koeln.glb`](models/koeln/rathausturm-koeln.glb) (14.799 Dreiecke)

### Gürzenich, Köln

![Gürzenich, Köln](img/guerzenich.jpg)

Gotisches Festhaus mit hohen Spitzbogenfenstern, Zinnen, Ecktürmchen und Walmdach, vereinfacht.

[`guerzenich.glb`](models/koeln/guerzenich.glb) (10.217 Dreiecke)

### St. Aposteln, Köln

![St. Aposteln, Köln](img/st-aposteln-koeln.jpg)

Romanische Kirche. Drei Konchen, Westturm von etwa 67 m und zwei runde Treppentürme. Stark vereinfacht, Maße geschätzt.

[`st-aposteln-koeln.glb`](models/koeln/st-aposteln-koeln.glb) (31.501 Dreiecke)

### St. Gereon, Köln

![St. Gereon, Köln](img/st-gereon-koeln.jpg)

Romanische Kirche. Das zehneckige Dekagon mit Kuppel, Langchor und zwei Osttürme. Stark vereinfacht, Maße geschätzt.

[`st-gereon-koeln.glb`](models/koeln/st-gereon-koeln.glb) (20.125 Dreiecke)

### St. Maria im Kapitol, Köln

![St. Maria im Kapitol, Köln](img/st-maria-im-kapitol-koeln.jpg)

Romanische Kirche. Kleeblattchor mit drei Konchen und niedriger Westturm. Stark vereinfacht, Maße geschätzt.

[`st-maria-im-kapitol-koeln.glb`](models/koeln/st-maria-im-kapitol-koeln.glb) (24.410 Dreiecke)

### St. Pantaleon, Köln

![St. Pantaleon, Köln](img/st-pantaleon-koeln.jpg)

Romanische Kirche. Westwerk mit Mittelturm und zwei Flankentürmen. Stark vereinfacht, Maße geschätzt.

[`st-pantaleon-koeln.glb`](models/koeln/st-pantaleon-koeln.glb) (20.619 Dreiecke)

### St. Severin, Köln

![St. Severin, Köln](img/st-severin-koeln.jpg)

Romanische Kirche. Westturm von 79 m, langes Schiff und zwei kleine Osttürme. Stark vereinfacht, Maße geschätzt.

[`st-severin-koeln.glb`](models/koeln/st-severin-koeln.glb) (17.339 Dreiecke)

### St. Ursula, Köln

![St. Ursula, Köln](img/st-ursula-koeln.jpg)

Romanische Kirche. Westturm mit geschweifter Haube, Schiff und Querhaus. Stark vereinfacht, Maße geschätzt.

[`st-ursula-koeln.glb`](models/koeln/st-ursula-koeln.glb) (14.581 Dreiecke)

### St. Kunibert, Köln

![St. Kunibert, Köln](img/st-kunibert-koeln.jpg)

Romanische Kirche. Großer Westturm, Querhaus und zwei Osttürme. Stark vereinfacht, Maße geschätzt.

[`st-kunibert-koeln.glb`](models/koeln/st-kunibert-koeln.glb) (20.105 Dreiecke)

### St. Andreas, Köln

![St. Andreas, Köln](img/st-andreas-koeln.jpg)

Romanische Kirche. Achteckiger Vierungsturm und hoher Chor. Stark vereinfacht, Maße geschätzt.

[`st-andreas-koeln.glb`](models/koeln/st-andreas-koeln.glb) (12.889 Dreiecke)

### St. Georg, Köln

![St. Georg, Köln](img/st-georg-koeln.jpg)

Romanische Kirche. Gedrungener Westbau mit Walmdach und niedriges Schiff. Stark vereinfacht, Maße geschätzt.

[`st-georg-koeln.glb`](models/koeln/st-georg-koeln.glb) (10.829 Dreiecke)

### St. Maria in Lyskirchen, Köln

![St. Maria in Lyskirchen, Köln](img/st-maria-lyskirchen-koeln.jpg)

Romanische Kirche. Kleine Kirche am Rhein mit einem Turm. Stark vereinfacht, Maße geschätzt.

[`st-maria-lyskirchen-koeln.glb`](models/koeln/st-maria-lyskirchen-koeln.glb) (5.373 Dreiecke)

### St. Cäcilien, Köln

![St. Cäcilien, Köln](img/st-caecilien-koeln.jpg)

Romanische Kirche. Schlichte Basilika ohne Turm, heute Museum Schnütgen. Stark vereinfacht, Maße geschätzt.

[`st-caecilien-koeln.glb`](models/koeln/st-caecilien-koeln.glb) (5.252 Dreiecke)

## Selbst erzeugen

Benötigt Blender 5.3. Die Skripte schreiben nach `models/`.

```bash
blender -b --factory-startup -P scripts/build_bus.py
blender -b --factory-startup -P scripts/build_cars.py
blender -b --factory-startup -P scripts/build_trains.py
blender -b --factory-startup -P scripts/build_fountains.py
blender -b --factory-startup -P scripts/build_playground.py
blender -b --factory-startup -P scripts/build_pedal_boats.py
blender -b --factory-startup -P scripts/render_catalog.py -- renders sedan tram emu deck
python3 scripts/build_pages.py   # Galerie (index.html) aus dieser README
```

## Lizenz

- **Boote** (`models/boats/`, `img/*-boat.jpg`): [CC0 1.0](models/boats/LICENSE), ohne Namensnennung frei.
- **Alle anderen Modelle und Bilder** (`models/`, `img/`): [CC BY 4.0](LICENSE). Namensnennung zum Beispiel so: *„3D-Modelle von Michael van Bonn, [3dcity.live](https://3dcity.live), CC BY 4.0“*.
- **Skripte** (`scripts/`): [MIT](scripts/LICENSE).
- **3D-Anzeige der Galerie** (`vendor/`): three.js, [MIT](vendor/LICENSE).

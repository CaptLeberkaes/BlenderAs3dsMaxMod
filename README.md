xxx

# Max-Modus für Blender

Navigation, Tasten und Befehlspanel wie in 3ds Max. Gebaut mit Blender 5.3.0, Stand 17.11.2026. Das Add-on bringt keine neuen Modellierfunktionen mit: Fast jeder Knopf und jede Taste ruft einen vorhandenen Blender-Befehl auf, eigene Befehle gibt es nur dort, wo Blender kein Gegenstück hat (Unterobjekt-Ebenen, Align, Clone-Dialog, Umschalt-Ziehen).

## Inhalt des Ordners

| Datei | Zweck |
|---|---|
| `addons\max_mode\__init__.py` | das Add-on: Tasten, Panel, eigene Befehle |
| `install.py` | trägt den Ordner in Blender ein, aktiviert das Add-on, prüft alle Befehle |
| `install.cmd` | startet `install.py` mit Blender |
| `README.md` | diese Anleitung |

## Installieren (auch auf einem anderen Rechner)

Den ganzen Ordner kopieren, Blender schließen, dann `install.cmd` ausführen (Doppelklick im Explorer oder in der Eingabeaufforderung):

```
D:\BlenderMax\install.cmd
```

Ohne Zusatz wird `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` verwendet. Liegt Blender woanders, den Pfad zu `blender.exe` in Anführungszeichen dahinterschreiben, zum Beispiel:

```
D:\BlenderMax\install.cmd "D:\Programme\Blender 5.3\blender.exe"
```

Drei Dinge dazu:

- Blender muss beim Installieren geschlossen sein, sonst überschreibt es die Einstellungen beim Beenden wieder.
- Blender lädt das Add-on direkt aus diesem Ordner, er muss also an seinem Platz bleiben. Nach einem Umzug des Ordners `install.cmd` erneut ausführen.
- Eingetragene Ordner mit einer anderen Kopie des Add-ons trägt `install.cmd` aus, damit keine alte Version die neue verdeckt. Die Dateien der alten Kopie bleiben liegen. Eine Kopie im Blender-Benutzerordner (`AppData\Roaming\Blender Foundation\...\scripts\addons`) meldet es nur als WARNUNG, die muss man von Hand löschen.
- Das Skript prüft vor dem Speichern, ob jeder verwendete Befehl in der vorhandenen Blender-Version existiert, und bricht mit einer Liste ab, wenn nicht. Das ist der erste Schritt bei einer neuen Blender-Version.

Als Backup genügt eine Kopie dieses Ordners. Blenders eigene Einstellungsdatei muss nicht mitgesichert werden.

## Abschalten

Edit > Preferences > Add-ons > „Max-Modus“ abwählen. Blender ist danach wieder im Ausgangszustand.

## Das Panel

Im 3D-Viewport die Sidebar öffnen (Taste N oder der kleine Pfeil am rechten Rand), Reiter „Max“. Welche Rollouts erscheinen, hängt vom Modus und von der Unterobjekt-Ebene ab.

| Rollout | Sichtbar | Inhalt |
|---|---|---|
| Object Type | Object Mode | Box, Cone, Sphere, GeoSphere, Cylinder, Torus, Pyramid, Plane, Text, dazu Attach, Align, Clone |
| Name and Color | immer | Name und Farbe des aktiven Objekts, Knöpfe für die fünf Ebenen |
| Modifier List | Object Mode und Edit Mode | Aufklappmenü, acht Schnellknöpfe, Stapel, Parameter |
| Adjust Pivot | Object Mode | Affect Pivot Only, Center to Object, Align to World |
| Selection | Edit Mode | Shrink, Grow, je nach Ebene Ring, Loop, Select Borders, By Angle (Polygon), Select Element, Anzahl der Auswahl |
| Soft Selection | Edit Mode | Use Soft Selection, Falloff, Kurvenform |
| Edit Vertices / Edges / Borders / Polygons | Edit Mode, je nach Ebene | die Werkzeuge der Ebene |
| Edit Geometry | Edit Mode | Preserve UVs, Create, Collapse, Detach, Slice, Cut, MSmooth, Tessellate, Make Planar, Relax, Hide |
| Polygon: Material IDs | Polygon und Element | Slot-Liste, Set ID, Select ID, Clear Selection |
| Polygon: Smoothing | Polygon und Element | Smooth, Clear All |

### Modifier List

Das Aufklappmenü enthält alle Blender-Modifier. Von den acht Knöpfen darunter legen vier einen Modifier an, die anderen vier sind in Blender keine Modifier und lösen die passende Aktion aus:

| Knopf | Was passiert |
|---|---|
| TurboSmooth | legt Subdivision Surface an |
| ProOptimizer | legt Decimate an |
| Symmetry | legt Mirror an, mit Verschweißen an der Spiegelebene |
| Mirror | legt Mirror an, ohne Verschweißen |
| Shell | legt Solidify an (Wandstärke/Dicke) |
| Edit Poly | wechselt in den Edit Mode und zurück |
| Material | legt ein neues Material als weiteren Slot an |
| Unwrap UVW | wechselt in den Edit Mode und in den Arbeitsbereich „UV Editing“ |
| Normal | dreht die Normalen um, im Edit Mode die Auswahl, sonst das ganze Objekt |

Der Stapel ist wie in Max sortiert, Grundobjekt unten. Je Zeile: Auge (im Viewport anzeigen), Name (aktiv setzen), Pfeile (verschieben), Haken (Apply, entspricht Collapse), Kreuz (entfernen). Für Subdivision Surface, Decimate, Mirror und Solidify (Shell) stehen die wichtigsten Parameter direkt darunter, für alle anderen im Properties-Editor unter dem Schraubenschlüssel.

### Adjust Pivot

Drei der sieben Max-Knöpfe sind vorhanden: Affect Pivot Only (Schalter), Center to Object (Mitte der Bounding Box) und Align to World (Pivot-Achsen auf Weltachsen, die Geometrie bleibt stehen). Align to Object entfällt, weil der Pivot in Blender immer die Achsen des Objekts hat. Reset Pivot entfällt, weil Blender sich die ursprüngliche Pivot-Lage nicht merkt. Für Affect Object Only und Affect Hierarchy Only gibt es keinen Schalter, die Geometrie ohne Pivot verschiebt man im Edit Mode mit allem ausgewählt.

### Material IDs

Jeder Slot der Liste ist eine ID: Slot 1 ist ID 1, Slot 2 ist ID 2. Jede Fläche gehört immer zu genau einem Slot, und ein neues Objekt liegt vollständig im ersten. „Select ID“ auf dem ersten Slot wählt deshalb zunächst alles aus. Um Flächen abzugrenzen, den zweiten Slot anklicken und „Set ID“ drücken.

## Tasten

### Navigation und Ansicht

| Taste | Wirkung |
|---|---|
| Mittlere Maustaste | Ansicht verschieben |
| Alt + mittlere Maustaste | Ansicht drehen |
| Strg + Alt + mittlere Maustaste | stufenlos zoomen |
| Mausrad | zoomen |
| Z | auf Auswahl zoomen, ohne Auswahl auf alles |
| Alt + W | zwischen einer und vier Ansichten wechseln |
| F / T / L / B | Front, Top, Left, Bottom |
| P / C | Perspektive, Kamera |
| F3 / F4 | Drahtgitter, Kanten auf Flächen |
| G | Raster ein/aus |
| Alt + X | Durchsicht |
| Alt + Q | Auswahl isolieren |

### Werkzeuge und Auswahl

| Taste | Wirkung |
|---|---|
| Q / W / E / R | Auswählen, Verschieben, Drehen, Skalieren |
| 1 bis 5 | Vertex, Edge, Border, Polygon, Element (dieselbe Taste erneut: zurück zum Objekt) |
| 6 | zurück zum Objekt |
| Strg + Klick / Alt + Klick | zur Auswahl hinzufügen / abziehen |
| Strg + A / Strg + D | alles auswählen / Auswahl aufheben |
| X | Befehlssuche |
| Strg + Y | Wiederholen |

### Object Mode

| Taste | Wirkung |
|---|---|
| Alt + A | Align: danach das Zielobjekt anklicken, die Auswahl springt auf dessen Pivot. Nur die Position wird übernommen, Esc oder Rechtsklick bricht ab |
| Strg + V | Clone Options: Copy oder Instance, Number of Copies, Name. Nach OK hängen die Klone zum Verschieben an der Maus, Rechtsklick lässt sie an Ort und Stelle |

### Polygonmodellierung

| Taste | Wirkung |
|---|---|
| Alt + R / Alt + L | Ring / Loop |
| Strg + Bild auf / Bild ab | Grow / Shrink |
| Umschalt + E | Extrude |
| Umschalt + Ziehen (Edge, Border, Polygon, Element) | Extrude der ausgewählten Kanten oder Flächen, frei parallel zur Bildschirmebene. Ist nichts ausgewählt, wird das Element unter der Maus genommen. Neben dem Gizmo ziehen, nicht an dessen Pfeilen |
| Alt + Umschalt + Ziehen (dieselben Ebenen) | wie oben, aber auf eine Achse fixiert. Die Ziehrichtung wählt die Achse (X, Y oder Z der eingestellten Transform Orientation: Global, Local oder View, sonst Global) |
| Umschalt + E (Polygon) | Extrude entlang der Normale |
| Strg + Umschalt + E | Connect |
| Strg + Umschalt + C | Chamfer |
| Rücktaste / Strg + Rücktaste | Kante entfernen / samt Vertices |
| Alt + C | Cut |

### Überdeckte Blender-Tasten

Im 3D-Viewport gelten diese Blender-Belegungen nicht mehr:

| Taste | Blender bisher | Ersatz |
|---|---|---|
| G / R | Verschieben / Drehen | W / E |
| E | Extrude | Umschalt + E |
| Z | Shading-Menü | F3, F4, Alt + X |
| X | Löschen | Entf |
| F3 | Befehlssuche | X |
| 1 bis 6 | Auswahlmodus, Collections ausblenden | Ebenen wie in Max |
| F / T / L / B / P / C | Fläche füllen, Werkzeugleiste, Linked, Rahmenauswahl, Separate, Kreisauswahl | über Panel oder Befehlssuche |
| Alt + A (Object Mode) | Auswahl aufheben | Strg + D |
| Strg + V (Object Mode) | aus Zwischenablage einfügen | Menü Object > Paste Objects |
| Umschalt + Ziehen (Edge-, Border-, Polygonmodus) | Rahmenauswahl erweitern | Umschalt + Klick oder Strg + Klick für einzelne Flächen |

## Weitere Abweichungen von Max

- Border ist in Blender keine eigene Ebene und arbeitet im Kantenmodus mit eigenem Knopf (Select Borders). Element (Taste 5) wählt beim Klick direkt das ganze zusammenhängende Mesh-Element (Strg+Klick toggelt, Alt+Klick zieht ab); im Polygon-Modus lässt sich im Selection-Rollout zusätzlich „By Angle“ (Winkelschwelle) zuschalten.
- Edit Poly als Modifier im Stapel gibt es nicht. Im Edit Mode bearbeitet man immer das Grundmesh unter allen Modifiern.
- Smoothing Groups gibt es nicht. Das Rollout bietet Smooth und Clear All, harte Kanten setzt man im Kantenmodus mit Hard / Smooth.
- Constraints (Edge, Face, Normal) gibt es nur als Knopf „Slide“ in Edit Geometry.
- Target Weld: erst den Quell-Vertex, dann den Ziel-Vertex wählen, dann den Knopf drücken.
- Attach steht im Object Mode: mehrere Objekte wählen, das aktive nimmt die anderen auf.
- Align trifft das Ziel über dessen sichtbare Oberfläche. Ein Objekt ohne Flächen (Empty, Kamera, Licht) lässt sich so nicht anklicken.
- Clone kennt kein Reference. Mehrere Kopien liegen an derselben Stelle und bewegen sich gemeinsam. Das Namensfeld erscheint nur bei einem einzelnen Objekt. Kinder eines Objekts werden nicht mitgeklont.
- Eine Instanz teilt sich das Mesh mit dem Original, aber nicht die Modifier.

## Stand der Prüfung

Per Skript ohne Fenster geprüft: Jeder Befehl und jede Eigenschaft hinter den Tasten und Knöpfen existiert in Blender 5.3.0. Die eigenen Befehle (Ebenenwechsel, Align, Clone als Kopie und als Instanz, Mirror und Symmetry, Normal, Material) sowie Center to Object und Align to World liefern am Testobjekt das erwartete Ergebnis.

Im Fenster vom Nutzer bestätigt: Das Add-on lädt nach einem Neustart, das Panel erscheint, Umschalt + Ziehen startet Extrude.

Nicht einzeln geprüft: jede weitere Taste und jeder weitere Knopf im Fenster, insbesondere das Anklicken des Ziels bei Align, der Clone-Dialog mit anschließendem Verschieben und der Wechsel in den Arbeitsbereich „UV Editing“.

## Anpassen

Tasten stehen in der Tabelle `KEYS`, Knöpfe in den Tabellen darunter, beides in `addons\max_mode\__init__.py`. Eine Änderung wirkt nach einem Blender-Neustart. `install.cmd` muss dafür nicht erneut laufen, es eignet sich aber als Gegenprobe, weil es die Tabellen gegen Blender prüft.

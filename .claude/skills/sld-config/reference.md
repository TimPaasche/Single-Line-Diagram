# sld – Referenz

Stand: entspricht `sld list-components -v` und `src/sld/schema/`. Bei Abweichungen gilt der Code.

## Inhalt
1. CLI und Python-API
2. `diagram` – Metadaten und Darstellung
3. Gemeinsame Felder aller Komponenten
4. Komponenten und Felder
5. `connections`
6. `templates`
7. Fehler- und Warnungscodes
8. Dateiformate YAML / JSON / TOML

## 1. CLI und Python-API

| Befehl | Zweck |
|---|---|
| `sld render <datei> [-o out.svg] [--format svg\|png\|pdf] [--theme din\|simple] [--paper auto\|A5\|A4\|A3\|none] [--orientation auto\|landscape\|portrait] [--dpi 200] [--strict]` | Plan zeichnen. Format aus `--format` oder Dateiendung; Vorgabe `<config>.svg`. Bei Fehlern wird nichts geschrieben. CLI-Optionen überschreiben `diagram.*`. |
| `sld batch [ordner] [-o ausgabe] [--format pdf\|svg\|png …] [--theme …] [--paper …] [--orientation …] [--dpi …] [--strict]` | Alle Konfigurationen eines Ordners rekursiv rendern (`*.schema.json` wird übersprungen). Vorgabe: `Configs` → `Outputs` im Arbeitsverzeichnis bzw. neben `sld.exe`; mit Ordner aber ohne `-o`: `Outputs` neben dem Ordner. `--format` mehrfach angebbar, Vorgabe `pdf`. Unterordner bleiben erhalten; gleiche Namen mit anderer Endung → `name_json.pdf`. Fehlerhafte Dateien werden übersprungen, Exit-Code 1. |
| `sld validate <datei> [--strict]` | Prüfen. Exit-Code 1 bei Fehlern, mit `--strict` auch bei Warnungen. |
| `sld list-components [-v]` | Registrierte Komponenten und Parameter (`*` = Pflicht) |
| `sld schema [-o datei]` | JSON-Schema für Editor-Autovervollständigung exportieren |
| `sld --plugin modul …` | Python-Modul mit zusätzlichen Komponenten laden |

Auch `python -m sld …` funktioniert. `sld --version` zeigt die Version.

**Windows-Programm (`sld.exe` aus dem Release-Installer)**: enthält Python und alle Abhängigkeiten.
Der Installer legt im gewählten Verzeichnis `sld.exe`, `Configs\` (mit `sld.schema.json` und
`Beispiele\`) und `Outputs\` an. Doppelklick auf `sld.exe` ohne Argumente = `sld batch`
(alle Configs → PDF in Outputs, Fenster bleibt bis Enter offen). Auf der Kommandozeile gelten
alle Befehle und Flags wie oben. Eigene Configs direkt in `Configs\` referenzieren das Schema mit
`# yaml-language-server: $schema=./sld.schema.json`, Dateien in `Configs\Beispiele\` mit `../sld.schema.json`.

```python
import sld
diagram = sld.load("anlage.yaml")              # YAML, JSON, TOML -> gleiches Modell
issues = sld.validate(diagram)                 # Fehler + Warnungen inkl. Zeilennummern
layout, issues = sld.render_file("anlage.yaml", "anlage.svg")
```

## 2. `diagram`

| Feld | Vorgabe | Werte / Bedeutung |
|---|---|---|
| `title` | `""` | Plantitel |
| `subtitle` | `""` | Untertitel |
| `project`, `author`, `date`, `revision` | `""` | Schriftfeld (Theme `din`) |
| `theme` | `din` | `din` (Rahmen nach DIN EN ISO 5457, Schriftfeld) \| `simple` (farbige Bänder) |
| `bom` | `false` | Stückliste neben/unter dem Plan |
| `label_detail` | `full` | `full` \| `short` \| `id` |
| `show_ids` | `false` | IDs am Symbol und als Spalte „Kennz." in der Stückliste |
| `label_width_mm` | `32` | Umbruchbreite der Beschriftung, `0` = kein Umbruch; `\n` erzwingt Umbruch |
| `paper` | `auto` | `auto` (kleinstes passendes aus A5/A4/A3, sonst auf A3 verkleinert → W301) \| `A5` \| `A4` \| `A3` \| `none` (Blatt = Plangröße) |
| `orientation` | `auto` | `auto` \| `landscape` \| `portrait` |

## 3. Gemeinsame Felder aller Komponenten

| Feld | Bedeutung |
|---|---|
| `id` | Eindeutige Kennung. Pflicht in `nodes`, optional in `via` (dann automatisch, z. B. `Q1`). |
| `type` | Komponententyp (Pflicht) |
| `name` | Anzeigename am Symbol (fett) |
| `label` | Freitext unter dem Namen |
| `order` | Sortierschlüssel unter Geschwisterabgängen (kleiner = weiter links) |
| `pos: {x, y}` | Feste Position der Symbolmitte in mm relativ zur linken oberen Ecke des Planinhalts; Teilbaum wandert mit |
| `note` | Bemerkung (erscheint in der Stückliste) |

## 4. Komponenten und Felder

**Fett** = Pflichtfeld. Kennbuchstabe = Präfix automatischer IDs.

| Typ | Art | Felder |
|---|---|---|
| `grid` – Netz / Netzanschlusspunkt | source | **`voltage_kv`**, `sk_mva` (Kurzschlussleistung S″k) |
| `busbar` – Sammelschiene | bus | `voltage_kv` (sonst abgeleitet) |
| `transformer` – Transformator | series (2 Wicklungen + Erdung) | **`rating_kva`**, `ratio` (`"20/0.4 kV"`) oder `hv_kv` + `lv_kv`, `uk_percent`, `vector_group` (`Dyn5`, `Dyn11` …) |
| `circuit_breaker` – Leistungsschalter | series | `state` (`closed`/`open`), `rating_a` |
| `switch_disconnector` – Lasttrennschalter | series | `state`, `rating_a` |
| `fuse` – Sicherung | series | `state` (`open` = Einsatz gezogen), `rating_a`, `fuse_type` (`"NH2 gG"`) |
| `meter` – Zähler | series | `direction` (`import`/`export`/`bidirectional`), `number` |
| `cable` – Kabel / `line` – Freileitung | series | `length_m`, `cross_section_mm2`, `conductors` (`"3×1×"`, `"5×"`), `designation` (`"NA2XS2Y"`) |
| `inverter` – Wechselrichter | series (1× AC oben, beliebig viele DC unten) | **`kva`** (je Gerät), `inverter_type` (`string`/`central`/`hybrid`), `count` (Anzahl gleicher Geräte, ein Symbol) |
| `pv_array` – PV-Generator | terminal (DC) | **`kwp`**, `strings`, `modules` |
| `battery` – Batteriespeicher | terminal | **`kwh`**, **`kw`**, `coupling` (`ac` Vorgabe / `dc`), `inverter_kva` (integrierter Batterie-WR, wird mitgezeichnet) |
| `load` – Verbraucher | terminal | `kw`, `cos_phi` |
| `generator` – Generator | terminal | **`kva`**, `gen_type` (BHKW, Diesel, Wind …) |
| `motor` – Motor | terminal | **`kw`**, `starter` (DOL, Stern-Dreieck, FU …) |
| `ev_charger` – Ladeeinrichtung | terminal | **`kw`** (je Ladepunkt), `points` |
| `grounding` – Erdung | terminal | `system` (`TN-C-S` …), `resistance_ohm` |

Anschlussregeln: terminal = 1 Anschluss, series = 2, `inverter` = 1 AC + n DC, `transformer` = 2 + Erdung,
`busbar`/`grid` unbegrenzt.

Batterie-Varianten:
- AC-Speicher mit eigenem WR: `{type: battery, kwh, kw, inverter_kva}` direkt an die `busbar`.
- AC-Speicher hinter separatem WR: `busbar → inverter → battery`.
- DC-Speicher: `busbar → inverter (inverter_type: hybrid) → battery (coupling: dc)`, oft zusammen mit `pv_array` am selben WR.

Plugins können weitere Typen registrieren – dann `sld --plugin … list-components -v` prüfen.

## 5. `connections`

| Feld | Bedeutung |
|---|---|
| `from` | ID des Startknotens oder einer Template-Instanz (Pflicht) |
| `to` | ID des Zielknotens oder einer Template-Instanz (Pflicht) |
| `via` | Liste von Series-Komponenten in Reihe, Reihenfolge von `from` nach `to` |
| `allow_loop` | `true` = darf bewusst einen Ring schließen |

## 6. `templates`

```yaml
templates:
  <name>:
    description: "optional"
    params: {p1: null, p2: 20}     # null = Pflichtparameter, sonst Vorgabewert
    entry: <lokale id>             # Eintrittsknoten, Vorgabe: erster Knoten
    nodes: [ … ]                   # mind. 1 Knoten, lokale IDs
    connections: [ … ]             # lokale IDs
```
Instanz in `nodes`: `{id: a1, template: <name>, params: {…}, order: 1, pos: {x, y}}` – keine weiteren Felder.
Interne Knoten heißen `a1.<lokale id>`. Verbindungen auf `a1` enden am `entry`-Knoten.
`"${p}"` als ganzer Wert behält den Typ; in Text wird eingesetzt; `${id}` = Instanz-ID.
Fehler in Templates (unbekannter Name, fehlender Pflichtparameter …) → E012.

## 7. Fehler- und Warnungscodes

Format: `datei:zeile: FEHLER [Exxx] Knoten 'id': Meldung` bzw. `WARNUNG [Wxxx]`.
Zeilennummern sind bei YAML exakt, bei JSON/TOML per Textsuche ermittelt.

| Code | Bedeutung | Typische Behebung |
|---|---|---|
| E000 | Syntax-/Schemafehler: fehlendes/unbekanntes Feld, falscher Typ, unbekannter `type`, Knoten ohne `id` | Feldnamen mit Referenz abgleichen, Pflichtfeld ergänzen |
| E001 | doppelte ID | IDs eindeutig machen (auch `via`-IDs zählen) |
| E002 | Verbindung auf unbekannten Knoten | Tippfehler in `from`/`to`; bei Templates `inst.lokal` |
| E003 | Knoten mit nichts verbunden | Verbindung ergänzen oder Knoten löschen |
| E004 | kein `grid` vorhanden | Netzanschlusspunkt anlegen |
| E005 | Teilnetz nicht mit `grid` verbunden | fehlende Verbindung zum Hauptnetz |
| E006 | unbeabsichtigter Ring | offenes Schaltgerät (`state: open`) in die Kupplung oder `allow_loop: true` |
| E007 | Spannungswechsel ohne Transformator | Trafo dazwischen oder `voltage_kv` korrigieren |
| E008 | Trafo-Übersetzung passt nicht zu den Ebenen | `ratio`/`hv_kv`/`lv_kv` bzw. Schienenspannung angleichen |
| E009 | zu viele Anschlüsse | `busbar` einfügen statt mehrere Abgänge an Terminal/Schalter |
| E010 | Nicht-Series-Element in `via` | Element als Knoten anlegen |
| E011 | Verbindung auf sich selbst | `from`/`to` korrigieren |
| E012 | Template-Fehler | Templatename/Parameter prüfen |
| W101 | Trafo kleiner als Summe der Erzeugung darunter | `rating_kva` erhöhen (oder bewusst lassen) |
| W102 | Batterie ohne Wechselrichter | `inverter_kva` setzen oder über `inverter` anschließen |
| W103 | PV-Generator ohne Wechselrichter | `pv_array` unter einen `inverter` hängen |
| W104 | DC-Batterie ohne Hybrid-WR | `inverter_type: hybrid` am WR darüber |
| W105 | Kupplung zwischen Nicht-Sammelschienen | Kupplung zwischen zwei `busbar` legen |
| W107 | Kupplung wird unterhalb des Plans geführt | meist hinnehmbar; ggf. `order` anpassen |
| W201/W202 | Überlappung nach manueller `pos` | `pos` entfernen oder anpassen |
| W301 | Plan passt nicht in Papierformat, wird verkleinert | `paper: none`/größer, `label_width_mm` verringern |

## 8. Dateiformate

Alle drei Formate ergeben dasselbe Modell (Endung `.yaml`/`.yml`, `.json`, `.toml`).

Schema-Hinweis für Editoren:
- YAML: erste Zeile `# yaml-language-server: $schema=./sld.schema.json` (Pfad relativ zur Datei)
- JSON: `"$schema": "./sld.schema.json"`
- TOML: `#:schema ./sld.schema.json`

JSON:
```json
{
  "diagram": {"title": "PV 30 kWp"},
  "nodes": [
    {"id": "netz", "type": "grid", "voltage_kv": 0.4},
    {"id": "zs", "type": "busbar"},
    {"id": "wr1", "type": "inverter", "kva": 25},
    {"id": "pv1", "type": "pv_array", "kwp": 30}
  ],
  "connections": [
    {"from": "netz", "to": "zs", "via": [{"type": "meter", "direction": "bidirectional"}]},
    {"from": "zs", "to": "wr1", "via": [{"type": "circuit_breaker", "rating_a": 40}]},
    {"from": "wr1", "to": "pv1"}
  ]
}
```

TOML:
```toml
[diagram]
title = "PV 30 kWp"

[[nodes]]
id = "netz"
type = "grid"
voltage_kv = 0.4

[[nodes]]
id = "zs"
type = "busbar"

[[nodes]]
id = "wr1"
type = "inverter"
kva = 25

[[nodes]]
id = "pv1"
type = "pv_array"
kwp = 30

[[connections]]
from = "netz"
to = "zs"
via = [{type = "meter", direction = "bidirectional"}]

[[connections]]
from = "zs"
to = "wr1"
via = [{type = "circuit_breaker", rating_a = 40}]

[[connections]]
from = "wr1"
to = "pv1"
```

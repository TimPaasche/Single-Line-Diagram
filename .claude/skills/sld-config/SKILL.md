---
name: sld-config
description: Anleitung für das Tool `sld` (Single-Line-Diagram-Generator) in diesem Repository. Verwenden, wenn eine Konfigurationsdatei (YAML/JSON/TOML) für einen Einpolig-Übersichtsschaltplan geschrieben, geändert, geprüft oder erklärt werden soll – z. B. PV-Anlage, Batteriespeicher, Transformator, Netzanschluss, Hausanschluss, Wallbox, PV-Park – oder wenn Fragen zur Bedienung von `sld` (render, validate, Fehlercodes E0xx/W1xx, Templates, Layout, Papierformat) beantwortet werden sollen.
---

# sld – Konfigurationsdateien schreiben und Fragen beantworten

`sld` erzeugt aus einer Konfigurationsdatei automatisch einen Einpolig-Übersichtsschaltplan nach
DIN EN 60617 (SVG/PNG/PDF). Das Layout ist vollautomatisch: Netz oben, Erzeuger/Verbraucher unten,
Spannungsebenen als Bänder, Sammelschienen waagerecht, Abgänge senkrecht. **Du beschreibst nur die
Topologie (Graph) – keine Koordinaten.**

Ausführliche Feldreferenz, alle Fehlercodes und weitere Beispiele: [reference.md](reference.md).
Maßgeblich ist immer der Code: `sld list-components -v` zeigt die aktuell registrierten Komponenten
und Pflichtfelder (`*`), `src/sld/schema/model.py` das Dokumentmodell.

## Arbeitsablauf (immer so vorgehen)

1. **Anforderung klären**: Netzanschluss (Spannung kV), Transformatoren (kVA, Übersetzung),
   Sammelschienen/Verteilungen, Erzeuger (PV kWp, WR kVA), Speicher (kWh/kW, AC/DC),
   Verbraucher, Schutzorgane. Fehlende Werte, die Pflichtfelder sind, beim Nutzer erfragen oder
   plausibel annehmen und die Annahme nennen.
2. **Knoten** (`nodes`) anlegen: alles, was eine eigene Position im Plan hat.
3. **Verbindungen** (`connections`) anlegen, Reihenelemente (Schalter, Sicherung, Zähler, Kabel) in `via`.
4. **Prüfen**: `sld validate <datei>` – muss `gültig (0 Fehler …)` melden. Warnungen bewerten
   und beheben, sofern sie nicht bewusst sind. Bei Bedarf `--strict`.
5. **Rendern**: `sld render <datei> -o plan.svg` (oder `.pdf`/`.png`).
6. Ist `sld` nicht installiert: `pip install -e .` im Repository-Wurzelverzeichnis.

## Grundstruktur

```yaml
# yaml-language-server: $schema=./sld.schema.json
diagram:            # optional – Metadaten und Darstellung
  title: "PV 500 kWp + Speicher am MS-Netz"
  theme: din        # din | simple

templates: {}       # optional – wiederverwendbare Teilschaltungen

nodes:              # Pflicht – Liste der Knoten
  - {id: netz, type: grid, voltage_kv: 20}

connections:        # Kanten zwischen zwei Knoten
  - {from: netz, to: ms_bus, via: [{type: circuit_breaker}]}
```

Erlaubte Top-Level-Schlüssel: **nur** `diagram`, `templates`, `nodes`, `connections` (und `$schema`,
wird ignoriert). Alle Modelle sind `extra="forbid"` – **jedes unbekannte Feld ist ein Fehler (E000)**.
Feldnamen also nie erfinden, sondern nur aus der Referenz verwenden.

## Die Komponenten nach Art (kind)

Die Art bestimmt, wie viele Anschlüsse ein Knoten haben darf und wo er im Plan steht:

| Art | Typen | Anschlüsse | Hinweis |
|---|---|---|---|
| **source** | `grid` | beliebig, nur unten | mind. ein `grid` ist Pflicht (E004) |
| **bus** | `busbar` | beliebig | Verteilungen / Sammelschienen |
| **series** | `transformer`, `circuit_breaker`, `switch_disconnector`, `fuse`, `meter`, `cable`, `line`, `inverter` | 2 (oben/unten) | dürfen in `via` stehen; `inverter`: 1×AC oben + beliebig viele DC unten; `transformer`: 2 Wicklungen (+ Erdung) |
| **terminal** | `pv_array`, `battery`, `load`, `generator`, `motor`, `ev_charger`, `grounding` | genau 1 | Endpunkte unten |

Pflichtfelder (fehlen → E000):
`grid.voltage_kv`, `transformer.rating_kva`, `inverter.kva`, `pv_array.kwp`, `battery.kwh` + `battery.kw`,
`generator.kva`, `motor.kw`, `ev_charger.kw`. Alles andere ist optional.

## Regeln, die man kennen muss

**IDs**
- Jeder Knoten in `nodes` braucht eine eindeutige `id` (E001 bei Duplikat). In `via` ist `id` optional –
  dann wird automatisch ein Kennzeichen nach DIN EN 81346 vergeben (`Q1`, `F1`, `P1`, `W1`, `T1` …).
- Die `id` ist nur ein interner Schlüssel und wird **nicht** gezeichnet. Sichtbar sind `name` (fett),
  `label` (Freitext) und die technischen Daten. Kurze, sprechende IDs verwenden (`netz`, `ms_bus`,
  `t1`, `nsp`, `wr1`, `pv1`); den Anzeigetext in `name`/`label` schreiben.

**Knoten vs. `via`**
- Reihenelemente (Schalter, Sicherungen, Zähler, Kabel) gehören in `via` der Verbindung, in Reihenfolge
  von `from` nach `to`. Nur Elemente der Art *series* sind in `via` erlaubt (E010).
- Transformatoren und Wechselrichter werden meist als **eigene Knoten** angelegt (Trafo, weil an ihm
  Abgänge hängen können; WR, weil daran PV/Batterie hängen). Ein Trafo in `via` ist aber auch erlaubt.

**Verbindungen**
- Richtung ist egal; das Layout orientiert sich am `grid`. Trotzdem konventionell `from` = netzseitig.
- Jeder Knoten muss verbunden sein (E003) und vom `grid` aus erreichbar sein (E005).
- Keine Verbindung eines Knotens auf sich selbst (E011); `from`/`to` müssen existieren (E002).
- Terminals haben genau **eine** Verbindung, Series-Elemente **zwei** (E009). Mehrere Verbraucher
  daher immer an eine `busbar` hängen, nie zwei Terminals an einen Schalter.

**Spannungsebenen**
- Spannungen werden abgeleitet: `grid.voltage_kv` → über `transformer.ratio` (oder `hv_kv`/`lv_kv`) →
  untere Ebene. `busbar.voltage_kv` ist optional, wenn sie ableitbar ist.
- Spannungswechsel nur über einen Transformator (E007); `ratio` muss zu den Ebenen passen (E008).
  Format `ratio: "20/0.4 kV"` – Dezimalpunkt, Oberspannung zuerst.
- Wechselrichter trennen AC (oben) und DC (unten). PV und DC-Batterien gehören **unter** einen WR.

**Ringe / Kupplungen**
- Eine Verbindung, die einen Ring schließt (Bus-Kupplung, zweite Einspeisung), ist nur erlaubt,
  wenn sie ein offenes Schaltgerät enthält (`state: open`) oder `allow_loop: true` trägt (sonst E006).
- Kupplungen zwischen zwei `busbar` werden waagerecht gezeichnet; zwischen anderen Knoten gibt es W105.
- Mehrere `grid`-Knoten sind erlaubt.

**Fachliche Warnungen** (Plan wird trotzdem erzeugt)
- W101: Trafo-`rating_kva` < Summe der Erzeugung darunter (WR-kVA, Generatoren, Speicher) → Trafo vergrößern.
- W102: AC-Batterie ohne Wechselrichter → `inverter_kva` setzen oder über `inverter` anschließen.
- W103: `pv_array` ohne Wechselrichter darüber → immer `busbar → inverter → pv_array`.
- W104: `coupling: dc`-Batterie ohne `inverter_type: hybrid` darüber.

## Muster

**PV + DC-Speicher am Hybrid-WR (Niederspannung)**
```yaml
nodes:
  - {id: netz, type: grid, voltage_kv: 0.4, label: "NS-Netz EVU"}
  - {id: hv, type: busbar, label: "Hauptverteilung"}
  - {id: wr, type: inverter, kva: 10, inverter_type: hybrid}
  - {id: pv, type: pv_array, kwp: 10}
  - {id: bat, type: battery, kwh: 10, kw: 5, coupling: dc}
  - {id: haus, type: load, kw: 8, label: "Haushalt"}
connections:
  - {from: netz, to: hv, via: [{type: meter, direction: bidirectional}]}
  - {from: hv, to: wr, via: [{type: circuit_breaker, rating_a: 16}]}
  - {from: wr, to: pv}
  - {from: wr, to: bat}
  - {from: hv, to: haus, via: [{type: circuit_breaker, rating_a: 63}]}
```

**MS-Anschluss mit Trafo**
```yaml
nodes:
  - {id: netz, type: grid, voltage_kv: 20, sk_mva: 300}
  - {id: ms_bus, type: busbar, voltage_kv: 20}
  - {id: t1, name: "Trafo 1", type: transformer, rating_kva: 1250, ratio: "20/0.4 kV", vector_group: Dyn5}
  - {id: nsp, type: busbar, voltage_kv: 0.4}
  - {id: bat, name: "Speicher", type: battery, kwh: 500, kw: 250, inverter_kva: 250}   # AC-Speicher mit integriertem WR
connections:
  - {from: netz, to: ms_bus, via: [{type: switch_disconnector}, {type: circuit_breaker}, {type: meter}]}
  - {from: ms_bus, to: t1, via: [{type: circuit_breaker}]}
  - {from: t1, to: nsp, via: [{type: circuit_breaker, rating_a: 2000}]}
  - {from: nsp, to: bat, via: [{type: circuit_breaker, rating_a: 400}]}
```

**Bus-Kupplung (normal offen)**
```yaml
  - {from: nsp_a, to: nsp_b, via: [{type: circuit_breaker, id: QK, state: open}]}
```

**Template für gleichartige Abgänge**
```yaml
templates:
  pv_feeder:
    params: {kwp: null, kva: null, strings: 20}   # null = Pflichtparameter
    entry: wr                                     # Anschlusspunkt von außen (Vorgabe: erster Knoten)
    nodes:
      - {id: wr, type: inverter, kva: "${kva}", name: "WR ${id}"}
      - {id: pv, type: pv_array, kwp: "${kwp}", strings: "${strings}"}
    connections:
      - {from: wr, to: pv}
nodes:
  - {id: a1, template: pv_feeder, params: {kwp: 400, kva: 350}}
connections:
  - {from: nsp, to: a1, via: [{type: fuse, rating_a: 630}]}   # endet an a1.wr
```
- Interne Knoten heißen `<instanz>.<id>` (`a1.wr`, `a1.pv`) und sind direkt referenzierbar.
- `"${x}"` als ganzer Wert behält den Typ (Zahl bleibt Zahl); `${id}` = Instanz-ID.
- Eine Template-Instanz kennt nur `id`, `template`, `params`, `order`, `pos`.

Komplette Beispiele: `examples/01_pv_niederspannung.yaml`, `examples/02_pv_speicher_ms.yaml`
(auch `.json`/`.toml`), `examples/03_pv_park_2_trafos.yaml`.

## Layout beeinflussen (nur wenn nötig)

- `order: <int>` an einem Knoten: Reihenfolge unter Geschwisterabgängen (kleiner = weiter links).
- `pos: {x, y}` (mm): feste Position – nur im Notfall, kann Überlappungen erzeugen (W201/W202).
- `diagram.label_width_mm`, `label_detail` (`full|short|id`), `show_ids`, `bom` (Stückliste),
  `paper` (`auto|A5|A4|A3|none`), `orientation` (`auto|landscape|portrait`).

## Häufige Fehler beim Schreiben (vermeiden)

- Felder erfinden (`power`, `voltage`, `rating`, `capacity`) → richtige Namen: `kva`, `kw`, `kwp`, `kwh`,
  `voltage_kv`, `rating_kva`, `rating_a`.
- Einheiten falsch: Spannungen immer in **kV** (`0.4`, nicht `400`), Leistungen in kW/kVA/kWp.
- PV oder Verbraucher direkt an `grid` statt an eine `busbar`; PV ohne Wechselrichter.
- Zwei Verbraucher an demselben Terminal/Schalter – stattdessen `busbar` dazwischen.
- Trafo ohne `ratio` bzw. `hv_kv`/`lv_kv`, wenn die Unterspannungsschiene keine `voltage_kv` hat.
- Ring ohne `state: open`/`allow_loop: true`.
- In TOML/JSON: `from` ist ein normales Feld (`"from": "netz"`); Templates/Felder identisch zu YAML.
- Texte im Plan und Meldungen sind deutsch – `name`/`label` daher deutsch formulieren, wenn der Nutzer nichts anderes will.

## Fragen beantworten

- Kommandos: `sld render`, `sld batch` (ganzer Ordner, Vorgabe `Configs` → `Outputs`, auch beim
  Doppelklick auf `sld.exe`), `sld validate`, `sld list-components -v`, `sld schema -o sld.schema.json`,
  `sld --plugin modul …`. Optionen und Python-API siehe [reference.md](reference.md) bzw. `README.md`.
- Fehlermeldungen haben das Format `datei:zeile: FEHLER [E007] Knoten 'x': …` – Code in der
  Tabelle in [reference.md](reference.md) nachschlagen und die Ursache konkret erklären.
- Bei Unsicherheit nicht raten: `sld list-components -v` ausführen oder eine Testdatei mit
  `sld validate` prüfen.

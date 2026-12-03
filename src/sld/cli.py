"""Kommandozeile: sld render | batch | validate | list-components | schema.

Ohne Argumente (z. B. Doppelklick auf die gebaute ``sld.exe``) werden alle
Konfigurationen aus ``Configs`` nach ``Outputs`` neben der Programmdatei
gerendert, siehe :func:`default_batch_dirs`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from sld.schema.issues import ConfigError, Issue

EXIT_OK, EXIT_INVALID, EXIT_USAGE = 0, 1, 2


def _print_issues(issues: list[Issue]) -> None:
    for i in issues:
        print(i.format(), file=sys.stderr)


def _load_and_validate(path: str, strict: bool):
    from sld.io import load
    from sld.schema import validate

    diagram = load(path)
    issues = validate(diagram)
    errors = [i for i in issues if i.is_error or strict]
    return diagram, issues, errors


def cmd_validate(args) -> int:
    _, issues, errors = _load_and_validate(args.config, args.strict)
    _print_issues(issues)
    n_err = sum(i.is_error for i in issues)
    n_warn = len(issues) - n_err
    print(f"{args.config}: {'ungültig' if errors else 'gültig'} ({n_err} Fehler, {n_warn} Warnungen)")
    return EXIT_INVALID if errors else EXIT_OK


CONFIG_SUFFIXES = (".yaml", ".yml", ".json", ".toml")
DEFAULT_CONFIG_DIR = "Configs"
DEFAULT_OUTPUT_DIR = "Outputs"


def is_frozen() -> bool:
    """True in der mit PyInstaller gebauten Programmdatei."""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Verzeichnis der Programmdatei (gebaute exe), sonst das Arbeitsverzeichnis."""
    return Path(sys.executable).resolve().parent if is_frozen() else Path.cwd()


def default_batch_dirs() -> tuple[Path, Path]:
    base = app_dir()
    return base / DEFAULT_CONFIG_DIR, base / DEFAULT_OUTPUT_DIR


def find_configs(folder: Path) -> list[Path]:
    """Alle Konfigurationsdateien unterhalb von ``folder`` (rekursiv, ohne JSON-Schemas)."""
    out = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in CONFIG_SUFFIXES:
            continue
        if p.name.lower().endswith(".schema.json") or any(part.startswith(".") for part in p.relative_to(folder).parts):
            continue
        out.append(p)
    return out


def cmd_batch(args) -> int:
    from sld.io import load
    from sld.render import render
    from sld.schema import validate

    default_in, default_out = default_batch_dirs()
    src = Path(args.input) if args.input else default_in
    dst = Path(args.output) if args.output else (src.parent / DEFAULT_OUTPUT_DIR if args.input else default_out)
    formats = list(dict.fromkeys(args.format or ["pdf"]))

    if not src.is_dir():
        if args.input:
            print(f"Eingabeordner nicht gefunden: {src}", file=sys.stderr)
            return EXIT_USAGE
        src.mkdir(parents=True, exist_ok=True)
    configs = find_configs(src)
    if not configs:
        print(f"Keine Konfigurationen ({', '.join(CONFIG_SUFFIXES)}) in {src} gefunden.")
        return EXIT_OK

    # gleiche Namen mit unterschiedlicher Endung (a.yaml, a.json) nicht überschreiben
    stems: dict[Path, int] = {}
    for c in configs:
        key = c.relative_to(src).with_suffix("")
        stems[key] = stems.get(key, 0) + 1

    print(f"Eingabe: {src}\nAusgabe: {dst}\n")
    failed = 0
    for cfg in configs:
        rel = cfg.relative_to(src)
        stem = rel.with_suffix("")
        if stems[stem] > 1:
            stem = stem.with_name(f"{stem.name}_{cfg.suffix.lstrip('.').lower()}")
        try:
            diagram = load(cfg)
            issues = validate(diagram)
        except ConfigError as exc:
            issues, diagram = exc.issues, None
        _print_issues(issues)
        if diagram is None or any(i.is_error or args.strict for i in issues):
            print(f"FEHLER  {rel}: nicht gerendert")
            failed += 1
            continue
        written = []
        for fmt in formats:
            out = dst / stem.with_suffix(f".{fmt}")
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                layout = render(diagram, out, fmt=fmt, theme=args.theme, dpi=args.dpi, paper=args.paper, orientation=args.orientation)
            except Exception as exc:  # noqa: BLE001 - eine defekte Datei soll den Lauf nicht abbrechen
                print(f"FEHLER  {rel}: {exc}", file=sys.stderr)
                failed += 1
                break
            if fmt == formats[0]:
                for w in layout.warnings:
                    w.filename = w.filename or str(cfg)
                _print_issues(layout.warnings)
            written.append(out.relative_to(dst).as_posix())
        else:
            print(f"OK      {rel} -> {', '.join(written)}")
    ok = len(configs) - failed
    print(f"\n{ok} von {len(configs)} Konfigurationen gerendert" + (f", {failed} fehlerhaft." if failed else "."))
    return EXIT_INVALID if failed else EXIT_OK


def _add_render_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--theme", choices=["din", "simple"], help="überschreibt diagram.theme")
    p.add_argument("--paper", choices=["auto", "A5", "A4", "A3", "none"], help="Blattformat, überschreibt diagram.paper")
    p.add_argument(
        "--orientation", choices=["auto", "landscape", "portrait"], help="Ausrichtung, überschreibt diagram.orientation"
    )
    p.add_argument("--dpi", type=int, default=200, help="Auflösung für PNG")
    p.add_argument("--strict", action="store_true", help="Warnungen wie Fehler behandeln")


def cmd_render(args) -> int:
    from sld.render import render

    diagram, issues, errors = _load_and_validate(args.config, args.strict)
    _print_issues(issues)
    if errors:
        print("Abbruch: Konfiguration enthält Fehler.", file=sys.stderr)
        return EXIT_INVALID
    fmt = args.format
    if args.output:
        out = Path(args.output)
        suffix = out.suffix.lstrip(".").lower()
        if fmt and suffix and suffix != fmt:
            print(f"--format {fmt} passt nicht zur Dateiendung '.{suffix}'", file=sys.stderr)
            return EXIT_USAGE
        fmt = fmt or suffix or "svg"
        if not out.suffix:
            out = out.with_suffix(f".{fmt}")
    else:
        fmt = fmt or "svg"
        out = Path(args.config).with_suffix(f".{fmt}")
    layout = render(diagram, out, fmt=fmt, theme=args.theme, dpi=args.dpi, paper=args.paper, orientation=args.orientation)
    _print_issues(layout.warnings)
    sheet = f"{layout.paper}, " if layout.paper else ""
    print(f"geschrieben: {out} ({sheet}{layout.width:.0f} × {layout.height:.0f} mm)")
    return EXIT_OK


def cmd_list(args) -> int:
    from sld.components import components

    common = {"id", "type", "name", "label", "order", "pos", "note"}
    for name, cls in components().items():
        print(f"{name:<20} {cls.kind.value:<9} {cls.title}")
        if args.verbose:
            for fname, f in cls.model_fields.items():
                if fname in common:
                    continue
                req = "*" if f.is_required() else " "
                print(f"    {req}{fname:<20} {f.description or ''}")
    if args.verbose:
        print("\n* = Pflichtfeld. Gemeinsame Felder aller Komponenten: " + ", ".join(sorted(common)))
    return EXIT_OK


def json_schema() -> dict:
    from sld.schema import file_model

    schema = file_model().model_json_schema(by_alias=True)
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["title"] = "sld – Einlinienschaltplan"
    schema.setdefault("properties", {})["$schema"] = {"type": "string"}
    return schema


def cmd_schema(args) -> int:
    text = json.dumps(json_schema(), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"geschrieben: {args.output}")
    else:
        sys.stdout.write(text)
    return EXIT_OK


def app_version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("sld")
    except PackageNotFoundError:
        return "unbekannt"


def _pause() -> None:
    try:
        input("\nZum Beenden Enter drücken …")
    except (EOFError, KeyboardInterrupt):
        pass


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sld", description="Einlinienschaltplan-Generator")
    p.add_argument("--version", action="version", version=f"%(prog)s {app_version()}")
    p.add_argument("--plugin", action="append", default=[], metavar="MODUL", help="Python-Modul mit zusätzlichen Komponenten laden")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="Schaltplan zeichnen")
    r.add_argument("config", help="Konfiguration (.yaml/.yml/.json/.toml)")
    r.add_argument("-o", "--output", help="Ausgabedatei (Vorgabe: <config>.svg)")
    r.add_argument("--format", choices=["svg", "png", "pdf"])
    _add_render_options(r)
    r.set_defaults(func=cmd_render)

    b = sub.add_parser(
        "batch",
        help="alle Konfigurationen eines Ordners rendern",
        description="Rendert alle .yaml/.yml/.json/.toml-Dateien eines Ordners (rekursiv). "
        f"Ohne Angaben: '{DEFAULT_CONFIG_DIR}' -> '{DEFAULT_OUTPUT_DIR}' neben der Programmdatei "
        "(bzw. im Arbeitsverzeichnis). Das ist auch das Verhalten beim Doppelklick auf sld.exe.",
    )
    b.add_argument("input", nargs="?", help=f"Eingabeordner (Vorgabe: {DEFAULT_CONFIG_DIR})")
    b.add_argument(
        "-o", "--output", help=f"Ausgabeordner (Vorgabe: {DEFAULT_OUTPUT_DIR} neben dem Eingabeordner)"
    )
    b.add_argument(
        "--format", action="append", choices=["svg", "png", "pdf"],
        help="Ausgabeformat, mehrfach angebbar (Vorgabe: pdf)",
    )
    _add_render_options(b)
    b.set_defaults(func=cmd_batch)

    v = sub.add_parser("validate", help="Konfiguration prüfen")
    v.add_argument("config")
    v.add_argument("--strict", action="store_true", help="Warnungen wie Fehler behandeln")
    v.set_defaults(func=cmd_validate)

    lc = sub.add_parser("list-components", help="verfügbare Komponenten anzeigen")
    lc.add_argument("-v", "--verbose", action="store_true", help="Parameter mit anzeigen")
    lc.set_defaults(func=cmd_list)

    s = sub.add_parser("schema", help="JSON-Schema für Editoren exportieren")
    s.add_argument("-o", "--output", help="Zieldatei (Vorgabe: stdout)")
    s.set_defaults(func=cmd_schema)
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv and is_frozen():
        # Doppelklick auf die exe: Standardordner verarbeiten, Fenster offen halten
        code = main(["batch"])
        if sys.stdin is not None and sys.stdin.isatty():
            _pause()
        return code
    args = build_parser().parse_args(argv)
    from sld.components import load_plugin

    try:
        for mod in args.plugin:
            load_plugin(mod)
    except ImportError as exc:
        print(f"Plugin nicht ladbar: {exc}", file=sys.stderr)
        return EXIT_USAGE
    try:
        return args.func(args)
    except ConfigError as exc:
        _print_issues(exc.issues)
        return EXIT_INVALID


if __name__ == "__main__":
    sys.exit(main())

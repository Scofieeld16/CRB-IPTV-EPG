#!/usr/bin/env python3
"""Patch a locally downloaded Ugeen M3U with programme-confirmed tvg-id aliases.

The source playlist is never uploaded. Only the generated local file contains
stream URLs and should remain private.
"""
from __future__ import annotations
import argparse, csv, re, sys, unicodedata
from pathlib import Path

BAD_LEGACY_ID = "aljazeeradocumentary.qa"
PRIMARY_EPG = "https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/sources.json"


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).casefold()
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("ᴴ", "h").replace("ᴰ", "d")
    return re.sub(r"[^\w]+", " ", text, flags=re.UNICODE).strip()


def load_map(path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name, tvg_id = row["playlist_name"].strip(), row["tvg_id"].strip()
            # Only apply high-confidence aliases from the active, programme-confirmed map.
            if not name or not tvg_id or row.get("confidence", "").strip().lower() != "high":
                continue
            key = norm(name)
            if key in mapping and mapping[key] != tvg_id:
                raise ValueError(f"Ambiguous alias in channels-map.csv: {name}")
            mapping[key] = tvg_id
    return mapping


def set_attr(line: str, key: str, value: str) -> str:
    pat = re.compile(rf'\b{re.escape(key)}="[^"]*"')
    repl = f'{key}="{value}"'
    if pat.search(line):
        return pat.sub(repl, line, count=1)
    # Insert into the EXTINF metadata section without changing its duration.
    if "," not in line:
        raise ValueError("Malformed EXTINF line: missing title separator")
    meta, title = line.split(",", 1)
    return f"{meta} {repl},{title}"


def patch(source: Path, destination: Path, map_path: Path) -> tuple[int, int, int]:
    mapping = load_map(map_path)
    lines = source.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    if not lines or not lines[0].startswith("#EXTM3U"):
        raise ValueError("Input does not start with #EXTM3U")
    # Keep the playlist single-source compatible; CRB IPTV reads all sources from sources.json.
    header = re.sub(r'\s*x-tvg-url="[^"]*"', '', lines[0])
    lines[0] = f'{header} x-tvg-url="https://raw.githubusercontent.com/iimnm/arabic-epg/output/guide.xml.gz"'
    mapped = unmapped = corrected_legacy = 0
    for i, line in enumerate(lines):
        if not line.startswith("#EXTINF:") or "," not in line:
            continue
        title = line.split(",", 1)[1].strip()
        target = mapping.get(norm(title))
        current = re.search(r'\btvg-id="([^"]*)"', line)
        current_id = current.group(1) if current else ""
        if target:
            if current_id != target:
                line = set_attr(line, "tvg-id", target)
            mapped += 1
        else:
            # This specific ID was repeated incorrectly across 29 unrelated channels in the supplied file.
            if current_id == BAD_LEGACY_ID:
                line = set_attr(line, "tvg-id", "")
                corrected_legacy += 1
            unmapped += 1
        lines[i] = line
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return mapped, unmapped, corrected_legacy


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path,help="Local Ugeen M3U file")
    ap.add_argument("output",type=Path,help="Patched M3U output (keep private)")
    ap.add_argument("--map",type=Path,default=Path(__file__).resolve().parents[1]/"channels-map-active.csv")
    args=ap.parse_args()
    try:
        mapped,unmapped,legacy=patch(args.input,args.output,args.map)
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr); return 2
    print(f"Patched: {mapped} entries mapped to XMLTV IDs")
    print(f"Unmapped entries left without an ID: {unmapped}")
    print(f"Incorrect legacy IDs cleared: {legacy}")
    print(f"Private output written to: {args.output}")
    return 0
if __name__=="__main__": raise SystemExit(main())

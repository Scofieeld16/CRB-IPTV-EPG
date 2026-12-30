#!/usr/bin/env python3
"""Build the app-facing EPG configuration from IDs proven to have programmes."""
from __future__ import annotations
import csv, json, re, unicodedata
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def norm(text: str) -> str:
    text = unicodedata.normalize('NFKD', text).casefold().replace('ᴴ', 'h').replace('ᴰ', 'd')
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'[^\w]+', ' ', text, flags=re.UNICODE).strip()

coverage_path = ROOT / 'reports' / 'coverage.json'
if not coverage_path.exists():
    raise SystemExit('Missing reports/coverage.json; run scripts/validate_sources.py first.')
coverage = json.loads(coverage_path.read_text(encoding='utf-8'))
covered = set(coverage.get('coveredIds', []))
if not covered:
    raise SystemExit('Coverage report has no coveredIds; refusing to publish an empty active map.')
with (ROOT / 'channels-map.csv').open(encoding='utf-8-sig', newline='') as f:
    all_rows = list(csv.DictReader(f))
if not all_rows:
    raise SystemExit('channels-map.csv is empty.')
headers = list(all_rows[0].keys())
active_rows = [r for r in all_rows if r.get('tvg_id', '').strip() in covered and r.get('confidence', '').strip().lower() == 'high']
pending_rows = [r for r in all_rows if r not in active_rows]
if len(active_rows) != 89:
    # Do not hard-code the expected count; the report can evolve. Only reject
    # a suspicious empty or over-broad result.
    if len(active_rows) < 1 or len(active_rows) > len(all_rows):
        raise SystemExit(f'Unexpected active alias count: {len(active_rows)}')

sources_all = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
source_coverage = {s['id']: s for s in coverage.get('sources', [])}
active_sources = []
pending_sources = []
for source in sources_all.get('sources', []):
    stats = source_coverage.get(source['id'], {})
    if stats.get('ok') and int(stats.get('mappedIdsCovered', 0)) > 0:
        active_sources.append(source)
    else:
        pending_sources.append(source)
if not active_sources:
    raise SystemExit('No active source has confirmed mapped programme coverage; refusing to publish.')

# CSV consumed by the private M3U patcher: only confirmed IDs are enabled.
with (ROOT / 'channels-map-active.csv').open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader(); writer.writerows(active_rows)
with (ROOT / 'channels-map-pending.csv').open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader(); writer.writerows(pending_rows)

aliases = {}
for row in active_rows:
    key = norm(row['playlist_name'])
    value = {'tvgId': row['tvg_id'], 'source': row['source'], 'confidence': row['confidence'], 'displayName': row['playlist_name']}
    if key in aliases and aliases[key]['tvgId'] != value['tvgId']:
        raise SystemExit(f'Ambiguous active alias: {row["playlist_name"]}')
    aliases[key] = value
now = datetime.now(timezone.utc).isoformat()
active_map = {
    'schema': 1, 'generatedAt': now, 'normalization': 'Unicode NFKD, case-fold, remove combining marks, collapse non-word characters',
    'activeOnly': True, 'activeAliasCount': len(aliases), 'activeIdCount': len(set(row['tvg_id'] for row in active_rows)), 'programmeCoveredIdCount': len(covered), 'aliases': aliases
}
(ROOT / 'channels-map-active.json').write_text(json.dumps(active_map, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

active_manifest = {
    'schema': 1, 'generatedAt': now, 'activeOnly': True,
    'description': 'Only upstream XMLTV feeds with confirmed programme coverage for mapped CRB channel IDs.',
    'sources': sorted(active_sources, key=lambda s: s.get('priority', 100)),
    'mapping': 'channels-map-active.json'
}
(ROOT / 'sources-active.json').write_text(json.dumps(active_manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(ROOT / 'sources-pending.json').write_text(json.dumps({
    'schema': 1, 'generatedAt': now, 'description': 'Sources retained for later review; currently no confirmed mapped IDs with programme records.',
    'sources': pending_sources
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Active aliases: {len(aliases)} / {len(all_rows)}')
print(f'Active IDs with high-confidence aliases: {len(set(row["tvg_id"] for row in active_rows))}')
print(f'IDs with programmes in upstream feeds: {len(covered)}')
print('Active sources: ' + ', '.join(s['id'] for s in active_sources))
print('Pending sources: ' + (', '.join(s['id'] for s in pending_sources) or 'none'))
print(f'Pending aliases: {len(pending_rows)}')

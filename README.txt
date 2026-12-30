CRB IPTV — EPG Candidate Audit (read-only)
==========================================

Purpose
-------
Inspect the live XMLTV channel IDs, display names and programme counts in the
three public EPG sources, then look for exact-ID and plausible name matches for
the 10 IDs currently marked uncovered in reports/coverage.json.

The tool is deliberately read-only. It DOES NOT edit channels-map.json,
channels-map.csv, sources.json, playlists, or the application.

Requirements
------------
- Python 3.10+ (standard library only; no pip install required)
- Internet access to the three public XMLTV feed URLs

Install
-------
Extract this ZIP into the root of your local CRB-IPTV-EPG repository. It adds:
  scripts/audit_epg_candidates.py
  README.txt

Run from the repository root in PowerShell:
  python .\scripts\audit_epg_candidates.py

Expected output
---------------
  reports/candidate-audit.json
  reports/candidate-audit.csv

The JSON contains each source's parsed channel/programme totals and candidate
matches per target. The CSV is a concise candidate table.

Interpretation
--------------
- exact-id (score 100): source XMLTV channel ID exactly matches the target.
- exact-name (score 98): exact normalized display-name match; still review the
  channel identity and programme count before mapping.
- name-contains / fuzzy-name: suggestions only; do not automatically map them.
- programmeCount = 0 means the source lists the channel but currently has no
  programme entries for it.

After running, send reports/candidate-audit.json (or paste its contents). We
can then update only confirmed mappings and rerun the GitHub validation.

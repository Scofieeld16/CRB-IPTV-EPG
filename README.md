# CRB IPTV EPG map

This repository contains **only channel-name mappings and public XMLTV source URLs**. It intentionally does **not** contain the Ugeen playlist, stream URLs, tokens, usernames, passwords, or copies of upstream programme data.

## Upstream EPG feeds

The repository retains all candidate sources in `sources.json`. The validation workflow publishes an app-facing `sources-active.json` containing only feeds that currently return programme records for at least one mapped CRB channel ID. It also publishes `channels-map-active.json` and `channels-map-active.csv`, limited to programme-covered IDs with high-confidence channel aliases. Medium-confidence aliases and mappings without programme records stay in `channels-map-pending.csv`; feeds without confirmed mapped coverage stay in `sources-pending.json`.

The active CRB app reads these XMLTV feeds directly and merges them locally, in source-priority order:

| Source | Stable XMLTV URL | Update cadence described by upstream |
|---|---|---|
| Arabic EPG | `https://raw.githubusercontent.com/iimnm/arabic-epg/output/guide.xml.gz` | Daily |
| beIN Sports MENA | `https://al7omed.github.io/bein-epg/guide.xml` | Every 12 hours |
| Teleonline | `https://teleonline.github.io/epg/epg.xml.gz` | Daily |

The full candidate URLs are in `sources.json`; the app-facing active subset is in `sources-active.json`. CRB fetches the upstream feeds directly and stores the resulting guide locally; this project does not republish upstream XMLTV programme data.

## Ugeen playlist: patch locally

The Ugeen M3U must **never** be committed to this public repository because its stream URLs may contain account tokens.

1. Save the downloaded Ugeen **Plus** playlist locally, for example `tv_channels_Ugeen_VIP4ejdox_plus.m3u`.
2. Run:

   ```powershell
   py -3 scripts/patch_m3u.py "C:\path\tv_channels_Ugeen_VIP4ejdox_plus.m3u" "$env:USERPROFILE\Downloads\CRB_Ugeen_Patched.m3u"
   ```

3. Use the resulting private file only on your own devices. The script adds/corrects `tvg-id` only for high-confidence aliases in `channels-map-active.csv`, adds the primary Arabic EPG URL to the M3U header, and leaves pending/unknown channels unmapped rather than assigning a false ID.

The output M3U contains the original stream URLs; **do not upload it to GitHub or share it publicly**.

## Current Ugeen Plus findings

The supplied Ugeen Plus playlist contained 881 `#EXTINF` records (including decorative group separators); 851 were non-decorative channel entries. 29 entries had a non-empty `tvg-id`, but those 29 all used the same `aljazeeradocumentary.qa` identifier. That ID is not valid for unrelated beIN Sports channels. The full candidate map contains 99 aliases across 71 IDs. The current validation run confirms 89 aliases across 61 IDs with programme entries. The app-facing map activates only high-confidence aliases: 82 aliases across 54 IDs. Seven medium-confidence OSN/generic aliases and ten aliases without programme entries remain pending rather than being applied automatically. Teleonline remains pending because no currently mapped ID was found in its programme records. A local dry run matched 93 playlist entries (including repeated HD/SD/H265 variants) to verified IDs and left the rest unmapped rather than guessing. `beIN SPORTS FRENCH 1` remains unmapped because no matching ID was confirmed.

`channel-inventory.csv` lists the current channel display names and occurrence counts only; it contains no stream URLs.

## Validation report

GitHub Actions checks all public XMLTV feeds daily and validates which mapped IDs actually receive programme entries. The report is written to `reports/coverage.json`.

## Use in CRB IPTV

Once this repository is created under `Scofieeld16/CRB-IPTV-EPG`, CRB can load:

- Active mapping JSON for the app: `https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/channels-map-active.json`
- Active source manifest: `https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/sources-active.json`
- Full review map: `channels-map.json` / `channels-map.csv`
- Pending aliases and feeds: `channels-map-pending.csv` / `sources-pending.json`

CRB must merge the XMLTV sources on-device (or in a private backend), matching the M3U's `tvg-id` to XMLTV `<channel id>`. For channels without `tvg-id`, it may consult the name map.

## Upstream attribution

- `iiMNM/arabic-epg`: https://github.com/iiMNM/arabic-epg
- `al7omed/bein-epg`: https://github.com/al7omed/bein-epg
- `teleonline/epg`: https://github.com/teleonline/epg

These links remain the data providers. Check each provider's terms before redistributing their XMLTV programme data. This project stores links and mapping metadata only.

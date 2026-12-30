# CRB IPTV EPG map

This repository contains **only channel-name mappings and public XMLTV source URLs**. It intentionally does **not** contain the Ugeen playlist, stream URLs, tokens, usernames, passwords, or copies of upstream programme data.

## Upstream EPG feeds

The CRB app can read these XMLTV feeds directly and merge them locally, in source-priority order:

| Source | Stable XMLTV URL | Update cadence described by upstream |
|---|---|---|
| Arabic EPG | `https://raw.githubusercontent.com/iimnm/arabic-epg/output/guide.xml.gz` | Daily |
| beIN Sports MENA | `https://al7omed.github.io/bein-epg/guide.xml` | Every 12 hours |
| Teleonline | `https://teleonline.github.io/epg/epg.xml.gz` | Daily |

The URLs and source metadata are in `sources.json`. CRB should fetch the feeds directly; this project does not republish the upstream XMLTV files.

## Ugeen playlist: patch locally

The Ugeen M3U must **never** be committed to this public repository because its stream URLs may contain account tokens.

1. Save the downloaded Ugeen **Plus** playlist locally, for example `tv_channels_Ugeen_VIP4ejdox_plus.m3u`.
2. Run:

   ```powershell
   py -3 scripts/patch_m3u.py "C:\path\tv_channels_Ugeen_VIP4ejdox_plus.m3u" "$env:USERPROFILE\Downloads\CRB_Ugeen_Patched.m3u"
   ```

3. Use the resulting private file only on your own devices. The script adds/corrects `tvg-id` for high-confidence aliases only, adds the primary Arabic EPG URL to the M3U header, and leaves medium-confidence/unknown channels unmapped rather than assigning a false ID.

The output M3U contains the original stream URLs; **do not upload it to GitHub or share it publicly**.

## Current Ugeen Plus findings

The supplied Ugeen Plus playlist contained 881 `#EXTINF` records (including decorative group separators); 851 were non-decorative channel entries. 29 entries had a non-empty `tvg-id`, but those 29 all used the same `aljazeeradocumentary.qa` identifier. That ID is not valid for unrelated beIN Sports channels. The draft map contains 99 aliases across 71 candidate IDs: 92 high-confidence aliases are applied automatically, while 7 medium-confidence OSN/generic aliases are kept for review and are not automatically written to the M3U. A local dry run matched 93 playlist entries (including repeated HD/SD/H265 variants) to verified IDs and left the rest unmapped rather than guessing. `beIN SPORTS FRENCH 1` remains unmapped because no matching ID was confirmed.

`channel-inventory.csv` lists the current channel display names and occurrence counts only; it contains no stream URLs.

## Validation report

GitHub Actions checks all public XMLTV feeds daily and validates which mapped IDs actually receive programme entries. The report is written to `reports/coverage.json`.

## Use in CRB IPTV

Once this repository is created under `Scofieeld16/CRB-IPTV-EPG`, CRB can load:

- Mapping CSV: `https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/channels-map.csv`
- Mapping JSON for the app: `https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/channels-map.json`
- Source manifest: `https://raw.githubusercontent.com/Scofieeld16/CRB-IPTV-EPG/main/sources.json`

CRB must merge the XMLTV sources on-device (or in a private backend), matching the M3U's `tvg-id` to XMLTV `<channel id>`. For channels without `tvg-id`, it may consult the name map.

## Upstream attribution

- `iiMNM/arabic-epg`: https://github.com/iiMNM/arabic-epg
- `al7omed/bein-epg`: https://github.com/al7omed/bein-epg
- `teleonline/epg`: https://github.com/teleonline/epg

These links remain the data providers. Check each provider's terms before redistributing their XMLTV programme data. This project stores links and mapping metadata only.

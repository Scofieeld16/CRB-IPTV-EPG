#!/usr/bin/env python3
"""Export the CSV channel aliases in a compact JSON format for CRB IPTV."""
import csv, json, unicodedata, re
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def norm(text):
    text=unicodedata.normalize('NFKD',text).casefold().replace('ᴴ','h').replace('ᴰ','d')
    text=''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'[^\w]+',' ',text,flags=re.UNICODE).strip()
with (ROOT/'channels-map.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
aliases={}
for r in rows:
    aliases[norm(r['playlist_name'])]={
        'tvgId':r['tvg_id'], 'source':r['source'], 'confidence':r['confidence'],
        'displayName':r['playlist_name']
    }
out={
    'schema':1,
    'generatedAt':datetime.now(timezone.utc).isoformat(),
    'normalization':'Unicode NFKD, case-fold, remove combining marks, collapse non-word characters',
    'aliasCount':len(aliases),
    'aliases':aliases
}
(ROOT/'channels-map.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f"Exported {len(aliases)} channel aliases")

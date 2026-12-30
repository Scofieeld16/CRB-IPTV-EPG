#!/usr/bin/env python3
"""Check upstream XMLTV endpoints and report mapping coverage without mirroring EPG data."""
from __future__ import annotations
import csv, gzip, json, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
USER_AGENT="CRB-IPTV-EPG-source-validator/1.0"

def fetch_xml(url: str):
    req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT,"Accept":"application/xml,text/xml,*/*"})
    with urllib.request.urlopen(req,timeout=90) as response:
        data=response.read()
        status=response.status
    if data[:2] == b"\x1f\x8b": data=gzip.decompress(data)
    root=ET.fromstring(data)
    if root.tag != "tv": raise ValueError(f"Unexpected XMLTV root: {root.tag}")
    channels={c.attrib.get("id","") for c in root.findall("channel") if c.attrib.get("id")}
    programmes={}
    for p in root.findall("programme"):
        cid=p.attrib.get("channel","")
        if cid: programmes[cid]=programmes.get(cid,0)+1
    return {"httpStatus":status,"channels":len(channels),"programmes":sum(programmes.values()),"channelIds":channels,"programmeCounts":programmes}

def main():
    sources=json.loads((ROOT/"sources.json").read_text(encoding="utf-8"))["sources"]
    with (ROOT/"channels-map.csv").open(encoding="utf-8-sig",newline="") as f:
        mapped=list(csv.DictReader(f))
    ids={r["tvg_id"].strip() for r in mapped if r.get("tvg_id","").strip()}
    report={"generatedAt":datetime.now(timezone.utc).isoformat(),"mappedAliases":len(mapped),"mappedIds":len(ids),"sources":[],"coveredIds":[],"uncoveredIds":[]}
    all_counts={}
    failures=[]
    for src in sorted(sources,key=lambda x:x.get("priority",100)):
        item={"id":src["id"],"name":src["name"],"url":src["url"]}
        try:
            result=fetch_xml(src["url"])
            item.update({"ok":True,"httpStatus":result["httpStatus"],"channelCount":result["channels"],"programmeCount":result["programmes"],"mappedIdsCovered":len(ids & result["channelIds"])})
            for cid,count in result["programmeCounts"].items():
                # Count is only a coverage check; source order gives preferred source.
                all_counts.setdefault(cid,0); all_counts[cid]+=count
        except Exception as exc:
            item.update({"ok":False,"error":f"{type(exc).__name__}: {exc}"}); failures.append(src["id"])
        report["sources"].append(item)
    covered={cid for cid,count in all_counts.items() if count>0 and cid in ids}
    report["coveredIds"]=sorted(covered)
    report["uncoveredIds"]=sorted(ids-covered)
    report["coveredAliasCount"]=sum(1 for r in mapped if r["tvg_id"] in covered)
    report["uncoveredAliasCount"]=sum(1 for r in mapped if r["tvg_id"] not in covered)
    out=ROOT/"reports"/"coverage.json"; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:report[k] for k in ["mappedAliases","mappedIds","coveredIds","uncoveredIds","coveredAliasCount","uncoveredAliasCount"]},ensure_ascii=False,indent=2))
    if all(not s.get("ok") for s in report["sources"]): return 2
    return 0
if __name__=="__main__": raise SystemExit(main())

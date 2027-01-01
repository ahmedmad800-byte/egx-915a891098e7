import json,re,sys
code=open("index.html",encoding="utf-8").read()
m=re.search(r"const SECMED=\{(.*?)\};",code,re.S).group(1)
ents=re.findall(r"'([^']+)':\{v:([0-9.]+),n:(\d+),(?:mm:\[[^\]]*\],)?s:'([^']+)'",m)
d=json.load(open("sector_pe_members.json")); sec=d["sectors"]
bad=[]
for ar,v,n,en in ents:
    e=sec.get(en)
    if not e: bad.append((ar,en,"missing")); continue
    cnt=e.get("members_count", len(e.get("members") or []))
    if abs(e["median"]-float(v))>1e-9: bad.append((ar,en,"median",e["median"],v))
    if cnt!=int(n): bad.append((ar,en,"count",cnt,n))
mk=re.search(r"SECMKT=\{v:([0-9.]+),n:(\d+)",code)
if mk and (abs(float(mk.group(1))-d["market_median"])>1e-9 or int(mk.group(2))!=d["market_members"]):
    bad.append(("MARKET",mk.group(1),mk.group(2),d["market_median"],d["market_members"]))
print("OK" if not bad else "MISMATCH "+str(bad)); sys.exit(0 if not bad else 1)

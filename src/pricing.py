"""Immutable tariff snapshots. Rates are strings, per million tokens."""
from datetime import timedelta, timezone, datetime
from decimal import Decimal

CN=timezone(timedelta(hours=8))
MILLION=Decimal(10**6)
SOURCES={"CNY":"https://api-docs.deepseek.com/zh-cn/quick_start/pricing/",
         "USD":"https://api-docs.deepseek.com/quick_start/pricing/"}
# Effective from observation for local estimates. Never extrapolate backwards.
CATALOG=[
    dict(provider="deepseek",version="ds-20261215",updated="2026-12-15",
         start="2026-12-15T00:00:00+08:00",sources=SOURCES,calendar="cn",
         rates={
             # Each tuple is cache hit, cache miss (ordinary input), output.
             "deepseek-flash":{
                 "CNY":{"off":("0.02","1","4"),"peak":("0.04","2","8")},
                 "USD":{"off":("0.003","0.15","0.6"),"peak":("0.006","0.3","1.2")}},
             "deepseek-v4-pro":{
                 "CNY":{"off":("0.15","4.5","13.5"),"peak":("0.30","9","27")},
                 "USD":{"off":("0.022","0.66","1.98"),"peak":("0.044","1.32","3.96")}}
         })
]
# 2026 coverage starts after the final October holiday.
HOLIDAYS={2026:(),2027:((101,103),(205,213),(403,405),(501,505),(609,609),(915,915),(1001,1007))}


def band_at(when):
    t=when.astimezone(CN)
    if t.weekday()>=5 or not (9<=t.hour<12 or 14<=t.hour<18):
        return "off"
    if t.year not in HOLIDAYS:
        return None
    return "off" if any(a<=t.month*100+t.day<=b for a,b in HOLIDAYS[t.year]) else "peak"


def quote(provider,model,when,counts,catalog=None):
    if when.tzinfo is None:raise ValueError("Timezone required")
    versions=(v for v in (CATALOG if catalog is None else catalog)
              if v["provider"]==provider and datetime.fromisoformat(v["start"])<=when)
    version=max(versions,key=lambda v:datetime.fromisoformat(v["start"]),default=None)
    if not version or model not in version["rates"]:return None,None,{}
    band=band_at(when) if version["calendar"]=="cn" else "flat"
    costs={}
    if band and all(i is not None for i in counts):
        for currency,table in version["rates"][model].items():
            if band in table:
                total=sum(Decimal(rate)*n for rate,n in zip(table[band],counts,strict=True))
                costs[currency]=str(total/MILLION)
    return version["version"],band,costs

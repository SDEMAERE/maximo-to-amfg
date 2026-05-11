import json
import httpx
from src.config import settings

# Check all exposed fields
r = httpx.get(
    f"{settings.maximo_base_url}/api/os/CXPOAMFG",
    headers={"apikey": settings.maximo_api_key, "Accept": "application/json"},
    params={"oslc.select": "*", "oslc.pageSize": "1", "lean": "1"},
    timeout=30,
    verify=False,
)
members = r.json().get("member", [])
if members:
    m = members[0]
    print("TOP-LEVEL:", sorted(k for k in m if not k.startswith("_") and k not in ("href", "poline_collectionref")))
    print("POLINE:   ", sorted(k for k in m.get("poline", [{}])[0] if not k.startswith("_") and k not in ("href", "localref")))

tests = [
    ("status filter",        'status="APPR"'),
    ("receiptscomplete=0",   "receiptscomplete=0"),
    ("full combined filter", 'siteid in ["VCT","VCG"] and vendor in ["121574","777776"] and status="APPR" and receiptscomplete=0'),
]
print()
for label, where in tests:
    r2 = httpx.get(
        f"{settings.maximo_base_url}/api/os/CXPOAMFG",
        headers={"apikey": settings.maximo_api_key, "Accept": "application/json"},
        params={"oslc.select": "*", "oslc.pageSize": "2", "lean": "1", "oslc.where": where},
        timeout=30,
        verify=False,
    )
    data = r2.json()
    err = data.get("Error", {}).get("message", "")
    cnt = len(data.get("member", []))
    print(f"[{r2.status_code}] {label}: {cnt} record(s)  error={err!r}")

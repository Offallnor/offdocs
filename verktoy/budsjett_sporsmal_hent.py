#!/usr/bin/env python3
"""
Henter nye svar på budsjettspørsmål fra regjeringen.no og legger inn svarene som er forelagt
departementene i budsjett.json.

Bruk:
    python3 verktoy/budsjett_sporsmal_hent.py              rundene for de to siste budsjettårene
    python3 verktoy/budsjett_sporsmal_hent.py --aar 2027   alle runder for ett budsjettår

Svarsidene (én per runde: statsbudsjettet og revidert nasjonalbudsjett) står i budsjett/sporsmal-sider.tsv.
Nye svarsider finnes i nettstedskartet til regjeringen.no og legges til der. Svarene hentes fra API-et
som svarsiden selv bruker (BudsjettSporsmalApi, 1 000 svar per side). Robots.txt på regjeringen.no
stenger /api/, men forvalteren av nettstedet har gitt skriftlig samtykke til at basen henter data derfra.

Svarene velges ut med verktoy/budsjett_sporsmal_json.py --forelagt: et svar legges inn når teksten sier at
spørsmålet er forelagt et av departementene (alle navnene i «departement» i budsjett.json). Kategori og
kapittel og post finnes bare i den interne lista og fylles ikke ut her, men blir ikke borte for svar som
allerede er lagt inn fra den. Rettede svar skrives på nytt.

API-et gir 403 (Cloudflare) fra noen nettverk. Jobben kjører derfor på GitHub.
"""
import csv
import datetime
import json
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from basekonfig import ROT  # noqa: E402
import budsjett_sporsmal_json as bsj  # noqa: E402

VERT = "www.regjeringen.no"
UA = "Mozilla/5.0 (budsjettbase; Offallnor/offdocs)"
API = "https://www.regjeringen.no/api/BudsjettSporsmalApi/GetBudsjettSporsmal"
KART = "https://www.regjeringen.no/globalassets/sitemap/sitemap.xml"
SVARSIDE = re.compile(r"^/no/statsbudsjett/(\d{4})/(rnb/)?[^/]*svar-pa-budsjettsporsmal[^/]*/id\d+/$", re.I)
PAUSE = 2
PER_SIDE = 1000


def hent(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    finally:
        time.sleep(PAUSE)


def nye_svarsider():
    """Legger svarsider fra nettstedskartet som mangler, til i budsjett/sporsmal-sider.tsv."""
    with open(bsj.SIDER, encoding="utf-8", newline="") as inn:
        rader = list(csv.DictReader(inn, delimiter="\t"))
    kjent = {(r["aar"], r["runde"]) for r in rader}
    nye = []
    for kart in re.findall(r"<loc>([^<]+)</loc>", hent(KART).decode("utf-8")):
        for loc in re.findall(r"<loc>([^<]+)</loc>", hent(kart).decode("utf-8")):
            m = SVARSIDE.match(urllib.parse.urlsplit(loc).path)
            if m:
                noekkel = (m.group(1), "rnb" if m.group(2) else "stb")
                if noekkel not in kjent:
                    kjent.add(noekkel)
                    nye.append({"aar": noekkel[0], "runde": noekkel[1], "side": loc})
    if nye:
        rader = sorted(rader + nye, key=lambda r: (r["aar"], r["runde"] != "stb"))
        with open(bsj.SIDER, "w", encoding="utf-8", newline="") as ut:
            w = csv.DictWriter(ut, fieldnames=["aar", "runde", "side"], delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rader)
    return nye


def svar(side):
    """Alle svar på svarsiden, som JSON-filer à 1 000 svar."""
    rot = re.search(r"/id(\d+)/?$", side).group(1)
    mappe, filer = Path(tempfile.mkdtemp()), []
    for nr in range(1, 50):
        q = urllib.parse.urlencode({"filterRootPageId": rot, "language": "no", "pagesize": PER_SIDE, "bq": "",
                                    "sort": "lastpublished", "page": nr})
        data = json.loads(hent(f"{API}?{q}"))
        liste = data["Result"]["List"]
        if not liste:
            break
        f = mappe / f"side-{nr}.json"
        f.write_text(json.dumps(liste, ensure_ascii=False), encoding="utf-8")
        filer.append(f)
        if len(liste) < PER_SIDE:
            break
    return filer


def departementer(oppsett):
    """Navnene slik de står i svarene, f.eks. «Arbeids- og inkluderingsdepartementet»."""
    return [d[0].upper() + d[1:] + "et" for o in oppsett for d in o["departement"]]


def main():
    i_dag = datetime.date.today()
    na = i_dag.year + 1 if i_dag.month >= 10 else i_dag.year
    aarene = [int(sys.argv[sys.argv.index("--aar") + 1])] if "--aar" in sys.argv else [na - 1, na]
    for r in nye_svarsider():
        print(f"Ny svarside: {r['aar']} {r['runde']} {r['side']}")
    oppsett = json.loads((ROT / "budsjett.json").read_text(encoding="utf-8"))["proposisjoner"]
    with open(bsj.SIDER, encoding="utf-8", newline="") as inn:
        runder = [r for r in csv.DictReader(inn, delimiter="\t") if int(r["aar"]) in aarene]
    for r in runder:
        filer = svar(r["side"])
        antall = sum(len(json.loads(f.read_text(encoding="utf-8"))) for f in filer)
        print(f"{r['aar']} {r['runde']}: {antall} publiserte svar fra alle departementer")
        if not filer:
            continue
        for dep in departementer(oppsett):
            print("  " + bsj.legg_inn(int(r["aar"]), r["runde"], None, filer, forelagt=dep))
    return 0


if __name__ == "__main__":
    sys.exit(main())

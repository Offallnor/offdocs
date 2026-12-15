#!/usr/bin/env python3
"""
Henter årets budsjettdokumenter fra regjeringen.no til budsjett/innboks/, så verktoy/budsjett_innboks.py
kan legge dem inn.

Bruk:
    python3 verktoy/budsjett_hent.py              siste budsjettår (fra oktober: neste år)
    python3 verktoy/budsjett_hent.py --aar 2026   et bestemt budsjettår

Dokumentene som hentes: Prop. 1 S for departementene i budsjett.json, Gul bok og Nasjonalbudsjettet.
Et dokument hentes bare når mappen for det mangler i budsjett/ÅR/ (prop-1-s-<kode>, gul-bok,
nasjonalbudsjettet). Ny versjon av et dokument som allerede ligger inne, må fortsatt lastes opp for hånd.

Lenkene finnes på siden «Dokumenter og pressemeldinger» under regjeringen.no/no/statsbudsjett/ÅR/, og
Word-fila på dokumentsiden. budsjett_innboks.py kjenner igjen dokumentet på forsiden, så filen beholder
navnet fra regjeringen.no. Robots.txt på regjeringen.no tillater disse sidene og /contentassets/, men ikke
/api/ og adresser med spørring, så de brukes ikke.

Navnene på filene som ble hentet, skrives til budsjett-hentet.txt, så jobben kan rydde bort filer som
ikke ble lagt inn (de skal ikke ligge i repoet).
"""

import datetime
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from basekonfig import ROT  # noqa: E402

VERT = "www.regjeringen.no"
UA = "Mozilla/5.0 (budsjettbase; Offallnor/offdocs)"
PAUSE = 2
MAKS_MB = 60
LISTE = ROT / "budsjett-hentet.txt"


def hent(url):
    if urllib.parse.urlsplit(url).hostname != VERT:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            if urllib.parse.urlsplit(r.geturl()).hostname != VERT:
                return None
            return r.read(MAKS_MB * 1024 * 1024 + 1)
    except Exception as e:  # noqa: BLE001
        print(f"  {type(e).__name__} {getattr(e, 'code', '')}: {url}", flush=True)
        return None
    finally:
        time.sleep(PAUSE)


def side(sti):
    data = hent(urllib.parse.urljoin(f"https://{VERT}/", sti))
    return data.decode("utf-8", "replace") if data else ""


def lenker(tekst):
    """(adresse, lenketekst) for alle lenker på siden, uten spørring."""
    ut = []
    for h, x in re.findall(r'<a[^>]+href="([^"?#]+)"[^>]*>(.*?)</a>', tekst, re.S):
        ut.append((h, html.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip()))
    return ut


def budsjettaar_na():
    i_dag = datetime.date.today()
    return i_dag.year + 1 if i_dag.month >= 10 else i_dag.year


def onsket(aar, oppsett):
    """[(mappe, kjennetegn for lenketeksten, adresse-mønster)] for dokumentene som mangler for året."""
    sesjon = f"{aar - 1}{aar}"
    prop = rf"^/no/dokumenter/prop\.-1-s-{sesjon}/"
    ut = []
    for o in oppsett:
        ut.append((o["mappe"], [d.lower() for d in o["departement"]], prop))
    ut.append(("gul-bok", ["gul bok"], prop))
    ut.append(("nasjonalbudsjettet", ["nasjonalbudsjett"], rf"^/no/dokumenter/meld\.-st\.-1-{sesjon}/"))
    return [x for x in ut if not (ROT / "budsjett" / str(aar) / x[0]).exists()]


def word_lenke(dokumentside):
    """Adressen til Word-fila på dokumentsiden (/contentassets/…/docx/…docx.docx)."""
    for h, _ in lenker(side(dokumentside)):
        if h.startswith("/contentassets/") and h.lower().endswith(".docx"):
            return urllib.parse.urljoin(f"https://{VERT}/", h)
    return None


def main():
    aar = int(sys.argv[sys.argv.index("--aar") + 1]) if "--aar" in sys.argv else budsjettaar_na()
    oppsett = json.loads((ROT / "budsjett.json").read_text(encoding="utf-8"))
    innboks = ROT / oppsett.get("innboks", "budsjett/innboks")
    mangler = onsket(aar, oppsett["proposisjoner"])
    hentet = []
    if not mangler:
        print(f"Budsjett {aar}: alle dokumentene ligger inne")
    else:
        forside = side(f"/no/statsbudsjett/{aar}/")
        dok = next((h for h, _ in lenker(forside) if re.match(rf"^/no/statsbudsjett/{aar}/dokumenter[^/]*/id\d+/$", h)), None)
        alle = lenker(side(dok)) if dok else []
        if not alle:
            print(f"Budsjett {aar}: fant ikke dokumentlista på regjeringen.no (ikke lagt fram ennå, eller siden er bygd opp annerledes enn fra 2025)")
        for mappe, kjennetegn, monster in mangler:
            treff = next((h for h, x in alle if re.match(monster, h) and any(k in x.lower() for k in kjennetegn)), None)
            if not treff:
                if alle:
                    print(f"  {mappe}: ikke funnet i dokumentlista")
                continue
            treff = re.sub(r"(/id\d+/)(?:id\d+/)+$", r"\1", treff)   # lenken kan ha id-en flere ganger
            url = word_lenke(treff)
            data = hent(url) if url else None
            navn = Path(urllib.parse.urlsplit(url).path).name if url else ""
            if not data or len(data) > MAKS_MB * 1024 * 1024 or not re.fullmatch(r"[A-Za-z0-9._-]+\.docx", navn):
                print(f"  {mappe}: fant ikke Word-fil på {treff}")
                continue
            innboks.mkdir(parents=True, exist_ok=True)
            (innboks / navn).write_bytes(data)
            hentet.append(navn)
            print(f"  {mappe}: {url} ({len(data) // 1024} kB)")
    LISTE.write_text("".join(n + "\n" for n in hentet), encoding="utf-8")
    print(f"Budsjett {aar}: {len(hentet)} Word-filer hentet")
    return 0


if __name__ == "__main__":
    sys.exit(main())

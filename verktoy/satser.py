#!/usr/bin/env python3
"""Holder budsjett/satser/grunnstonad.tsv og hjelpestonad.tsv à jour.

To kilder:

1. Forslaget til vedtak i Prop. 1 S (budsjett/ÅR/prop-1-s-aid/forslag-til-vedtak.md) har satsene
   for neste år (punkt 1a–1f grunnstønad, 2a–2d hjelpestønad). Mangler året i tabellen, legges det
   inn med merknaden «regjeringens forslag i Prop. 1 S». Rader som finnes, endres ikke herfra.
2. nav.no har satsene som gjelder nå (sidene for grunnstønad, hjelpestønad og forhøyet
   hjelpestønad, beløpene «Per år»). Raden for inneværende år kontrolleres mot dem:
   - like tall og merknaden er forslaget: merknaden byttes til at satsene er kontrollert mot nav.no
   - ulike tall: det åpnes en sak (driftsvarsel), fordi satsene kan være endret i løpet av året,
     og tabellen da skal ha gjennomsnittet for året. Tallene i tabellen endres ikke.
   - mangler raden: den legges inn med satsene fra nav.no.

Når tabellen endres, legges en linje til i budsjett-rapport.txt (commit-meldingen i budsjett-hent.yml).

Bruk:
    python3 verktoy/satser.py            # begge kildene, uten saker i GitHub
    python3 verktoy/satser.py --varsle   # det samme, og åpner sak ved avvik mot nav.no
"""
import csv
import html
import re
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
MAPPE = ROT / "budsjett" / "satser"
RAPPORT = ROT / "budsjett-rapport.txt"
UA = "Offallnor (+https://github.com/Offallnor)"

YTELSER = {
    "grunnstonad": {"punkt": "1", "antall": 6, "nav": [("https://www.nav.no/grunnstonad", 6)]},
    "hjelpestonad": {"punkt": "2", "antall": 4,
                     "nav": [("https://www.nav.no/hjelpestonad", 1), ("https://www.nav.no/forhoyet-hjelpestonad", 3)]},
}
KONTROLLERT = "kontrollert mot nav.no"


def tall(s: str) -> int:
    return int(re.sub(r"\D", "", s))


def les(navn: str):
    with open(MAPPE / f"{navn}.tsv", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        return r.fieldnames, list(r)


def skriv(navn: str, felt, rader) -> None:
    rader.sort(key=lambda r: int(r["aar"]))
    with open(MAPPE / f"{navn}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felt, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rader)


def rapport(linje: str) -> None:
    print(linje)
    ny = not RAPPORT.exists()
    with open(RAPPORT, "a", encoding="utf-8") as f:
        if ny:
            f.write("Satser for grunn- og hjelpestønad\n\n")
        f.write(f"- {linje}\n")


def fra_prop(aar: int, punkt: str, antall: int):
    """Satsene for punktet i forslaget til vedtak, eller None."""
    fil = ROT / "budsjett" / str(aar) / "prop-1-s-aid" / "forslag-til-vedtak.md"
    if not fil.exists():
        return None
    verdier = {}
    for linje in fil.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\|\s*{punkt}([a-f])\.\s*\|[^|]*\|\s*([\d  ]+)\s*\|", linje)
        if m and m.group(2).strip():
            verdier.setdefault(m.group(1), tall(m.group(2)))
    ut = [verdier.get(b) for b in "abcdef"[:antall]]
    return ut if all(ut) else None


def fra_nav(url: str, antall: int):
    """De første `antall` beløpene «Per år» på siden, eller None."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            tekst = r.read().decode("utf-8", "replace")
    except Exception as e:
        print(f"Kunne ikke lese {url}: {e}", file=sys.stderr)
        return None
    tekst = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", tekst)).replace("\xa0", " ").split())
    belop = [tall(m) for m in re.findall(r"Per år\s+(\d{1,3}(?: \d{3})+)\s+kroner", tekst)]
    return belop[:antall] if len(belop) >= antall else None


def varsle(tittel: str, tekst: str) -> None:
    finnes = subprocess.run(["gh", "issue", "list", "--state", "all", "--search", f"\"{tittel}\" in:title",
                             "--json", "title", "--jq", ".[].title"], capture_output=True, text=True, cwd=ROT).stdout.splitlines()
    if tittel in finnes:
        print(f"Finnes allerede: {tittel}")
        return
    subprocess.run(["gh", "label", "create", "driftsvarsel", "--color", "FBCA04", "--force",
                    "--description", "Varsel fra en fast jobb. Claude går gjennom disse."], check=False, cwd=ROT)
    subprocess.run(["gh", "issue", "create", "--title", tittel, "--assignee", "offallnor-bot",
                    "--label", "driftsvarsel", "--body", tekst], check=True, cwd=ROT)


def main() -> int:
    med_varsel = "--varsle" in sys.argv[1:]
    idag = date.today()
    for navn, y in YTELSER.items():
        felt, rader = les(navn)
        kol = [f"sats_{i}" for i in range(1, y["antall"] + 1)]
        per_aar = {int(r["aar"]): r for r in rader}
        endret = False

        # 1. Prop. 1 S
        for mappe in sorted((ROT / "budsjett").glob("[0-9][0-9][0-9][0-9]")):
            aar = int(mappe.name)
            if aar in per_aar:
                continue
            satser = fra_prop(aar, y["punkt"], y["antall"])
            if not satser:
                continue
            rad = {"aar": str(aar), "merknad": f"regjeringens forslag i Prop. 1 S ({aar - 1}–{aar})"}
            rad.update({k: str(v) for k, v in zip(kol, satser)})
            rader.append(rad)
            per_aar[aar] = rad
            endret = True
            rapport(f"{navn}: {aar} lagt inn fra Prop. 1 S")

        # 2. nav.no for inneværende år
        nav = []
        for url, antall in y["nav"]:
            b = fra_nav(url, antall)
            if b is None:
                print(f"Fant ikke satsene på {url}", file=sys.stderr)
                nav = None
                break
            nav += b
        if nav:
            rad = per_aar.get(idag.year)
            if rad is None:
                rad = {"aar": str(idag.year), "merknad": f"satsene på nav.no per {idag.strftime('%d.%m.%Y')}"}
                rad.update({k: str(v) for k, v in zip(kol, nav)})
                rader.append(rad)
                endret = True
                rapport(f"{navn}: {idag.year} lagt inn fra nav.no")
            elif [int(rad[k]) for k in kol] == nav:
                if "forslag" in rad.get("merknad", ""):
                    rad["merknad"] = f"{rad['merknad']}, {KONTROLLERT} {idag.strftime('%d.%m.%Y')}"
                    endret = True
                    rapport(f"{navn}: {idag.year} {KONTROLLERT}")
            else:
                tittel = f"Satsene for {navn} {idag.year} avviker fra nav.no"
                tekst = (f"Tabellen `budsjett/satser/{navn}.tsv` har for {idag.year}: {', '.join(rad[k] for k in kol)}.\n"
                         f"nav.no viser nå: {', '.join(str(v) for v in nav)}.\n\n"
                         "Satsene kan være endret av Stortinget eller i løpet av året. Tabellen skal ha årlige satser, "
                         "og gjennomsnittet for året når satsene endres underveis (som i 2023). Rett raden for hånd, "
                         "skriv i merknaden hva tallene bygger på, og lukk saken.")
                print(tittel)
                if med_varsel:
                    varsle(tittel, tekst)

        if endret:
            skriv(navn, felt, rader)
    return 0


if __name__ == "__main__":
    sys.exit(main())

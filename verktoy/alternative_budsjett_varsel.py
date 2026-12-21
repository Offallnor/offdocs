#!/usr/bin/env python3
"""Varsler når partiene har lagt ut alternative statsbudsjetter.

Stortinget samler lenkene til partienes alternative budsjetter på én side per budsjettår
(stortinget.no, Statsbudsjettet ÅR, «alternative statsbudsjetter»). Skriptet leser siden, fører
lenkene i budsjett/ÅR/alternative-budsjett/kilder.tsv (parti, lenke, funnet) og åpner én sak
(driftsvarsel) for hver dag det dukker opp nye. Selve innlesingen av tabellene gjøres for hånd,
fordi dokumentene har ulik form og partienes egne summer må kontrolleres.

Budsjettåret er neste år fra september, ellers inneværende år.

Bruk:
    python3 verktoy/alternative_budsjett_varsel.py            # fører lenkene, uten sak
    python3 verktoy/alternative_budsjett_varsel.py --varsle   # det samme, og åpner sak ved nye lenker
    python3 verktoy/alternative_budsjett_varsel.py --aar 2027
"""
import argparse
import csv
import html
import re
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
UA = "Offallnor (+https://github.com/Offallnor)"
SIDE = "https://www.stortinget.no/no/Saker-og-publikasjoner/Statsbudsjettet/statsbudsjettet-{aar}/alternative-statsbudsjetter/"
LENKE = re.compile(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)


def lenker(aar: int) -> list:
    """(parti, lenke) for hvert alternative budsjett på Stortingets side."""
    req = urllib.request.Request(SIDE.format(aar=aar), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            tekst = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    ut = []
    for href, innhold in LENKE.findall(tekst):
        tittel = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", innhold)).split())
        m = re.match(rf"(.+?)s? alternative statsbudsjett(?:er)? for {aar}", tittel, re.I)
        if m:
            url = html.unescape(href)
            if url.startswith("/"):
                url = "https://www.stortinget.no" + url
            if all(u != url for _, u in ut):
                ut.append((m.group(1).rstrip("'’"), url))
    return ut


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aar", type=int)
    ap.add_argument("--varsle", action="store_true")
    a = ap.parse_args()
    idag = date.today()
    aar = a.aar or (idag.year + 1 if idag.month >= 9 else idag.year)

    funnet = lenker(aar)
    if not funnet:
        print(f"Ingen alternative budsjetter for {aar} på Stortingets side ennå.")
        return 0

    fil = ROT / "budsjett" / str(aar) / "alternative-budsjett" / "kilder.tsv"
    kjente = []
    if fil.exists():
        with open(fil, encoding="utf-8", newline="") as f:
            kjente = list(csv.DictReader(f, delimiter="\t"))
    kjente_url = {r["lenke"] for r in kjente}
    nye = [(p, u) for p, u in funnet if u not in kjente_url]
    if not nye:
        print(f"Ingen nye alternative budsjetter for {aar} ({len(kjente)} kjente).")
        return 0

    for p, u in nye:
        kjente.append({"parti": p, "lenke": u, "funnet": idag.isoformat()})
        print(f"Nytt: {p} {u}")
    fil.parent.mkdir(parents=True, exist_ok=True)
    with open(fil, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["parti", "lenke", "funnet"], delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(kjente)

    tiltak = fil.parent / "tiltak.tsv"
    inne = set()
    if tiltak.exists():
        with open(tiltak, encoding="utf-8", newline="") as f:
            inne = {r["parti"] for r in csv.DictReader(f, delimiter="\t")}
    tittel = f"Nye alternative budsjetter for {aar} ({idag.strftime('%d.%m.%Y')})"
    tekst = (f"Stortinget har lagt ut lenker til nye alternative statsbudsjetter for {aar}:\n\n"
             + "\n".join(f"- {p}: {u}" for p, u in nye)
             + f"\n\nPartier som allerede er lagt inn i `budsjett/{aar}/alternative-budsjett/tiltak.tsv`: "
             + (", ".join(sorted(inne)) if inne else "ingen")
             + ".\n\nLegg inn tabellene for hånd som før (se avsnittet om alternative budsjetter i "
             "`budsjett/VEIVISER.md`), kontroller mot partiets egne summer, og lukk saken.")
    print(tittel)
    if a.varsle:
        subprocess.run(["gh", "label", "create", "driftsvarsel", "--color", "FBCA04", "--force",
                        "--description", "Varsel fra en fast jobb. Claude går gjennom disse."], check=False, cwd=ROT)
        subprocess.run(["gh", "issue", "create", "--title", tittel, "--assignee", "offallnor-bot",
                        "--label", "driftsvarsel", "--body", tekst], check=True, cwd=ROT)
    return 0


if __name__ == "__main__":
    sys.exit(main())

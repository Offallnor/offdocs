#!/usr/bin/env python3
"""
Henter budsjettdokumenter fra regjeringen.no til budsjett/innboks/, så verktoy/budsjett_innboks.py
kan legge dem inn.

Bruk:
    python3 verktoy/budsjett_hent.py              de tre siste budsjettårene (fra oktober regnes neste år som siste)
    python3 verktoy/budsjett_hent.py --aar 2026   ett budsjettår
    python3 verktoy/budsjett_hent.py --fra 2013   alle budsjettår fra og med 2013

Dokumentene som hentes for budsjettår ÅR, når mappen for dem mangler i budsjett/ÅR/:

    Prop. 1 S for departementene i budsjett.json     prop-1-s-<kode>
    Prop. 1 S Gul bok                                 gul-bok
    Meld. St. 1 Nasjonalbudsjettet                    nasjonalbudsjettet
    Prop. 1 S Tillegg N fra Finansdepartementet eller
      departementene i budsjett.json                  prop-1-s-tillegg-N
    Meld. St. 3 Statsrekneskapen for regnskapsåret ÅR meld-st-3 (legges fram året etter)
    Datagrunnlaget til Gul bok (Excel, fra 2024)      gul-bok-bevilgninger.tsv
    Meld. St. 2 Revidert nasjonalbudsjett             revidert-nasjonalbudsjett
    Proposisjonen om tilleggsbevilgninger og
      omprioriteringer (RNB)                          rnb-prop
    Nysalderingen for departementene i budsjett.json  nysaldering-<kode> (legges fram i november)

Ny versjon av et dokument som allerede ligger inne, må fortsatt lastes opp for hånd.

Dokumentsidene finnes i nettstedskartet til regjeringen.no (sitemap.xml), som har alle dokumentene.
Hvilket dokument en side har, leses av filnavnet til fila, som følger et fast mønster:
prp20242025 0001 asd ddd docx.docx = Prop. 1 S (2024–2025) fra ASD, 0001gul = Gul bok, 0001t02 = Tillegg 2,
stm…0001000 = Meld. St. 1 og stm…0003000 = Meld. St. 3. Word-fila hentes når den finnes (omtrent fra 2020),
ellers RTF i zip eller EPUB, som budsjett_innboks.py gjør om til Word. Robots.txt på regjeringen.no tillater
nettstedskartet, dokumentsidene og /contentassets/, men ikke /api/ og adresser med spørring, så de brukes ikke.

Navnene på filene som ble hentet, skrives til budsjett-hentet.txt, så jobben kan rydde bort filer som
ikke ble lagt inn (de skal ikke ligge i repoet).
"""

import datetime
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
KART = "/globalassets/sitemap/sitemap.xml"

# Dokumentsider som kan ha budsjettdokumentene (adressen varierer mellom årene, f.eks. Prop-1-S-20142015,
# prop-1-s-20122013--20122013, prop.-1-s-tillegg-nr.-1-20152016 og prop.-1-s-asd-20172018)
SIDE = re.compile(r"^/no/dokumenter/(prop\d?\.?-1-s-|meld\.?-st\.?-[13]-)[^/]*/id\d+/$", re.I)
# Andre sider som trengs: alle proposisjoner (RNB-proposisjonen og nysalderingen har vanlige numre),
# Meld. St. 2 og tallgrunnlaget til Gul bok under /no/statsbudsjett/ÅR/
ANNEN_PROP = re.compile(r"^/no/dokumenter/prop\.?-(\d+)-s-[^/]*/id(\d+)/$", re.I)
MELD2 = re.compile(r"^/no/dokumenter/meld\.?-st\.?-2-[^/]*/id(\d+)/$", re.I)
TALLGRUNNLAG = re.compile(r"^/no/statsbudsjett/(\d{4})/[^/]*tallgrunnlag[^/]*/id\d+/$", re.I)
# Filnavn: prp|stm, sesjon, nummer, kode, ddd, format
FIL = re.compile(r"^(prp|stm)(\d{4})(\d{4})(\d{4})_?([a-z0-9]+?)ddd(docx|rtfz|epub)\.(docx|zip|epub)$", re.I)
FORMAT = {"docx": 0, "rtfz": 1, "epub": 2}   # Word først, så RTF, så EPUB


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


def dokumentsider():
    """Alle sider i nettstedskartet som kan ha budsjettdokumenter (sti uten vert)."""
    ut = set()
    for kart in re.findall(r"<loc>([^<]+)</loc>", side(KART)):
        for loc in re.findall(r"<loc>([^<]+)</loc>", side(kart)):
            sti = urllib.parse.urlsplit(loc).path
            if SIDE.match(sti) or ANNEN_PROP.match(sti) or MELD2.match(sti) or TALLGRUNNLAG.match(sti):
                ut.add(sti)
    if not ut:
        raise SystemExit("fant ingen dokumentsider i nettstedskartet til regjeringen.no")
    return ut


def sesjon_i(sti, start):
    """Om adressen gjelder sesjonen start–start+1 (skrives 20242025, 2024-2025 osv.)."""
    return re.search(rf"(?<!\d){start}-*{start + 1}(?!\d)", sti) is not None


def filer_paa(sti):
    """(dokumenter, eier) for en dokumentside: dokumenter er {(type, sesjon, nr, kode): (format, adresse)},
    eier er teksten med departementsnavnet, med små bokstaver."""
    return filer_paa_tekst(side(sti))


def filer_paa_tekst(tekst):
    """Som filer_paa, for en side som allerede er hentet."""
    # Eieren står i «identifier» i sidens metadata (tittel + departement), og noen ganger i <meta name="author">
    eier = re.search(r'"identifier":"((?:[^"\\]|\\.)*)"', tekst) or re.search(r'<meta name="author" content="([^"]*)"', tekst)
    funn = {}
    for h in re.findall(r'href="(/contentassets/[^"?#]+)"', tekst):
        r = FIL.match(Path(h).name)
        if not r:
            continue
        noekkel = (r.group(1).lower(), int(r.group(2)), r.group(4), r.group(5).lower())
        funn.setdefault(noekkel, []).append((FORMAT[r.group(6).lower()], urllib.parse.urljoin(f"https://{VERT}/", h)))
    for liste in funn.values():
        liste.sort()
    return funn, (json.loads(f'"{eier.group(1)}"').lower() if eier else "")


def budsjettaar_na():
    i_dag = datetime.date.today()
    return i_dag.year + 1 if i_dag.month >= 10 else i_dag.year


def beste(funn, art, nr=None):
    """Adressene til filene av typen art (prp/stm), eventuelt med nummer nr, best format først.

    Alle formatene tas med, fordi en lenke på regjeringen.no kan være død (f.eks. RTF for Prop. 14 S (2013–2014))."""
    alle = {}
    for h, (rang, url) in filer_alle(funn):
        (a, _, n, _) = h
        if a == art and (nr is None or n == nr):
            alle[url] = rang
    return sorted(alle, key=alle.get)


def filer_alle(funn):
    return [(nokkel, v) for nokkel, liste in funn.items() for v in liste]


def lagres_som(url, stamme):
    """Filnavnet fila lagres med i innboksen: stammen og endelsen fra regjeringen.no (.docx, .zip, .epub)."""
    return stamme + Path(urllib.parse.urlsplit(url).path).suffix.lower()


def finn_flere(aar, sider, oppsett):
    """[(mappe, adresser, filnavn uten endelse)] for datagrunnlaget, RNB og nysalderingen som mangler for budsjettår aar.

    RNB-proposisjonen og nysalderingen har vanlige proposisjonsnumre, så de kjennes igjen på teksten på
    dokumentsiden. RNB-proposisjonen legges fram samme dag som Meld. St. 2, så sidene med id nærmest den
    prøves først. Nysalderingen er blant de første proposisjonene i sesjonen etter budsjettåret.
    """
    ut = []
    budsjett = ROT / "budsjett" / str(aar)
    if not (budsjett / "gul-bok-bevilgninger.tsv").exists():
        for sti in sorted(s for s in sider if (m := TALLGRUNNLAG.match(s)) and int(m.group(1)) == aar):
            excel = re.findall(r'href="(/contentassets/[^"?#]+\.xlsx)"', side(sti), re.I)
            if excel:
                url = urllib.parse.urljoin(f"https://{VERT}/", excel[0])
                ut.append(("gul-bok-bevilgninger.tsv", [url], f"gul-bok-bevilgninger-{aar}"))
                break
    meld2 = [(int(m.group(1)), s) for s in sider if (m := MELD2.match(s)) and sesjon_i(s, aar - 1)]
    if meld2 and (mangler(aar, "revidert-nasjonalbudsjett") or mangler(aar, "rnb-prop")):
        meld_id, meld_sti = meld2[0]
        if mangler(aar, "revidert-nasjonalbudsjett"):
            urler = beste(filer_paa(meld_sti)[0], "stm", "0002")
            if urler:
                ut.append(("revidert-nasjonalbudsjett", urler, f"revidert-nasjonalbudsjett-{aar}"))
        if mangler(aar, "rnb-prop"):
            props = sorted((abs(int(m.group(2)) - meld_id), s) for s in sider
                           if (m := ANNEN_PROP.match(s)) and m.group(1) != "1" and sesjon_i(s, aar - 1))
            for _, sti in props[:12]:
                tekst = side(sti)
                if re.search(rf"Tilleggsbevilgninger\s+og\s+omprioriteringer\s+i\s+statsbudsjettet\s+{aar}", tekst):
                    urler = beste(filer_paa_tekst(tekst)[0], "prp")
                    if urler:
                        ut.append(("rnb-prop", urler, f"rnb-prop-{aar}"))
                    break
    savnet = {o["kode"]: o for o in oppsett if mangler(aar, f"nysaldering-{o['kode']}")}
    if savnet:
        props = sorted((int(m.group(1)), s) for s in sider
                       if (m := ANNEN_PROP.match(s)) and 2 <= int(m.group(1)) <= 60 and sesjon_i(s, aar))
        for _, sti in props:
            if not savnet:
                break
            tekst = side(sti)
            r = re.search(rf"Endring(?:ar|er)\s+i\s+statsbudsjettet\s+{aar}\s+under\s+([^<\"\\]+?departementet)", tekst)
            if not r:
                continue
            dep = r.group(1).lower()
            kode = next((k for k, o in savnet.items() if any(d in dep for d in o["departement"])), None)
            urler = beste(filer_paa_tekst(tekst)[0], "prp") if kode else None
            if urler:
                ut.append((f"nysaldering-{kode}", urler, f"nysaldering-{aar}-{kode}"))
                del savnet[kode]
    return ut


def mangler(aar, mappe):
    return not (ROT / "budsjett" / str(aar) / mappe).exists()


def finn(aar, sider, oppsett):
    """[(mappe, adresser, None)] for dokumentene som mangler for budsjettår aar (adressene i prioritert rekkefølge)."""
    koder = {k: o["mappe"] for o in oppsett for k in o["koder"]}
    eiere = ["finansdepartement"] + [d for o in oppsett for d in o["departement"]]
    trengs_prop = any(mangler(aar, m) for m in list(koder.values()) + ["gul-bok"])
    ut = {}
    for sti in sorted(s for s in sider if SIDE.match(s)):
        liten = sti.lower()
        prop_side = "-1-s-" in liten
        sesjon = aar - 1 if prop_side or re.search(r"st\.?-1-", liten) else aar
        if not sesjon_i(sti, sesjon):
            continue
        tillegg_side = "tillegg" in liten
        if prop_side and not tillegg_side and not trengs_prop:
            continue
        if not prop_side and not any(mangler(aar, m) for m in ("nasjonalbudsjettet", "meld-st-3")):
            continue
        funn, eier = filer_paa(sti)
        for (art, s, nr, kode), formater in funn.items():
            urler = [u for _, u in formater]
            if s != sesjon:
                continue
            if art == "prp" and nr == "0001":
                t = re.fullmatch(r"t(\d{2})", kode)
                if t and any(d in eier for d in eiere):
                    mappe = f"prop-1-s-tillegg-{int(t.group(1))}"
                elif kode == "gul":
                    mappe = "gul-bok"
                else:
                    mappe = koder.get(kode)
            elif art == "stm" and nr == "0001" and kode == "000":
                mappe = "nasjonalbudsjettet"
            elif art == "stm" and nr == "0003" and kode == "000":
                mappe = "meld-st-3"
            else:
                mappe = None
            if mappe and mangler(aar, mappe) and mappe not in ut:
                ut[mappe] = urler
    return [(m, urler, None) for m, urler in sorted(ut.items())]


def main():
    na = budsjettaar_na()
    if "--aar" in sys.argv:
        aarene = [int(sys.argv[sys.argv.index("--aar") + 1])]
    elif "--fra" in sys.argv:
        aarene = list(range(int(sys.argv[sys.argv.index("--fra") + 1]), na + 1))
    else:
        aarene = [na - 2, na - 1, na]
    oppsett = json.loads((ROT / "budsjett.json").read_text(encoding="utf-8"))
    innboks = ROT / oppsett.get("innboks", "budsjett/innboks")
    sider = dokumentsider()
    print(f"{len(sider)} mulige dokumentsider i nettstedskartet")
    hentet = []
    for aar in aarene:
        for mappe, urler, stamme in finn(aar, sider, oppsett["proposisjoner"]) + finn_flere(aar, sider, oppsett["proposisjoner"]):
            for url in urler:   # neste format hvis lenken er død
                data = hent(url)
                if data and len(data) <= MAKS_MB * 1024 * 1024:
                    break
            else:
                print(f"  {aar} {mappe}: kunne ikke hente {', '.join(urler)}")
                continue
            navn = lagres_som(url, stamme) if stamme else Path(urllib.parse.urlsplit(url).path).name
            if not re.fullmatch(r"[A-Za-z0-9._-]+", navn):
                print(f"  {aar} {mappe}: uventet filnavn {navn}")
                continue
            innboks.mkdir(parents=True, exist_ok=True)
            (innboks / navn).write_bytes(data)
            hentet.append(navn)
            print(f"  {aar} {mappe}: {url} ({len(data) // 1024} kB)", flush=True)
    LISTE.write_text("".join(n + "\n" for n in hentet), encoding="utf-8")
    print(f"Budsjettår {aarene[0]}–{aarene[-1]}: {len(hentet)} filer hentet")
    return 0


if __name__ == "__main__":
    sys.exit(main())

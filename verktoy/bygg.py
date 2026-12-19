#!/usr/bin/env python3
"""
Bygger lov- og forskriftstekst i repoet fra Lovdatas åpne datasett (NLOD 2.0).

Bruk:
    python3 verktoy/bygg.py                 # laster ned datasettene og bygger
    python3 verktoy/bygg.py --kilde <mappe> # bruker allerede utpakkede datasett

Hva som bygges styres av regelverk.json. For hver lov skrives:
    <mappe>/lov/par-<nr>.md                       én fil per paragraf
    <mappe>/forskrifter/<slug>/par-<nr>.md        én fil per forskriftsparagraf
    <mappe>/vedtatte-endringer/<akt>.md           vedtatte endringer som ikke er i kraft (endringer.py)
    <mappe>/VEIVISER.md                           bare blokken mellom AUTO-markørene
og for hele repoet:
    indeks.tsv                                    alle paragrafer med sti
    CLAUDE.md                                     bare blokken mellom AUTO-markørene

Mappene merknader/, rundskriv/ og eu-eos/ under en lov bygges ikke, men listes
i veiviseren og i indeks.tsv. EU-rettsakter (eu.py) bygges i samme kjøring. Tariffavtaler
(avtale.py) bygges bare av innboksen; her tas radene deres i indeks.tsv med videre. Begge
listes i en egen blokk i CLAUDE.md.

Håndskrevet tekst utenfor AUTO-markørene røres ikke. Lovtekst skal aldri
redigeres for hånd, fordi den overskrives ved neste bygg.

Parseren (parse_lovdata.py) er hentet fra aid-skill-bygging og håndterer de
kjente fellene i Lovdata-formatet (h2/h3-overskrifter, innhold utenfor legalP,
nøstede kapitler, tabeller, fotnoter).
"""

import argparse
import copy
import json
import re
import shutil
import sys
import tarfile
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import avtale as avtalemodul  # noqa: E402
import endringer as endringsmodul  # noqa: E402
import eu as eumodul  # noqa: E402
from parse_lovdata import (  # noqa: E402
    har_innhold_utenfor_paragrafer,
    parse_dokument,
    render_paragraf,
    slug_paragraf,
)

from basekonfig import ROT  # noqa: E402  (REGELVERK_ROT kan peke på en annen base)
API = "https://api.lovdata.no/v1/publicData/get/"
DATASETT = ["gjeldende-lover.tar.bz2", "gjeldende-sentrale-forskrifter.tar.bz2"]
AUTO_START = "<!-- AUTO-START: genereres av verktoy/bygg.py, ikke rediger for hånd -->"
AUTO_SLUTT = "<!-- AUTO-SLUTT -->"
MIN_DEKNING = 0.98


def last_ned(mappe: Path) -> None:
    mappe.mkdir(parents=True, exist_ok=True)
    for navn in DATASETT:
        fil = mappe / navn
        if not fil.exists():
            print(f"Laster ned {navn}")
            with urllib.request.urlopen(API + navn, timeout=300) as r, open(fil, "wb") as f:
                shutil.copyfileobj(r, f)
        with tarfile.open(fil, "r:bz2") as tar:
            tar.extractall(mappe, filter="data")


def filnavn_for(dokid: str) -> str:
    """LOV-2006-05-19-16 -> nl-20060519-016.xml, FOR-2013-01-11-33 -> sf-20130111-0033.xml"""
    m = re.match(r"(LOV|FOR)-(\d{4})-(\d{2})-(\d{2})(?:-(\d+))?$", dokid)
    if not m:
        return ""
    prefiks = "nl" if m.group(1) == "LOV" else "sf"
    bredde = 3 if prefiks == "nl" else 4
    return f"{prefiks}-{m.group(2)}{m.group(3)}{m.group(4)}-{int(m.group(5) or 0):0{bredde}d}.xml"


def lag_oppslag(kilde: Path) -> dict:
    """legacyID og filnavn -> filsti. legacyID leses med regex for å slippe å parse alt."""
    monster = re.compile(r'class="legacyID"[^>]*>\s*([^<\s]+)')
    oppslag = {}
    filer = [f for f in kilde.rglob("*") if f.is_file() and f.suffix in (".xml", ".html")]
    print(f"{len(filer)} dokumenter i datasettene, f.eks. {[f.relative_to(kilde).as_posix() for f in filer[:3]]}")
    for fil in filer:
        oppslag[fil.name] = fil
        m = monster.search(fil.read_text(encoding="utf-8", errors="ignore"))
        if m:
            oppslag[m.group(1).strip()] = fil
    return oppslag


def finn(oppslag: dict, dokid: str):
    return oppslag.get(dokid) or oppslag.get(filnavn_for(dokid))


ORD = re.compile(r"\w+", re.UNICODE)
# Senket skrift (CO<sub>2</sub>) blir «CO 2» med mellomrom i kildeteksten og i leddene,
# men «CO2» i paragrafoverskriften. Dekningen regnes derfor også med mellomrommet foran
# sifferet fjernet i begge tekstene, og den høyeste av de to verdiene brukes. Den vanlige
# tellingen blir aldri strengere enn før.
SIFFERSKJOT = re.compile(r"(?<=\w)\s+(?=\d)|(?<=\d)\s+(?=-)")


def _andel(kilde_tekst: str, md: str) -> float:
    kilde = Counter(ORD.findall(kilde_tekst))
    ut = Counter(ORD.findall(md))
    totalt = sum(kilde.values())
    if not totalt:
        return 1.0
    funnet = sum(min(n, ut[o]) for o, n in kilde.items())
    return funnet / totalt


def dekning(kilde_tekst: str, md: str) -> float:
    """Andel av ordene i kilden som finnes i den genererte filen."""
    k, m = kilde_tekst.lower(), md.lower()
    return max(_andel(k, m), _andel(SIFFERSKJOT.sub("", k), SIFFERSKJOT.sub("", m)))


LISTEPUNKT = re.compile(r"^\s*(?:[0-9a-zæøå]{1,4}[.)]|\([0-9a-zæøå]{1,4}\)|-|•)(?:\s|$)", re.I)


def struktur(kilde, md: str) -> list:
    """Sammenligner tabeller, noter og listepunkter i kildeparagrafen med den genererte filen.

    Ordkontrollen fanger ikke en tabell som er flatet ut til løpende tekst eller noter
    som er falt bort uten å ta mye tekst med seg. Her telles strukturen per paragraf.
    Endringshistorikken (changesToParent) og noteapparatet holdes utenfor tellingen av
    tabeller og lister. Returnerer en liste med avvik (tom når alt stemmer).
    """
    def utenfor(el):
        for f in el.parents:
            if f is kilde:
                return False
            klasser = f.get("class") or []
            if f.name == "footer" or "changesToParent" in klasser:
                return True
        return False

    tabeller = sum(1 for t in kilde.find_all("table") if not utenfor(t))
    punkter = sum(1 for li in kilde.find_all("li") if not utenfor(li))
    noter = {" ".join(n.get_text(" ", strip=True).split())
             for n in kilde.find_all("article", class_="footnote")} - {""}

    kropp = re.split(r"^\*\*Noter:\*\*$|^---$", md, maxsplit=1, flags=re.M)[0]
    md_tabeller = len(re.findall(r"^\|(?:---\|)+$", kropp, flags=re.M))
    md_punkter = sum(1 for linje in kropp.splitlines() if LISTEPUNKT.match(linje))
    md_noter = 0
    if "**Noter:**" in md:
        del_noter = md.split("**Noter:**", 1)[1].split("\n---", 1)[0]
        md_noter = sum(1 for linje in del_noter.splitlines() if linje.startswith("- "))

    avvik = []
    if md_tabeller < tabeller:
        avvik.append(f"{tabeller} tabell(er) i kilden, {md_tabeller} i filen")
    if md_noter < len(noter):
        avvik.append(f"{len(noter)} note(r) i kilden, {md_noter} i filen")
    if md_punkter < punkter:
        avvik.append(f"{punkter} listepunkt(er) i kilden, {md_punkter} i filen")
    return avvik


def bygg_dokument(sti: Path, utmappe: Path, ref: str, feil: list) -> tuple:
    """Som _bygg_dokument, men en feil i ett dokument stopper ikke resten av bygget."""
    try:
        return _bygg_dokument(sti, utmappe, ref, feil)
    except Exception as e:  # noqa: BLE001
        feil.append(f"{ref} ({sti.name}): {type(e).__name__}: {e}")
        return None, None


DEL_STORE = 40_000   # et dokument uten paragrafer som er lengre enn dette (tegn), deles per kapittel


def filnavn_del(tittel: str, nr: int) -> str:
    """«5 Rutiner for …» -> kapittel-5.md, «Forord» -> forord.md, ellers del-NN.md."""
    m = re.match(r"(?:Kapittel\s+)?(\d+[A-Za-z]?)\b", tittel)
    if m:
        return f"kapittel-{m.group(1).lower()}.md"
    ord_ = re.sub(r"[^a-zæøå0-9]+", "-", tittel.lower()).strip("-")
    return f"{ord_}.md" if ord_ and len(ord_) <= 30 else f"del-{nr:02d}.md"


def del_etter_kapitler(tekst: str) -> list:
    """Deler løpende tekst ved overskrifter på nivå to («## »). Tom liste hvis teksten er kort
    eller har færre enn tre slike overskrifter. Teksten før første overskrift legges i første del."""
    if len(tekst) < DEL_STORE:
        return []
    biter = re.split(r"(?m)^## (.+)$", tekst)
    if len(biter) < 7:
        return []
    innledning, rest = biter[0].strip(), biter[1:]
    deler = [(rest[i].strip(), rest[i + 1].strip()) for i in range(0, len(rest), 2)]
    if innledning:
        # Dokumenttittelen gjentas ofte øverst; den tas bort, resten legges foran første del
        innledning = "\n".join(l for l in innledning.splitlines() if not l.startswith("# ")).strip()
        if innledning:
            deler[0] = (deler[0][0], f"{innledning}\n\n{deler[0][1]}")
    return deler


def _bygg_dokument(sti: Path, utmappe: Path, ref: str, feil: list) -> tuple:
    """Skriver én fil per paragraf og returnerer (metadata, kapitler med oppføringer)."""
    if utmappe.exists():
        shutil.rmtree(utmappe)
    utmappe.mkdir(parents=True)
    meta, kapitler = parse_dokument(sti)
    resultat = []
    brukte = Counter()
    for kap in kapitler:
        oppforinger = []
        for art in kap["paragrafer"]:
            kildekopi = copy.copy(art)
            kildetekst = kildekopi.get_text(" ")
            md = render_paragraf(art, ref)
            slug = slug_paragraf(art.get("data-name"))
            brukte[slug] += 1
            if brukte[slug] > 1:
                slug = f"{slug}-{brukte[slug]}"
            fil = utmappe / f"par-{slug}.md"
            fil.write_text(md, encoding="utf-8")
            d = dekning(kildetekst, md)
            if d < MIN_DEKNING:
                feil.append(f"{fil.relative_to(ROT)}: bare {d:.1%} av ordene i kilden er med")
            for a in struktur(kildekopi, md):
                feil.append(f"{fil.relative_to(ROT)}: {a}")
            tittel = md.splitlines()[0].lstrip("# ").strip()
            oppforinger.append((tittel, fil))
        resultat.append((kap["tittel"], oppforinger))
    if not any(oppf for _, oppf in resultat):
        # Løpende inndelte dokumenter (vedtak, delegeringer o.l.) har ingen paragrafer
        tegn, rest = har_innhold_utenfor_paragrafer(sti, terskel=1)
        if not tegn:
            feil.append(f"{ref} ({sti.name}): fant verken paragrafer eller annen tekst")
            return meta, resultat
        deler = del_etter_kapitler(rest)
        if deler:
            # Store dokumenter uten paragrafer (f.eks. bestemmelser om økonomistyring) deles per kapittel
            oppf = []
            for nr, (tittel, tekst) in enumerate(deler, 1):
                fil = utmappe / filnavn_del(tittel, nr)
                fil.write_text(f"# {tittel}\n\n**Kilde:** {meta['tittel'] or ref}\n\n{tekst}", encoding="utf-8")
                oppf.append((tittel, fil))
            return meta, [("", oppf)]
        fil = utmappe / "tekst.md"
        fil.write_text(f"# {meta['tittel'] or ref}\n\n{rest}", encoding="utf-8")
        return meta, [("", [("Hele teksten (dokumentet har ikke paragrafer)", fil)])]
    tegn, rest = har_innhold_utenfor_paragrafer(sti)
    if tegn:
        fil = utmappe / "utenfor-paragrafene.md"
        fil.write_text(f"# {ref}: innhold utenfor paragrafene\n\n{rest}", encoding="utf-8")
        resultat.append(("Innhold utenfor paragrafene", [("Vedlegg, tabeller o.l.", fil)]))
    return meta, resultat


def erstatt_auto(fil: Path, innhold: str, skjelett: str) -> None:
    tekst = fil.read_text(encoding="utf-8") if fil.exists() else skjelett
    blokk = f"{AUTO_START}\n{innhold.rstrip()}\n{AUTO_SLUTT}"
    if AUTO_START in tekst and AUTO_SLUTT in tekst:
        før = tekst.split(AUTO_START)[0]
        etter = tekst.split(AUTO_SLUTT, 1)[1]
        tekst = før + blokk + etter
    else:
        tekst = tekst.rstrip() + "\n\n" + blokk + "\n"
    fil.write_text(tekst, encoding="utf-8")


EKSTRA = [("merknader", "Merknader"), ("rundskriv", "Rundskriv"), ("rettspraksis", "Rettspraksis"),
          ("eu-eos", "EU/EØS-regelverk")]


def tittel_for(fil: Path) -> str:
    """Første overskrift, eller paragraf og tittel fra frontmatter."""
    tekst = fil.read_text(encoding="utf-8")
    fm = {}
    if tekst.startswith("---\n"):
        hode, _, tekst = tekst[4:].partition("\n---")
        for linje in hode.splitlines():
            k, _, v = linje.partition(":")
            fm[k.strip()] = v.strip().strip('"')
    for linje in tekst.splitlines():
        if linje.startswith("# "):
            return linje[2:].strip()
    if fm.get("tittel"):
        return " ".join(x for x in (fm.get("paragraf", ""), fm["tittel"]) if x)
    return fil.stem


def ekstra_kilder(mappe: Path, lovnavn: str, indeks: list) -> list:
    """Håndskrevne og kopierte kilder ved siden av lovteksten. De bygges ikke, bare listes."""
    ut = []
    for undermappe, navn in EKSTRA:
        rot = mappe / undermappe
        filer = sorted(f for f in rot.rglob("*.md") if "original" not in f.relative_to(rot).parts) if rot.is_dir() else []
        if not filer:
            continue
        ut += [f"### {navn}", ""]
        if undermappe == "merknader":
            ut += [f"- {tittel_for(f)} – `{f.relative_to(mappe).as_posix()}`" for f in filer]
        else:
            grupper = {}
            for f in filer:
                grupper.setdefault(f.parent, []).append(f)
            for gruppe, gfiler in grupper.items():
                rel = gruppe.relative_to(mappe).as_posix()
                oversikt = [f for f in gfiler if f.name == "oversikt.md"]
                hint = f", start med `{oversikt[0].relative_to(mappe).as_posix()}`" if oversikt else ""
                ut.append(f"- `{rel}/` – {len(gfiler)} filer{hint}")
        for f in filer:
            indeks.append(f"{lovnavn}\t{navn}\t{tittel_for(f)}\t{f.relative_to(ROT).as_posix()}")
        ut.append("")
    return ut


# Tolkningskilder under <lov>/rundskriv/ og <lov>/rettspraksis/: mappe -> navnet kilden oppgis med i svar.
# Rettspraksis (avgjørelser fra domstolene) ligger i rettspraksis/<domstol>/, alt annet i rundskriv/.
TOLKNINGSKILDER = {
    "arbeidstilsynet": "Arbeidstilsynets kommentarer til forskriftene",
    "dfo": "DFØs veiledning om anskaffelsesregelverket (anskaffelser.no)",
    "finansdepartementet": "Finansdepartementets rundskriv til økonomiregelverket",
    "hkdir": "HK-dirs informasjon om opptak, godkjenning av utenlandsk utdanning og lovregulerte yrker",
    "hoyesterett": "Høyesteretts avgjørelser fra november 2021 (rettspraksis)",
    "imdi": "IMDis veiledere og rundskriv",
    "lanekassen": "Lånekassens informasjon om stipend, lån og tilbakebetaling (ikke tolkning av loven)",
    "nokut": "NOKUTs veiledning om regelverket for fagskoler, akkreditering og klagerett",
    "personalhandboka": "Statens personalhåndbok",
    "sivilombudet": "Sivilombudets uttalelser",
    "spk": "Statens pensjonskasses informasjon til medlemmene (ikke tolkning av loven)",
    "udir": "Utdanningsdirektoratets rundskriv og veiledere",
}


def tolkningskilder(mappe: Path) -> list:
    """Kort liste øverst i veiviseren over tolkningskildene som ligger i basen, laget fra mappene.
    Står det ingenting her, finnes det ingen. Håndskrevet tekst skal ikke gjenta eller motsi listen."""
    rot = mappe / "rundskriv"
    hode = ["## Tolkningskilder i basen", ""]
    undermapper = sorted(d for r in (rot, mappe / "rettspraksis") if r.is_dir() for d in r.iterdir())
    ut = []
    nav = sorted("R" + d.name.removeprefix("rundskriv-r") for d in undermapper
                 if d.is_dir() and d.name.startswith("rundskriv-r"))
    if nav or (rot / "forskrifter").is_dir():
        koder = ", ".join(nav[:12]) + (f" og {len(nav) - 12} til" if len(nav) > 12 else "")
        tekst = f"Navs rundskriv ({koder})" if nav else "Navs rundskriv"
        if (rot / "forskrifter").is_dir():
            tekst += (" og " if nav else " med ") + "Navs kommentarer til forskrifter"
        ut.append(f"- {tekst} – se «Rundskriv» under «Andre kilder» nederst")
    for d in undermapper:
        if not d.is_dir() or d.name.startswith("rundskriv-r") or d.name == "forskrifter":
            continue
        navn = TOLKNINGSKILDER.get(d.name)
        if not navn:
            første = next(iter(sorted(d.rglob("*.md"))), None)
            m = re.search(r'^rundskriv:\s*"([^"]+)"', første.read_text(encoding="utf-8"), re.M) if første else None
            navn = m.group(1) if m else d.name
        filer = [f for f in d.rglob("*.md") if "original" not in f.parts]
        start = d / "oversikt.md"
        hint = f"start med `{start.relative_to(mappe).as_posix()}`" if start.exists() else f"`{d.relative_to(mappe).as_posix()}/`"
        ut.append(f"- {navn} ({len(filer)} filer) – {hint}")
    if not ut:
        return hode + ["Ingen rundskriv, veiledere eller uttalelser til dette regelverket er i basen. Hovedtariffavtalen "
                       "og EU-rettsaktene har egne veivisere.", ""]
    return hode + ["Dette er ikke lov- eller forskriftstekst. Oppgi kilden med navn i svaret. Listen lages fra "
                   "mappene ved hvert bygg. Andre tolkningskilder til regelverket er ikke i basen. Hovedtariffavtalen og "
                   "EU-rettsaktene har egne veivisere.", ""] + ut + [""]


def rundskriv_per_paragraf(mappe: Path) -> dict:
    """Paragraf-slug -> rundskrivfiler som kommenterer den paragrafen i loven (fra innboksen)."""
    kart = {}
    for f in sorted((mappe / "rundskriv").rglob("par-*.md")) if (mappe / "rundskriv").is_dir() else []:
        if "original" in f.parts:
            continue
        hode = f.read_text(encoding="utf-8").split("\n---", 1)[0]
        par = re.search(r'^paragraf: "([^"]+)"', hode, re.M)
        if par and re.search(r'^gjelder: "lov"', hode, re.M):
            kart.setdefault(slug_paragraf(par.group(1)), []).append(f.relative_to(mappe).as_posix())
    return kart


def i_kraft(meta: dict) -> bool:
    return bool(re.match(r"\d{4}-\d{2}-\d{2}", meta.get("ikraft") or ""))


def status(meta: dict) -> str:
    """Dato for siste endring i kraft, eller at dokumentet ikke er i kraft ennå."""
    if not i_kraft(meta):
        return f"Ikke i kraft ({meta.get('ikraft') or 'ukjent dato'})"
    return meta["sist_endret"] or meta["ikraft"]


def kilde_linje(meta: dict) -> str:
    deler = [meta["tittel"]]
    if meta["legacyID"]:
        deler.append(meta["legacyID"])
    linje = " – ".join(deler)
    if meta["sist_endret"]:
        linje += f". Sist endret i kraft: {meta['sist_endret']}"
    if not i_kraft(meta):
        linje += f". **Ikke i kraft:** {meta.get('ikraft') or 'ukjent dato'}"
    if meta["departement"]:
        linje += f". Forvaltes av: {meta['departement']}"
    return linje + "."


def eu_henvisninger(mappe: Path, lovnavn: str, eu_mapper: dict, norske: dict, nevnt: dict) -> list:
    """Finner EU-rettsakter som lov- og forskriftsteksten viser til med nummer."""
    treff: dict = {}
    for fil in sorted(list((mappe / "lov").glob("*.md")) + list((mappe / "forskrifter").rglob("*.md"))):
        for n in eumodul.finn_henvisninger(fil.read_text(encoding="utf-8")):
            treff.setdefault(n, []).append(fil)
    if not treff:
        return []
    ut = ["## EU-rettsakter som teksten viser til", "",
          "Funnet automatisk ved søk etter rettsaktnummer. Stier til `regelverk/eu/` er fra roten av basen.", ""]
    for n in sorted(treff, key=lambda k: (k not in eu_mapper, k)):
        filer = treff[n]
        vis = ", ".join(f"`{f.relative_to(mappe).as_posix()}`" for f in filer[:8])
        if len(filer) > 8:
            vis += f" og {len(filer) - 8} til"
        if n in eu_mapper:
            a = eu_mapper[n]
            ut.append(f"- **{eumodul.visningsnavn(n)}** ({a['navn']}) – i basen: `{a['mappe']}/VEIVISER.md`. Nevnt i {vis}")
            norske.setdefault(n, {}).setdefault(lovnavn, []).extend(f.relative_to(ROT).as_posix() for f in filer)
        else:
            ut.append(f"- {eumodul.visningsnavn(n)} – ikke i basen. Nevnt i {vis}")
            nevnt.setdefault(n, {})[lovnavn] = len(filer)
    return ut + [""]


def skriv_nevnte(nevnt: dict) -> None:
    linjer = [
        "# EU-rettsakter som norsk tekst i basen viser til, men som ikke ligger i basen",
        "",
        "Genereres av `verktoy/bygg.py` ved hvert bygg. Bruk listen til å velge hvilke rettsakter som skal legges inn.",
        "",
        "| Rettsakt | Antall filer | Regelverk |",
        "|---|---|---|",
    ]
    for n, lover in sorted(nevnt.items(), key=lambda kv: -sum(kv[1].values())):
        linjer.append(f"| {eumodul.visningsnavn(n)} | {sum(lover.values())} | {', '.join(sorted(lover))} |")
    (ROT / "regelverk" / "eu").mkdir(parents=True, exist_ok=True)
    (ROT / "regelverk" / "eu" / "nevnte-rettsakter.md").write_text("\n".join(linjer) + "\n", encoding="utf-8")


def refid_for(sti: Path) -> str:
    """DokumentID i gjeldende tekst: 'NL/lov/1988-04-29-21' -> 'lov/1988-04-29-21'."""
    m = re.search(r'<dd class="dokid"[^>]*>\s*([^<\s]+)', sti.read_text(encoding="utf-8", errors="ignore"))
    return m.group(1).split("/", 1)[1] if m and "/" in m.group(1) else ""


def vedtatte_endringer(kilde: Path, oppslag: dict, config: dict, lokal: bool, merknader: list) -> dict:
    """Endringer fra Lovtidend som ikke er tatt inn i gjeldende tekst, per dokument (refid)."""
    maal = {}
    for lov in config["lover"]:
        for dokid in [lov["lov"]] + [fs["id"] for fs in lov.get("forskrifter", [])]:
            sti = finn(oppslag, dokid)
            if sti and refid_for(sti):
                maal[refid_for(sti)] = sti
    try:
        filer = sorted((kilde / "lovtidend").glob("*.tar.bz2")) if lokal else endringsmodul.last_ned(kilde / "lovtidend")
        if not filer:
            merknader.append("Fant ikke Lovtidend-datasettene; vedtatte endringer er ikke sjekket")
            return {}
        return endringsmodul.finn_ventende(filer, maal, date.today())
    except Exception as e:  # noqa: BLE001
        # Lovteksten skal fortsatt bygges selv om Lovtidend ikke kan leses
        merknader.append(f"Vedtatte endringer er ikke sjekket: {type(e).__name__}: {e}")
        return None


# Store regelverk får innholdslisten delt i egne filer under <mappe>/innhold/, så veiviseren holder seg liten.
DEL_OVER = 30_000          # tegn i hele innholdslisten før den deles
PER_KAPITTEL = 15_000      # et dokument med lengre liste enn dette deles per kapittel (loven alltid)
INNHOLD = "innhold"


def filnavn_kapittel(prefiks: str, tittel: str, nr: int) -> str:
    m = re.match(r"(Kapittel|Kap\.|Del)\s+([0-9]+\s*[A-Za-z]?|[IVXLC]+)\b", tittel)
    if m:
        hode = "del" if m.group(1) == "Del" else "kapittel"
        return f"{prefiks}-{hode}-" + re.sub(r"\s+", "", m.group(2)).lower() + ".md"
    return f"{prefiks}-{nr:02d}.md"


def paragrafspenn(oppf: list) -> str:
    ps = [t.split(".")[0].lstrip("§ ").strip() for t, f in oppf if f.stem.startswith("par-") and t.startswith("§")]
    if not ps:
        return f"{len(oppf)} fil" + ("er" if len(oppf) != 1 else "")
    if len(ps) == 1:
        return f"§ {ps[0]}"
    return f"§§ {ps[0]} til {ps[-1]}, {len(ps)} paragrafer"


def innhold(mappe: Path, lovnavn: str, kapitler: list, forskriftsblokker: list, liste, kildelinjer=None) -> list:
    """«Innhold»-delen av veiviseren. Over DEL_OVER tegn deles den i filer under innhold/,
    og veiviseren får en innholdsfortegnelse med én linje per lovkapittel og forskrift
    (eller per kapittel i forskrifter med lang liste)."""
    utmappe = mappe / INNHOLD
    lovdel = liste(lovnavn, kapitler, er_loven=True)
    fdeler = [liste(navn, fkap) for navn, fkap in forskriftsblokker]
    total = len("\n".join(lovdel)) + sum(len("\n".join(d)) for d in fdeler)
    if utmappe.exists():
        shutil.rmtree(utmappe)
    if total <= DEL_OVER:
        ut = ["## Innhold", ""] + lovdel
        for d in fdeler:
            ut += d
        return ut

    utmappe.mkdir(parents=True)
    rot = mappe.relative_to(ROT).as_posix()
    brukt = set()

    kildelinjer = kildelinjer or {}

    def skriv(filnavn: str, tittel: str, linjer: list, kilde: str = "") -> str:
        stamme = filnavn[:-3]
        n = 2
        while filnavn in brukt:
            filnavn = f"{stamme}-{n}.md"
            n += 1
        brukt.add(filnavn)
        hode = [f"# {tittel}", "",
                f"Del av innholdslisten for {lovnavn}. Stiene er relative til `{rot}/`. "
                "Åpne paragraffilen før du svarer.", ""]
        if kilde:
            hode += [f"Kilde: {kilde}", ""]
        (utmappe / filnavn).write_text("\n".join(hode + linjer).rstrip() + "\n", encoding="utf-8")
        return f"{INNHOLD}/{filnavn}"

    def per_kapittel(navn: str, kap: list, prefiks: str, er_loven: bool) -> list:
        ut = []
        for nr, (kaptittel, oppf) in enumerate(kap, 1):
            if not oppf:
                continue
            etikett = kaptittel or "Uten kapittel"
            filnavn = filnavn_kapittel(prefiks, kaptittel, nr) if kaptittel else f"{prefiks}-uten-kapittel.md"
            if len(oppf) == 1:
                # Én fil i kapitlet: vis rett til den
                tittel, fil = oppf[0]
                ut.append(f"- {etikett}: {tittel} – `{fil.relative_to(mappe).as_posix()}`")
                continue
            linjer = liste(navn, [(kaptittel, oppf)], er_loven=er_loven, indekser=False)[2:]
            sti = skriv(filnavn, f"{navn}: {etikett}", linjer, kildelinjer.get(navn, ""))
            ut.append(f"- {etikett} ({paragrafspenn(oppf)}) – `{sti}`")
        return ut

    ut = ["## Innhold", "",
          "Innholdslisten er delt fordi regelverket er stort. Finn kapitlet eller forskriften under, "
          "åpne innholdsfilen, og åpne deretter paragraffilen. Stiene i innholdsfilene er relative til "
          f"`{rot}/`.", "", f"### {lovnavn}", ""]
    ut += per_kapittel(lovnavn, kapitler, "lov", True) + [""]
    if forskriftsblokker:
        ut += ["### Forskrifter", ""]
    for (navn, fkap), d in zip(forskriftsblokker, fdeler):
        oppf = [o for _, kap in fkap for o in kap]
        if not oppf:
            continue
        slug = oppf[0][1].parent.name
        if len("\n".join(d)) > PER_KAPITTEL and sum(1 for _, k in fkap if k) > 1:
            ut += ["", f"**{navn}**", ""] + per_kapittel(navn, fkap, slug, False) + [""]
        else:
            sti = skriv(f"{slug}.md", navn, d[2:], kildelinjer.get(navn, ""))
            ut.append(f"- {navn} ({paragrafspenn(oppf)}) – `{sti}`")
    return ut + [""]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kilde", type=Path, help="mappe med utpakkede datasett")
    args = ap.parse_args()

    kilde = args.kilde or ROT / ".lovdata"
    if not args.kilde:
        last_ned(kilde)
    oppslag = lag_oppslag(kilde)
    config = json.loads((ROT / "regelverk.json").read_text(encoding="utf-8"))

    feil: list = []
    merknader: list = []
    indeks = ["lov\tdokument\tparagraf\tsti"]
    lovliste = []
    eu_mapper = {eumodul.nokkel_fra_celex(a["celex"]): a for a in config.get("eu", [])}
    norske_henvisninger: dict = {}
    nevnt_ikke_i_basen: dict = {}
    ventende = vedtatte_endringer(kilde, oppslag, config, bool(args.kilde), merknader)

    for lov in config["lover"]:
        mappe = ROT / lov["mappe"]
        lovfil = finn(oppslag, lov["lov"])
        if not lovfil:
            feil.append(f"Fant ikke {lov['lov']} ({filnavn_for(lov['lov'])}) i datasettene")
            continue
        meta, kapitler = bygg_dokument(lovfil, mappe / "lov", lov["navn"], feil)
        if meta is None:
            continue
        etikett = "Lov" if lov["lov"].startswith("LOV") else "Forskrift/instruks"
        linjer = ["## Kilder", "", f"- **{etikett}:** {kilde_linje(meta)}"]
        forskriftsblokker = []
        fs_kilder = {}
        dokumenter = [(refid_for(lovfil), lov["navn"], mappe / "lov")]
        for fs in lov.get("forskrifter", []):
            fsfil = finn(oppslag, fs["id"])
            if not fsfil:
                feil.append(f"Fant ikke {fs['id']} ({filnavn_for(fs['id'])}) i datasettene")
                continue
            fmeta, fkap = bygg_dokument(
                fsfil, mappe / "forskrifter" / fs["slug"], fs["navn"], feil
            )
            if fmeta is None:
                continue
            linjer.append(f"- **Forskrift:** {kilde_linje(fmeta)}")
            forskriftsblokker.append((fs["navn"], fkap))
            fs_kilder[fs["navn"]] = kilde_linje(fmeta)
            dokumenter.append((refid_for(fsfil), fs["navn"], mappe / "forskrifter" / fs["slug"]))

        if ventende is None:
            endringsavsnitt = ["## Vedtatte endringer som ikke er i kraft", "",
                               "Kunne ikke sjekkes ved siste bygg. Sjekk Lovdata.", ""]
        else:
            endringsavsnitt = endringsmodul.skriv(ROT, mappe, dokumenter, ventende, indeks, lov["navn"])
        har_ventende = (mappe / endringsmodul.MAPPE).is_dir()

        rundskriv = rundskriv_per_paragraf(mappe)
        eu_avsnitt = eu_henvisninger(mappe, lov["navn"], eu_mapper, norske_henvisninger, nevnt_ikke_i_basen)

        def liste(navn, kap, er_loven=False, indekser=True):
            ut = [f"### {navn}", ""]
            for kaptittel, oppf in kap:
                if kaptittel:
                    ut += [f"**{kaptittel}**", ""]
                for tittel, fil in oppf:
                    rel = fil.relative_to(mappe).as_posix()
                    linje = f"- {tittel} – `{rel}`"
                    if er_loven and fil.stem.startswith("par-") and fil.stem[4:] in rundskriv:
                        linje += " (rundskriv: " + ", ".join(f"`{r}`" for r in rundskriv[fil.stem[4:]]) + ")"
                    ut.append(linje)
                    if indekser:
                        indeks.append(f"{lov['navn']}\t{navn}\t{tittel}\t{fil.relative_to(ROT).as_posix()}")
                ut.append("")
            return ut

        linjer += [""] + tolkningskilder(mappe) + endringsavsnitt
        innholdslinjer = innhold(mappe, lov["navn"], kapitler, forskriftsblokker, liste, fs_kilder)
        if (mappe / INNHOLD).is_dir():
            # Delt veiviser: kildelisten for forskriftene flyttes til en egen fil
            fs_linjer = [l for l in linjer if l.startswith("- **Forskrift:**")]
            if fs_linjer:
                (mappe / INNHOLD / "kilder.md").write_text(
                    f"# {lov['navn']}: kilder for forskriftene\n\n" + "\n".join(fs_linjer) + "\n", encoding="utf-8")
                pos = linjer.index(fs_linjer[0])
                linjer = [l for l in linjer if l not in fs_linjer]
                linjer.insert(pos, f"- **Forskrifter:** {len(fs_linjer)} forskrift{'er' if len(fs_linjer) != 1 else ''}. Lovdata-ID, sist endret i kraft "
                                   f"og hvem som forvalter dem, står i `{INNHOLD}/kilder.md`.")
        linjer += innholdslinjer
        linjer += eu_avsnitt
        ekstra = ekstra_kilder(mappe, lov["navn"], indeks)
        if ekstra:
            linjer += ["## Andre kilder", "", "Dette er ikke lov- eller forskriftstekst.", ""] + ekstra

        skjelett = f"# {lov['navn']}: veiviser\n\n_Håndskrevet veiledning mangler ennå._\n"
        erstatt_auto(mappe / "VEIVISER.md", "\n".join(linjer), skjelett)
        merk = " · **vedtatte endringer venter**" if har_ventende else ""
        lovliste.append(f"| {lov['navn']} | `{lov['mappe']}/VEIVISER.md` | {status(meta)}{merk} |")

    # Tariffavtaler bygges bare av innboksen når en ny utgave lastes opp. Her tas radene med videre.
    forrige = (ROT / "indeks.tsv").read_text(encoding="utf-8").splitlines() if (ROT / "indeks.tsv").exists() else []
    for a in config.get("avtaler", []):
        indeks += [linje for linje in forrige if linje.startswith(f"{a['navn']}\t")]

    # EU-rettsakter
    for a in config.get("eu", []):
        info = eumodul.bygg_rettsakt(ROT, a, feil, merknader)
        if not info:
            continue
        if not info.get("beholdt"):
            skjelett = f"# {a['navn']}: veiviser\n\n_Håndskrevet veiledning mangler ennå._\n"
            erstatt_auto(ROT / a["mappe"] / "VEIVISER.md", eumodul.veiviser_blokk(ROT, info, norske_henvisninger), skjelett)
        for _, tittel, fil in info["oppforinger"]:
            indeks.append(f"{a['navn']}\tEU-rettsakt\t{tittel}\t{fil.relative_to(ROT).as_posix()}")
        for fil in sorted((ROT / a["mappe"] / "merknader").glob("*.md")):
            indeks.append(f"{a['navn']}\tMerknader\t{tittel_for(fil)}\t{fil.relative_to(ROT).as_posix()}")
        # Rundskriv til rettsakten (R45) bygges av sin egen jobb, verktoy/r45.py. Her tas radene med videre.
        indeks += [linje for linje in forrige if linje.split("\t")[-1].startswith(a["mappe"] + "/rundskriv/")]
    skriv_nevnte(nevnt_ikke_i_basen)

    (ROT / "indeks.tsv").write_text("\n".join(indeks) + "\n", encoding="utf-8")
    tabell = ["| Regelverk | Veiviser | Sist endret i kraft |", "|---|---|---|"] + lovliste
    erstatt_auto(ROT / "CLAUDE.md", "\n".join(tabell), "# Regelverksbasen\n")
    avtalemodul.oppdater_claude(config)

    for m in merknader:
        print(f"MERK: {m}")

    if feil:
        print("FEIL:")
        for f in feil:
            print(f"  {f}")
        return 1
    print(f"Ferdig: {len(indeks) - 1} paragrafer i indeksen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

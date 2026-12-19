#!/usr/bin/env python3
"""
Henter Finansdepartementets R-rundskriv (PDF) fra regjeringen.no og legger teksten inn i basen.

Bruk:
    python3 verktoy/fin_rundskriv_hent.py           ser etter nye utgaver og nye rundskriv
    python3 verktoy/fin_rundskriv_hent.py --tving   leser alle på nytt (prøver alle år for de faste)

To slags rundskriv:

  Faste rundskriv (R-101, R-110 osv.) gjelder til de erstattes av en ny utgave med samme nummer.
    Budsjettrundskrivene (BUDSJETT under) legges i veiledere/budsjettrundskriv/faste/, de andre,
    som er fastsatt med hjemmel i økonomiregelverket, i regelverk/okonomiregelverket/rundskriv/
    finansdepartementet/. Bare nyeste utgave ligger inne.
  Årlige rundskriv (R-1/2026, R-2/2026 …) gjelder ett budsjett- eller regnskapsår, f.eks.
    hovedbudsjettskrivet (R-4 om våren) og retningslinjene for marskonferansen. De legges i
    veiledere/budsjettrundskriv/ÅR/. De to siste årene ligger inne, eldre år fjernes.

Rundskrivlistene på regjeringen.no stenges for automatisk henting, men PDF-ene under /globalassets/
kan hentes. Rundskrivene finnes derfor ved å prøve de faste filnavnene (FASTE_MØNSTRE og
ÅRLIGE_MØNSTRE). Bytter departementet mønster, finnes ikke nye rundskriv lenger: da må et nytt
mønster legges til her.

Status står i veiledere/budsjettrundskriv/rundskriv.tsv. En rapport til commit-meldingen skrives
til fin-rundskriv-rapport.txt når noe er endret.
"""

import argparse
import datetime
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from basekonfig import ROT  # noqa: E402

VERT = "https://www.regjeringen.no"
UA = "Mozilla/5.0 (regelverksbasen; Offallnor/offdocs)"
PAUSE = 0.5
BUDSJETT_MAPPE = ROT / "veiledere" / "budsjettrundskriv"
OKREG_MAPPE = ROT / "regelverk" / "okonomiregelverket" / "rundskriv" / "finansdepartementet"
STATUS = BUDSJETT_MAPPE / "rundskriv.tsv"
RAPPORT = ROT / "fin-rundskriv-rapport.txt"

# Faste rundskriv om budsjett og bevilgninger. De andre faste er fastsatt med hjemmel i
# økonomiregelverket og legges under det.
BUDSJETT = {101, 108, 109, 110, 112, 116}
FASTE = range(101, 131)
FØRSTE_ÅR_FASTE = 2010
ÅRLIGE_ÅR = 2          # antall år med årlige rundskriv som ligger inne (pluss neste år i desember)
MAKS_BOM = 3           # årlige: så mange numre på rad uten treff før vi slutter å lete

FASTE_MØNSTRE = [
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/faste/r_{n}_{y}.pdf",
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/faste/r-{n}_{y}.pdf",
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/faste/r-{n}-{y}.pdf",
    "/globalassets/departementene/fin/rundskriv/faste/r-{n}-{y}.pdf",
    "/globalassets/departementene/fin/rundskriv/faste/r_{n}_{y}.pdf",
]
ÅRLIGE_MØNSTRE = [
    "/globalassets/departementene/fin/rundskriv/arlige/{y}/r-{n}-{y}.pdf",
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/arlige/{y}/r{n}-{y}.pdf",
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/arlige/{y}/r-{n}-{y}.pdf",
    "/globalassets/upload/fin/vedlegg/okstyring/rundskriv/arlige/{y}/r_{n}_{y}.pdf",
]

MÅNEDER = ("januar februar mars april mai juni juli august september oktober november desember").split()
DATO = re.compile(r"\b(\d{1,2})\.\s*(" + "|".join(MÅNEDER) + r")\s+(\d{4})\b|\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b",
                  re.I)
HODE = re.compile(r"^(?:(?:rundskriv|nr\.?|vår ref|deres ref|dato|samtlige|alle departement\w*|statsministerens kontor|"
                  r"riksrevisjonen|ifølge liste|arbeids- og sosialdepartementet)\b|r\s*$|r-\d|[\d/ .-]+[a-z]{0,3}$|"
                  r"[a-zæøå]{0,3}\s*\d)", re.I)


def finnes(sti: str) -> bool:
    req = urllib.request.Request(VERT + sti, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            ok = r.status == 200 and r.geturl().startswith(VERT)
    except urllib.error.HTTPError as e:
        if e.code not in (404, 410):
            print(f"  HTTP {e.code}: {sti}", flush=True)
        ok = False
    except Exception as e:  # noqa: BLE001
        print(f"  {type(e).__name__}: {sti}", flush=True)
        ok = False
    time.sleep(PAUSE)
    return ok


def last_ned(sti: str) -> bytes:
    req = urllib.request.Request(VERT + sti, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read(30 * 1024 * 1024)
    time.sleep(PAUSE)
    if not data.startswith(b"%PDF"):
        raise ValueError(f"ikke PDF: {sti}")
    return data


def les_status() -> dict:
    ut = {}
    if STATUS.exists():
        linjer = STATUS.read_text(encoding="utf-8").splitlines()
        felt = linjer[0].split("\t")
        for linje in linjer[1:]:
            rad = dict(zip(felt, linje.split("\t")))
            ut[rad["nummer"]] = rad
    return ut


def skriv_status(status: dict):
    felt = ["nummer", "art", "aar", "tittel", "dato", "kilde", "sha256", "sti"]
    rader = sorted(status.values(), key=lambda r: (r["art"], -int(r["aar"]) if r["art"] == "årlig" else 0,
                                                   int(re.search(r"R-(\d+)", r["nummer"]).group(1))))
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text("\t".join(felt) + "\n" + "".join("\t".join(r.get(f, "") for f in felt) + "\n" for r in rader),
                      encoding="utf-8")


def tekst_fra_pdf(data: bytes) -> list:
    """Tekst per side."""
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "r.pdf"
        pdf.write_bytes(data)
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
        sider = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
        ut = []
        for s in range(1, sider + 1):
            t = subprocess.run(["pdftotext", "-f", str(s), "-l", str(s), str(pdf), "-"],
                               capture_output=True, text=True, check=True).stdout
            ut.append(t.replace("\f", "").strip())
        return ut


def dato_og_tittel(første: str) -> tuple:
    linjer = [linje.strip() for linje in første.splitlines() if linje.strip()]
    dato, tittel = "", ""
    for i, linje in enumerate(linjer[:40]):
        m = DATO.search(linje)
        if not m:
            continue
        if m.group(1):
            d = datetime.date(int(m.group(3)), MÅNEDER.index(m.group(2).lower()) + 1, int(m.group(1)))
        else:
            d = datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        dato = d.isoformat()
        deler = []
        for neste in linjer[i + 1:i + 10]:
            if not deler:
                if HODE.match(neste) or DATO.search(neste):
                    continue
            else:
                # Tittelen fortsetter på neste linje bare når linjen begynner med liten bokstav,
                # eller når hele tittelen står med store bokstaver.
                fortsetter = neste[:1].islower() or re.fullmatch(r"\d{4}", neste) is not None or (neste.isupper() and all(d.isupper() for d in deler))
                if not fortsetter:
                    break
            if neste.lower().startswith(("1.", "innhold", "innhald", "rundskrivet er", "det vises")):
                break
            deler.append(neste)
            if len(" ".join(deler)) > 160 or neste.endswith("."):
                break
        tittel = " ".join(deler)
        break
    tittel = re.sub(r"\s+", " ", tittel).strip(" –-")
    if tittel.isupper():
        tittel = tittel.capitalize()
    return dato, tittel


def slug(tekst: str) -> str:
    t = tekst.lower().replace("æ", "ae").replace("ø", "o").replace("å", "a")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60].strip("-")


def skriv_fil(fil: Path, nummer: str, tittel: str, dato: str, kilde: str, sider: list, art: str):
    idag = datetime.date.today().isoformat()
    hode = [
        "---",
        'rundskriv: "Finansdepartementets rundskriv"',
        f'nummer: "{nummer}"',
        f'tittel: "{tittel}"',
        f'dato: "{dato}"',
        'utgiver: "Finansdepartementet"',
        f'kilde: "{kilde}"',
        f'hentet: "{idag}"',
        "---",
        "",
        f"# {nummer} {tittel}",
        "",
        f"> Finansdepartementets rundskriv {nummer}, {dato}. Teksten er hentet automatisk fra PDF-en på "
        f"regjeringen.no ({kilde}). Tabeller kan være forskjøvet: kontroller tall mot PDF-en. "
        + ("Rundskrivet gjelder til det erstattes av en ny utgave med samme nummer."
           if art == "fast" else "Rundskrivet gjelder arbeidet med budsjettet eller regnskapet for ett år."),
        "",
    ]
    tekst = []
    for i, side in enumerate(sider, 1):
        tekst += [f"[Side {i}]", "", side, ""]
    fil.parent.mkdir(parents=True, exist_ok=True)
    fil.write_text("\n".join(hode + tekst).rstrip() + "\n", encoding="utf-8")


def oversikt(status: dict):
    """oversikt.md i begge mappene, laget fra status."""
    faste_b = [r for r in status.values() if r["art"] == "fast" and r["sti"].startswith("veiledere/")]
    faste_o = [r for r in status.values() if r["art"] == "fast" and r["sti"].startswith("regelverk/")]
    årlige = [r for r in status.values() if r["art"] == "årlig"]
    nr = lambda r: int(re.search(r"R-(\d+)", r["nummer"]).group(1))  # noqa: E731

    def tabell(rader, rot):
        ut = ["| Rundskriv | Tittel | Dato | Fil |", "|---|---|---|---|"]
        for r in rader:
            ut.append(f"| {r['nummer']} | {r['tittel']} | {r['dato']} | `{(ROT / r['sti']).relative_to(rot).as_posix()}` |")
        return ut

    b = ["# Finansdepartementets budsjettrundskriv", "",
         "Rundskriv fra Finansdepartementet om arbeidet med statsbudsjettet og statsregnskapet. Teksten er hentet "
         "automatisk fra PDF-ene på regjeringen.no hver uke. Oversikten lages av `verktoy/fin_rundskriv_hent.py` "
         "og redigeres ikke for hånd.", "",
         "Rundskriv er retningslinjer og krav fra Finansdepartementet til departementene, ikke lov eller forskrift. "
         "Bevilgningsreglementet og veilederen i statlig budsjettarbeid ligger i `veiledere/statlig-budsjettarbeid/`.", "",
         "## Faste rundskriv om budsjett og bevilgninger", "",
         "Gjelder til de erstattes. Bare nyeste utgave ligger inne.", ""]
    b += tabell(sorted(faste_b, key=nr), ROT / "veiledere" / "budsjettrundskriv") + [""]
    for år in sorted({r["aar"] for r in årlige}, reverse=True):
        b += [f"## Årlige rundskriv {år}", ""]
        b += tabell(sorted((r for r in årlige if r["aar"] == år), key=nr), ROT / "veiledere" / "budsjettrundskriv")
        b += [""]
    b += ["Rundskrivene om økonomistyring (regnskap, kontoplan, internrevisjon, tildelingsbrev og årsrapport) ligger "
          "under økonomiregelverket: `regelverk/okonomiregelverket/rundskriv/finansdepartementet/oversikt.md`.", ""]
    (BUDSJETT_MAPPE / "oversikt.md").write_text("\n".join(b), encoding="utf-8")

    o = ["# Finansdepartementets rundskriv til økonomiregelverket", "",
         "Faste rundskriv fra Finansdepartementet, de fleste fastsatt med hjemmel i reglement for økonomistyring i "
         "staten § 3. De utfyller økonomiregelverket og er ikke lov eller forskrift. Bare nyeste utgave ligger inne. "
         "Teksten hentes automatisk fra PDF-ene på regjeringen.no hver uke.", "",
         "Budsjettrundskrivene, også hovedbudsjettskrivet og R-110 om fullmakter, ligger i "
         "`veiledere/budsjettrundskriv/oversikt.md`.", ""]
    o += tabell(sorted(faste_o, key=nr), OKREG_MAPPE) + [""]
    OKREG_MAPPE.mkdir(parents=True, exist_ok=True)
    (OKREG_MAPPE / "oversikt.md").write_text("\n".join(o), encoding="utf-8")


def legg_inn(status: dict, nøkkel: str, art: str, år: int, sti: str, mappe: Path, endret: list):
    data = last_ned(sti)
    sha = hashlib.sha256(data).hexdigest()
    gammel = status.get(nøkkel)
    if gammel and gammel["sha256"] == sha and (ROT / gammel["sti"]).exists():
        return
    sider = tekst_fra_pdf(data)
    if sum(len(s) for s in sider) < 200:
        print(f"  {nøkkel}: lite tekst i PDF-en (skannet?), ikke lagt inn: {sti}", flush=True)
        endret.append(f"{nøkkel}: ikke lagt inn, PDF-en har nesten ingen tekst ({VERT + sti})")
        return
    dato, tittel = dato_og_tittel(sider[0])
    tittel = tittel or "(uten tittel)"
    n = re.search(r"R-(\d+)", nøkkel).group(1)
    fil = mappe / (f"r-{n}-{slug(tittel)}.md")
    if gammel and (ROT / gammel["sti"]).exists() and (ROT / gammel["sti"]) != fil:
        (ROT / gammel["sti"]).unlink()
    nummer = f"R-{n}/{år}"
    skriv_fil(fil, nummer, tittel, dato, VERT + sti, sider, art)
    status[nøkkel] = {"nummer": nøkkel, "art": art, "aar": str(år), "tittel": tittel, "dato": dato,
                      "kilde": VERT + sti, "sha256": sha, "sti": fil.relative_to(ROT).as_posix()}
    hva = "ny utgave" if gammel and gammel["aar"] != str(år) else ("endret" if gammel else "ny")
    endret.append(f"{nummer} {tittel} ({hva})")
    print(f"  {nummer} {tittel} -> {fil.relative_to(ROT)}", flush=True)


def faste(status: dict, tving: bool, idag: datetime.date, endret: list):
    for n in FASTE:
        nøkkel = f"R-{n}"
        gammel = status.get(nøkkel)
        if gammel and not tving:
            # En ny utgave får årstallet den kommer ut, så det holder å se på i fjor, i år og neste år
            år_fra = max(int(gammel["aar"]), idag.year - 1)
        elif n <= 120 or tving:
            år_fra = FØRSTE_ÅR_FASTE
        else:
            år_fra = idag.year - 1     # nye numre: bare nylige utgaver
        funnet = None
        for y in range(idag.year + 1, år_fra - 1, -1):
            for m in FASTE_MØNSTRE:
                sti = m.format(n=n, y=y)
                if finnes(sti):
                    funnet = (y, sti)
                    break
            if funnet:
                break
        if not funnet:
            continue
        y, sti = funnet
        mappe = BUDSJETT_MAPPE / "faste" if n in BUDSJETT else OKREG_MAPPE
        if gammel and gammel["aar"] == str(y) and gammel["kilde"] == VERT + sti and not tving:
            continue
        legg_inn(status, nøkkel, "fast", y, sti, mappe, endret)


def årlige(status: dict, idag: datetime.date, endret: list):
    # Inneværende og forrige år, og i desember også neste år (R-1 for neste år kommer da)
    år = list(range(idag.year - ÅRLIGE_ÅR + 1, idag.year + 1)) + ([idag.year + 1] if idag.month == 12 else [])
    for y in år:
        bom = 0
        n = 0
        while bom < MAKS_BOM:
            n += 1
            nøkkel = f"R-{n}/{y}"
            if nøkkel in status and (ROT / status[nøkkel]["sti"]).exists():
                bom = 0
                continue
            treff = next((m.format(n=n, y=y) for m in ÅRLIGE_MØNSTRE if finnes(m.format(n=n, y=y))), None)
            if not treff:
                bom += 1
                continue
            bom = 0
            legg_inn(status, nøkkel, "årlig", y, treff, BUDSJETT_MAPPE / str(y), endret)
    # Eldre år fjernes
    for nøkkel, r in list(status.items()):
        if r["art"] == "årlig" and int(r["aar"]) < min(år):
            (ROT / r["sti"]).unlink(missing_ok=True)
            del status[nøkkel]
            endret.append(f"{nøkkel} fjernet (eldre enn {min(år)})")
    for d in BUDSJETT_MAPPE.glob("[0-9][0-9][0-9][0-9]"):
        if d.is_dir() and int(d.name) < min(år):
            shutil.rmtree(d)


def nye_titler(status: dict):
    """Leser tittel og dato på nytt fra side 1 i filene og skriver dem om (etter endring i dato_og_tittel)."""
    for nøkkel, r in status.items():
        gammel = ROT / r["sti"]
        tekst = gammel.read_text(encoding="utf-8")
        sider = [s.strip() for s in re.split(r"^\[Side \d+\]$", tekst.split("\n---\n", 1)[1], flags=re.M)[1:]]
        dato, tittel = dato_og_tittel(sider[0])
        tittel = tittel or "(uten tittel)"
        n = re.search(r"R-(\d+)", nøkkel).group(1)
        fil = gammel.parent / f"r-{n}-{slug(tittel)}.md"
        gammel.unlink()
        skriv_fil(fil, f"R-{n}/{r['aar']}", tittel, dato, r["kilde"], sider, r["art"])
        r.update(tittel=tittel, dato=dato, sti=fil.relative_to(ROT).as_posix())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tving", action="store_true")
    p.add_argument("--titler", action="store_true", help="les tittel og dato på nytt fra filene, uten å hente")
    a = p.parse_args()
    idag = datetime.date.today()
    status = les_status()
    endret = []
    if a.titler:
        nye_titler(status)
        skriv_status(status)
        oversikt(status)
        return
    print("Faste rundskriv", flush=True)
    faste(status, a.tving, idag, endret)
    print("Årlige rundskriv", flush=True)
    årlige(status, idag, endret)
    skriv_status(status)
    oversikt(status)
    if endret:
        RAPPORT.write_text("Finansdepartementets rundskriv: oppdatert\n\n" + "\n".join(f"- {e}" for e in endret) + "\n",
                           encoding="utf-8")
    print(f"{len(endret)} endringer", flush=True)


if __name__ == "__main__":
    main()

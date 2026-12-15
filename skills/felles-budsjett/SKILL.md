---
name: "felles-budsjett"
description: "Statsbudsjettet - bevilgninger per kapittel og post i Prop. 1 S (arbeid, velferd og integrering, og kunnskapsområdet: barnehage, skole, høyere utdanning, forskning, Lånekassen), begrunnelser og satsinger, totaler fra Gul bok og økonomiske anslag fra Nasjonalbudsjettet. Også budsjettavtalen og budsjettforliket, Stortingets vedtak (saldert budsjett, revidert nasjonalbudsjett, nysaldering), statsregnskapet, partienes alternative budsjetter og forslag i budsjettinnstillingene, og svar på budsjettspørsmål fra finanskomiteen («hva koster det å …»). Dekker også budsjettprosessen og bevilgningsreglementet med Finansdepartementets veileder i statlig budsjettarbeid: rammebudsjettering, «kan overføres», merinntektsfullmakt og R-110. Bruk ved spørsmål om budsjett, bevilgninger eller hvor mye penger som går til et tiltak, en ytelse eller en institusjon, også uten kapittelnummer. Også når brukeren spør hva basen inneholder, eller har funnet feil eller mangler. Svar ikke fra hukommelsen."
---

# Statsbudsjettet

**Versjon 2026-12-15.** Hent også `https://raw.githubusercontent.com/Offallnor/offdocs/main/SKILLVERSJONER.md`. Står det en nyere versjon for denne skillen der, avslutt svaret med en skillelinje og denne linjen, etter eventuelle kilder: «**Ny versjon:** Det finnes nyere versjoner av de felles skillene. Si "oppdater skillene" for å få dem.» Si det bare én gang i samtalen. Står det et driftsvarsel der for et område svaret bygger på, si kort aller først i svaret, før selve svaret, at det nyeste fra kilden kan mangle. Feiler hentingen, la det være.

Budsjettdokumentene ligger ikke i denne skillen. De ligger i et felles repo på GitHub og hentes ved hvert oppslag.

## Fremgangsmåte

1. Hent `https://raw.githubusercontent.com/Offallnor/offdocs/main/budsjett/VEIVISER.md` med `curl -sL` i kodeverktøyet, eller med hentverktøyet ditt. Følg den.
2. Finn riktig dokument og fil i veiviseren. Vet du kapittelet, gå rett til kapittelfilen. Alle stier er relative til `https://raw.githubusercontent.com/Offallnor/offdocs/main/`.
3. Svar med kilde: dokument, kapittel og post, og om tallet er forslag, saldert budsjett, regnskap eller anslag.
4. **Spør brukeren hva basen inneholder, eller har brukeren funnet en feil eller noe som mangler,** hent `https://raw.githubusercontent.com/Offallnor/offdocs/main/OM-BASENE.md` og følg den. Meldinger om feil, mangler og ønsker går på e-post til redaktøren for basene. Adressen står i skillen `felles-intern`.
5. Hvis hentingen feiler: se «Hvis hentingen feiler» under.
6. Gjelder spørsmålet et budsjettår som ikke ligger i veiviseren, si det, og vis til regjeringen.no.

## Hvis hentingen feiler

Svar ikke fra hukommelsen. Ser feilen ut som en sperre (for eksempel 403, «not allowed», «blocked» eller nektet tilkobling), si dette, med nettstedet fra adressen som feilet:

«Jeg fikk ikke hentet budsjettdokumentene, fordi Claude ikke har lov til å hente fra nettstedet [nettsted]. Du kan åpne for det selv: Gå til Innstillinger → Funksjoner. Under «Kodekjøring og filoppretting i skyen» skroller du ned til «Tillatelsesliste for domener» og legger til [nettsted]. Spør meg igjen etterpå, gjerne i en ny samtale. Har du Claude på engelsk, si fra, så får du navnene på engelsk.»

Ber brukeren om engelske navn, eller skriver brukeren på engelsk, bruk Settings → Capabilities, «Code execution and file creation» og listen over tillatte domener lenger ned på siden. Nettstedsnavnet er det eneste tekniske ordet som skal stå i svaret.

Ved andre feil: «Jeg fikk ikke hentet budsjettdokumentene nå. Prøv igjen litt senere.»

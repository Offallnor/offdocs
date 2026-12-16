# SSB – slik henter du tall

Gjelder når du bruker SSB-tilkoblingen med verktøyene `ssb_search`, `ssb_table_metadata`, `ssb_get_data` og `ssb_get_url`. Hvilken tabell som svarer på hva, står i `data/ssb.md`. Er tilkoblingen ikke tilgjengelig, henvis brukeren til https://www.ssb.no/statbank og foreslå søkeord og variabler å se etter.

## Arbeidsflyt

1. **Avklar behovet.** Fenomen, geografi (landet, fylke, kommune), tidsperiode og nedbrytning (kjønn, alder, næring). Er spørsmålet vagt, still ett oppfølgingsspørsmål.
2. **Søk med `ssb_search`.** Bruk norske fagtermer (`konsumprisindeks`, `sysselsatte`) og vurder synonymer (folkemengde, befolkning). `title:` gir presise treff. Sjekk `timeUnit` og `lastPeriod`. Avsluttede tabeller har «(avslutta serie)» i tittelen, og tas med bare ved `include_discontinued: true`. Gjett aldri tabell-ID. De endres og avsluttes løpende.
3. **Les metadata med `ssb_table_metadata`.** `ContentsCode` sier hva som måles, `unit` hvilken enhet. Variabler med `elimination: true` kan utelates, med `elimination: false` må de med. Kodelister (`agg_KommFylker`, `agg_FemAarigGruppering`) gir aggregering. ID-ene er case-sensitive.
4. **Hent med `ssb_get_data`.** Filtrer i rekkefølgen tid, region, `ContentsCode`, andre variabler. Start smalt. Hent aldri store tabeller uten filter (maks 800 000 celler).
5. **Presenter.** Tabell med norsk tallformat (mellomrom som tusenskille), enhet, og kilde i formen «SSB, tabell {id}, sist oppdatert {dato}». Følg ellers svarreglene i `data/VEIVISER.md`. `ssb_get_url` gir en lenke brukeren kan åpne eller dele.

Gjør aldri: bland ikke koder fra ulike kodelister, anta ikke at kommunekoder er stabile over tid (sammenslåinger), og presenter ikke tall uten å forklare enheten.

## Omregning til faste kroner

Gjelder når beløp regnes om til kroneverdien i ett bestemt år (prisåret), for eksempel 2027-kroner. Dette er standardvalget. Ber brukeren om noe annet, følg det og si hva som er brukt.

1. **År med endelig KPI:** bruk SSBs årsgjennomsnitt, tabell 14709 med `Maaned` = `90` (fra 1920). For år før 1920, bruk 14711.
2. **År uten årsgjennomsnitt, også inneværende år:** bruk Finansdepartementets nyeste anslag for årsveksten i KPI, og kjed det videre fra siste endelige årsgjennomsnitt. Bruk ikke prognoser fra SSB eller Norges Bank når Finansdepartementet har et anslag.
3. **Finn det nyeste anslaget** blant disse:
   - Nasjonalbudsjettet (Meld. St. 1, oktober), i `budsjett/`. Søk etter raden `KPI` i tabellen «Hovedtall for norsk økonomi» eller i vedlegget «Historiske tabeller og detaljerte anslagstall». Filnavnene varierer mellom årene.
   - Revidert nasjonalbudsjett (Meld. St. 2, mai). Meldingen er ikke i basen. Hent den fra regjeringen.no. Fra mai til oktober er den nyere enn Nasjonalbudsjettet.
   - Andre dokumenter fra Finansdepartementet, hvis de har et nyere KPI-anslag. Sjekk nysalderingen, men regn ikke med å finne det der: Prop. 28 S (2026–2027) er kontrollert og har ingen KPI-anslag. «Prisendring» i tabellene over utgiftsvekst der er prisveksten på statens utgifter, ikke KPI.
4. **Formel:** beløp × KPI i prisåret / KPI i beløpsåret. Bruk KPI, ikke KPI-JAE.
5. **Oppgi i svaret** hvilke år som bygger på anslag, vekstratene og hvilket dokument de er hentet fra.

Er prisåret senere enn det siste året med anslag, si det, og spør brukeren hva som skal legges til grunn.

Kontrollregning med Nasjonalbudsjettet 2027 (KPI-vekst 3,3 prosent i 2026 og 2,7 prosent i 2027): KPI 2027 = 100 × 1,033 × 1,027 = 106,09. 970 kroner i 2018 (KPI 78,7) tilsvarer 1 308 kroner i 2027-kroner.

## Filtersyntaks i `valueCodes`

| Uttrykk | Eksempel | Betydning |
|---|---|---|
| Eksplisitte koder | `["0301", "1103"]` | Bestemte verdier fra metadata |
| `from()` / `to()` | `["from(2020)"]` | Fra og med / til og med |
| `range()` | `["range(2018,2023)"]` | Intervall, begge endepunkter med |
| `top()` / `bottom()` | `["top(5)"]` | De siste (nyeste) / første (eldste) N |
| `*` og `?` | `["46*"]`, `["?301"]` | Null eller flere tegn / ett tegn |

Regler: `from()`, `to()`, `range()`, `top()` og `bottom()` står alene i arrayet. Eksplisitte koder og `*`/`?` kan kombineres (`["0301", "46*"]`). Tidsformat: årlig `2024`, månedlig `2024M01`, kvartalsvis `2024K1`. Kodeliste angis slik: `{"variableCode": "Region", "valueCodes": ["03","11","46"], "codelist": "agg_KommFylker"}`.

## Feilsøking

| Problem | Løsning |
|---|---|
| Resultatet overstiger 800 000 celler | Begrens tid (`top(5)`), region, kjønn eller alder, eller bruk kodeliste. Celler = produktet av antall verdier i alle variabler. |
| Tabellen finnes ikke (404) | Kontroller ID, søk på nytt. Tabellen kan være erstattet. |
| Ugyldig filter (400) | Variabel- og verdikoder må matche metadata nøyaktig. Sjekk tidsformat og at variabler med `elimination: false` har verdi. |
| Tidsavbrudd | Prøv igjen, eller snevre inn uttaket. |
| Tomt søk | Prøv synonymer, `title:` eller `include_discontinued: true`. |
| NULL-verdier | Ofte normalt i detaljerte nedbrytninger (kommune × alder × kjønn). |
| Rader mangler eller har feil periode | Kjent feil i SSB-tilkoblingen (kontrollert 2026-11-11): flere perioder og flere `ContentsCode` i samme kall med json-stat2 kan gi bortfalte rader og tall med feil periode, uten feilmelding. Bruk `format: "csv"`, eller hent én `ContentsCode` per kall. |
| Uventede tall | Sjekk `ContentsCode` og enhet. Noen tabeller har både antall og prosent, eller indekser med basisår. |
| Brudd i tidsserier | Kommunesammenslåinger (2020, 2024) endrer kommunekoder. Næringsgrupperinger og KPI-basisår revideres. Nevn dette bare når det berører perioden i svaret. |

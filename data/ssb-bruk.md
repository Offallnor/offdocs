# SSB – slik henter du tall

Gjelder når du bruker SSB-tilkoblingen med verktøyene `ssb_search`, `ssb_table_metadata`, `ssb_get_data` og `ssb_get_url`. Hvilken tabell som svarer på hva, står i `data/ssb.md`. Er tilkoblingen ikke tilgjengelig, henvis brukeren til https://www.ssb.no/statbank og foreslå søkeord og variabler å se etter.

## Arbeidsflyt

1. **Avklar behovet.** Fenomen, geografi (landet, fylke, kommune), tidsperiode og nedbrytning (kjønn, alder, næring). Er spørsmålet vagt, still ett oppfølgingsspørsmål.
2. **Søk med `ssb_search`.** Bruk norske fagtermer (`konsumprisindeks`, `sysselsatte`) og vurder synonymer (folkemengde, befolkning). `title:` gir presise treff. Sjekk `timeUnit` og `lastPeriod`. Avsluttede tabeller har «(avslutta serie)» i tittelen, og tas med bare ved `include_discontinued: true`. Gjett aldri tabell-ID. De endres og avsluttes løpende.
3. **Les metadata med `ssb_table_metadata`.** `ContentsCode` sier hva som måles, `unit` hvilken enhet. Variabler med `elimination: true` kan utelates, med `elimination: false` må de med. Kodelister (`agg_KommFylker`, `agg_FemAarigGruppering`) gir aggregering. ID-ene er case-sensitive.
4. **Hent med `ssb_get_data`.** Filtrer i rekkefølgen tid, region, `ContentsCode`, andre variabler. Start smalt. Hent aldri store tabeller uten filter (maks 800 000 celler).
5. **Presenter.** Tabell med norsk tallformat (mellomrom som tusenskille), enhet, og kilde i formen «SSB, tabell {id}, sist oppdatert {dato}». Følg ellers svarreglene i `data/VEIVISER.md`. `ssb_get_url` gir en lenke brukeren kan åpne eller dele.

Gjør aldri: bland ikke koder fra ulike kodelister, anta ikke at kommunekoder er stabile over tid (sammenslåinger), og presenter ikke tall uten å forklare enheten.

## År uten endelige tall: bruk Finansdepartementets anslag

Gjelder KPI, lønnsvekst, G og andre makrostørrelser når en serie eller omregning går lenger fram enn de endelige tallene. Dette er standardvalget. Ber brukeren om noe annet, følg det og si hva som er brukt.

1. **År med endelige tall:** bruk eieren av tallet, se tabellen under.
2. **År uten endelige tall, også inneværende år:** bruk det nyeste anslaget fra Finansdepartementet, og kjed årsveksten videre fra siste endelige år. Bruk ikke prognoser fra SSB eller Norges Bank når Finansdepartementet har et anslag.
3. **Hent alle anslag i samme beregning fra samme dokument.** Reallønn, for eksempel, krever lønn og KPI fra samme kilde. Reallønnsveksten er forholdet mellom lønns- og prisindeksen, (1 + lønnsvekst) / (1 + prisvekst) − 1, ikke differansen mellom prosentene.
4. **Oppgi i svaret** hvilke år som bygger på anslag, vekstratene og hvilket dokument de er hentet fra. Har SSB eller andre publisert et nyere anslag som avviker så mye at det betyr noe for konklusjonen, si det i én setning. SSBs prognoser står i tabell 12880 (`Aarslonn` og `KPI`).

| Størrelse | Endelige tall | Anslag |
|---|---|---|
| KPI | SSB 14709 med `ContentsCode` = `KpiIndMnd` og `Maaned` = `90` (årsgjennomsnitt, fra 1920). Før 1920: 14711 | Raden `KPI` |
| Årslønn | SSB 14858, påløpt årslønn (`Arslonn` i kroner, `ArslonnEndring` i prosent, fra 1970). Bruk den også når brukeren spør om gjennomsnittslønn i året. Ikke bland med utbetalt årslønn (11536 og 11417) | Raden `Årslønn` |
| G | `data/grunnbelop.tsv` (Nav) | Se «G framover» under |
| Andre størrelser, for eksempel sysselsetting, arbeidsledighet og BNP | Tabellen i `data/ssb.md` eller `data/nav.md`. Sjekk at definisjonen er den samme som i anslaget (registrert ledighet er Nav, AKU-ledighet er SSB) | Raden med samme navn |

**Her står anslagene.** Bruk det nyeste av disse:

- Nasjonalbudsjettet (Meld. St. 1, oktober), i `budsjett/`. Bruk først tabellen «Nøkkeltall Nasjonalbudsjettet ÅR» i vedlegget «Historiske tabeller og detaljerte anslagstall», for 2027 `budsjett/2027/nasjonalbudsjettet/vedlegg-05-historiske-tabeller-og-detaljerte-anslagstall.md`. Den har også året etter budsjettåret. Filnavnene varierer mellom årene. I tabellen som sammenligner med Norges Bank og SSB, er årstallene forskjøvet mot kolonnene, så les ikke anslag derfra.
- Revidert nasjonalbudsjett (Meld. St. 2, mai). Meldingen er ikke i basen. Hent den fra regjeringen.no. Fra mai til oktober er den nyere enn Nasjonalbudsjettet.
- Andre dokumenter fra Finansdepartementet, hvis de har et nyere anslag. Sjekk nysalderingen, men regn ikke med å finne det der: Prop. 28 S (2026–2027) er kontrollert og har ingen KPI-anslag. «Prisendring» i tabellene over utgiftsvekst der er prisveksten på statens utgifter, ikke KPI.

Går beregningen lenger fram enn anslagene, si det, og spør brukeren hva som skal legges til grunn.

### G framover

Nasjonalbudsjettet har ikke anslag for G. Bruk anslaget i svarene på budsjettspørsmål for samme budsjettår (`budsjett/ÅR/sporsmal/`, søk etter «gjennomsnittlig grunnbeløp» og «gjennomsnittlig G»), og oppgi svaret som kilde. Finnes det ikke noe anslag der, kan du regne med anslått årslønnsvekst, men si at det er en forutsetning og ikke et anslag på G.

Skill mellom gjennomsnittlig G i året og G fra 1. mai. Anslagene for 2027 er 140 078 kroner i gjennomsnitt (svar på spørsmål nr. 78 fra Høyre, `budsjett/2027/sporsmal/stb/h-78.md`) og 141 843 kroner fra 1. mai (svar på spørsmål nr. 473 fra FrP, `budsjett/2027/sporsmal/stb/frp-473.md`). Veksten er 4,2 prosent i gjennomsnittet og 3,9 prosent fra 1. mai til 1. mai. Bruk ikke den ene vekstraten på det andre nivået. Noen svar oppgir 142 298 kroner for 2027. Det er veksten i gjennomsnittet lagt på G fra 1. mai 2026, og stemmer verken med gjennomsnittet eller med G fra 1. mai 2027.

## Omregning til faste kroner

Gjelder når beløp regnes om til kroneverdien i ett bestemt år (prisåret), for eksempel 2027-kroner. Følg reglene for år uten endelige tall over.

- **Formel:** beløp × indeks i prisåret / indeks i beløpsåret.
- **Faste kroner betyr KPI,** ikke KPI-JAE. Det viser kjøpekraft.
- **Lønnsjustering** (årslønn, 14858) og **G-justering** viser utviklingen i forhold til lønningene. Bruk dem når brukeren ber om det, og skriv da «lønnsjustert» eller «i fast G», ikke «faste kroner» alene.

Kontrollregning med Nasjonalbudsjettet 2027:

| Størrelse | 2025 | Vekst 2026 | Vekst 2027 | 2027 |
|---|---|---|---|---|
| KPI | 100 | 3,3 prosent | 2,7 prosent | 106,09 |
| Årslønn, påløpt | 746 700 kroner | 4,6 prosent | 4,0 prosent | 812 290 kroner |

970 kroner i 2018 (KPI 78,7) tilsvarer 1 308 kroner i 2027-kroner.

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

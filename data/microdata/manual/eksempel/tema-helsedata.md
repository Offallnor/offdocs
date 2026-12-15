<!-- kilde: https://microdata.no/manual/eksempel/Tema%20-%20Helsedata/ -->
<!-- Brukerveiledningen for microdata.no (SSB og Sikt), hentet automatisk. -->

# Tema - Helsedata

Denne samlingen med analyseeksempler demonstrerer hvordan man kan benytte helsedata fra Norsk pasientregister og Kreftregisteret sammen med sosioøkonomiske data fra Statistisk Sentralbyrå til å kjøre ulike typer analyser.

Felles for de to helsedatakildene er at enhetstypen er på nivåer lavere enn person. For pasientregisterdataene er enhetstypen episode eller prosedyre, mens for kreftregisterdataene er enhetstypen krefttilfeller. Men gjennom en variabel som peker til enhetens personidentifikator, kan man koble sammen dataene på tvers av alle de ulike registrene.

Begge typer helsedata har dessuten temporaliteten "fast". For dateringer av data brukes egne variabler som viser tidspunkt for behandlinger o.l.

Oversikt over dataene finner du her:

https://microdata.no/discovery/variables?sortBy=NAME&sortType=ASC&pageIndex=0&dataStore=no.fhi.npr

https://microdata.no/discovery/variables?sortBy=NAME&sortType=ASC&pageIndex=0&dataStore=no.fhi.kreftregisteret

Merk at pasientregisterdataene har svært mange observasjoner for hver variabel. Derfor er det viktig å benytte opsjonen `values()` når du importerer data gjennom `import`-kommandoen. Opsjonen lar deg spesifisere hvilke opplysninger som skal importeres inn i datasettet ditt. Det kan være utvalgte diagnoser etc. Om du importerer alle observasjoner fra Pasientregisteret inn i et datasett, vil du mest sannsynlig bli stoppet siden datasettet blir for stort.  note

Resultater produsert i microdata.no er ikke offisiell statistikk.

Analyseeksemplene i brukermanualen er laget for å demonstrere hvordan analyseverktøyet fungerer, og kan ikke regnes som fasit eller som offisiell statistikk på noen måte.

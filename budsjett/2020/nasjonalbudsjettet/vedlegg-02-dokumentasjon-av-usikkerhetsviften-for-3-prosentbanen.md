<!-- Kilde: stm201920200001000ddddocx.docx. Generert av verktoy/budsjett.py, skal ikke redigeres for hånd. -->

# Vedlegg Dokumentasjon av usikkerhetsviften for 3-prosentbanen

Beregningene av forventet verdiutvikling av Statens pensjonsfond utland og realavkastning fra fondet er basert på stokastiske simuleringer, såkalte Monte Carlo-simuleringer. I simuleringene «trekkes» et stort antall mulige forløp som realverdien av fondet kan følge, etter gitte sannsynlighetsfordelinger. Utfallsrommet gir informasjon om forventet verdi og usikkerhet rundt forventningen.

Verdiene er i utgangspunktet log-normalfordelte, men det er lagt til grunn en svak grad av «mean reversion» i aksjekursene som gir noe avvik fra fordelingen. Fordelingen sikrer at aktivaprisene ikke kan bli negative, og innebærer samtidig en større oppside enn nedside i utfallsrommet. Det kan ikke utelukkes at simuleringene undervurderer sannsynligheten for ekstreme utfall, både i negativ og positiv retning.

Simuleringene er gjort med utgangspunkt i SPUs referanseindekser for aksjer og obligasjoner og gjeldende regel for tilbakevekting av aksjeandelen til 70 pst. Indeksene simuleres i lokal valuta (fondets valutakurv), og omregnes deretter til norske kroner ved hjelp av en separat stokastisk prisprosess for kronen. Det er forutsatt en viss korrelasjon mellom kronekursen og aksjer, mens kronekursen antas å være ukorrelert med obligasjoner. Modelleringen av usikkerhet i kronekursen bidrar til å øke svingningene i den reelle kroneverdien av fondet noe, og dermed utfallsrommet, men påvirker ikke medianverdien. Avkastningsbidrag fra eiendomsinvesteringene og aktiv forvaltning er ikke modellert.

Beregningene bygger på følgende forutsetninger:

- Simuleringene tar utgangspunkt i anslått fondsverdi ved inngangen til 2020 på 9 500 mrd. kroner.
- Anslag for forventet langsiktig realavkastning av fondet på 3 pst. (ubetinget anslag basert på langsiktig empiri og analyse).
- Anslag for volatilitet på aksjer og obligasjoner på hhv. 16 og 6 pst. (basert på historisk empiri i perioden 1900–2016 og analyse).
- Forventet korrelasjon på 0,1 mellom aksjer og obligasjoner (basert på korrelasjon i nyere tid).
- Forventet korrelasjon på 0,3 mellom kronekursen (prisen på en krone målt i enheter av valutakurven) og aksjer (basert på gjennomsnittlig korrelasjon i perioden 1998–juni 2019).
- Standardavvik for kronekursen på 8 pst. (basert på historiske årlige svingninger i kronekursen relativt til valutakurven i perioden 1998–juni 2019).
Forutsetningene er også omtalt i kapittel 3 i Meld. St. 26 (2016–2017) Forvaltningen av Statens pensjonsfond i 2016 og i Meld. St. 21 (2014–2015) Forvaltningen av Statens pensjonsfond i 2014.

Netto tilførsel til fondet er bestemt av statens anslåtte netto kontantstrøm fra petroleumsvirksomheten fratrukket 3 pst. av fondsverdien ved utgangen av foregående år. I anslagene for statens netto kontantstrøm er det lagt til grunn en langsiktig oljepris på vel 540 2020-kroner per fat. Det er i noen grad også tatt hensyn til usikkerhet i olje- og gasspriser.

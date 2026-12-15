<!-- Kilde: stm202020210001000ddddocx.docx. Generert av verktoy/budsjett.py, skal ikke redigeres for hånd. -->

# Vedlegg Dokumentasjon av usikkerhetsviften for 3-prosentbanen

Beregningene av forventet verdiutvikling av Statens pensjonsfond utland (SPU) og forventet realavkastning fra fondet er basert på stokastiske simuleringer, såkalte Monte Carlo-simuleringer. I simuleringene «trekkes» et stort antall mulige forløp som realverdien av fondet kan følge, etter gitte sannsynlighetsfordelinger. Utfallsrommet gir informasjon om forventet verdi og usikkerhet rundt forventningen.

Verdiene er i utgangspunktet log-normalfordelte, men det er lagt til grunn en svak grad av «mean reversion» i aksjekursene, samt tilsvarende (stokastisk) volatilitet, som gir noe avvik fra fordelingen. Log-normalfordelingen sikrer at aktivaprisene ikke kan bli negative, og innebærer samtidig en større oppside enn nedside i utfallsrommet. Det kan ikke utelukkes at simuleringene undervurderer sannsynligheten for ekstreme utfall, både i negativ og positiv retning.

Simuleringene er gjort med utgangspunkt i SPUs referanseindekser for aksjer og obligasjoner og gjeldende regel for tilbakevekting av aksjeandelen til 70 pst. Indeksene simuleres i fondets valutakurv, og omregnes deretter til norske kroner ved hjelp av en separat stokastisk prisprosess for kronen. Det er forutsatt en viss korrelasjon mellom kronekursen og aksjer, mens kronekursen antas å være ukorrelert med obligasjoner. Modelleringen av kronekursen bidrar til å øke svingningene i den reelle verdien av fondet målt i kroner, og dermed utfallsrommet, men påvirker ikke medianverdien. Avkastningsbidrag fra eiendomsinvesteringene og andre avvik fra referanseindeksene er ikke modellert.

Beregningene bygger på følgende forutsetninger:

- Simuleringene tar utgangspunkt i anslått fondsverdi ved inngangen til 2021 på 10 300 mrd. kroner.
- Anslag for forventet langsiktig realavkastning av fondet på 3 pst. (ubetinget anslag basert på langsiktig empiri og analyse).
- Anslag for volatilitet på aksjer og obligasjoner på hhv. 16 og 6 pst. (basert på historisk empiri i perioden 1900–2016 og analyse)
- Forventet korrelasjon på 0,1 mellom aksjer og obligasjoner (basert på korrelasjon i nyere tid)
- Forventet korrelasjon på 0,3 mellom kronekursen (prisen på en krone målt i enheter av valutakurven) og aksjer (basert på gjennomsnittlig korrelasjon i perioden 1998-juni 2020)
- Standardavvik for valutakursen på 8 pst. (basert på historiske årlige svingninger i kronekursen relativt til valutakurven i perioden 1998-juni 2020)
Forutsetningene er nærmere omtalt i kapittel 3 i Meld. St. 26 (2016–2017) Forvaltningen av Statens pensjonsfond i 2016.

Netto tilførsel til fondet er bestemt av statens anslåtte netto kontantstrøm fra petroleumsvirksomheten fratrukket uttak fra fondet. For utttak fra fondet er det beregningsteknisk lagt til grunn et uttak på 2 ¾ pst. ut beregningsperioden. I anslagene for statens netto kontantstrøm er det lagt til grunn en langsiktig oljepris på vel 490 kroner per fat. Det er i noen grad også tatt hensyn til usikkerhet i olje- og gasspriser ved å modellere en viss usikkerhet rundt statens netto kontantstrøm.

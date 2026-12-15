<!-- kilde: https://microdata.no/manual/eksempel/Tema%20-%20Helsedata/Analysere%20konsekvenser%20av%20covid%20for%20arbeidstilbudet/ -->
<!-- Brukerveiledningen for microdata.no (SSB og Sikt), hentet automatisk. -->

# Analysere konsekvenser av covid for arbeidstilbudet

Dette eksempelet viser hvordan man kan analysere effekter av covid-utbruddet på arbeidstilbudet gjennom å koble sammen demografiske og jobbrelaterte data fra SSB på pasientregisterdata fra Norsk pasientregister.

Siden antallet pasienter til behandling for covid ikke er så stort, inkluderer analysen også pasienter med hoveddiagnosen ME. Dette er en tilstand med liknende symptomer som "Long Covid". Disse fungerer også som en sammenlikningsgruppe.  note

Resultater produsert i microdata.no er ikke offisiell statistikk.

Analyseeksemplene i brukermanualen er laget for å demonstrere hvordan analyseverktøyet fungerer, og kan ikke regnes som fasit eller som offisiell statistikk på noen måte.

```
 textblock
Eksempel: Analysere konsekvenser av covid målt gjennom endringer i arbeidstilbudet
----------------------------------------------------------------------

WHO har opprettet fire ICD-10-koder (international classification of diseases) for overvåkning av covid-19-sykdom i spesialisthelsetjenesten, som også brukes ved koding av dødsfall;

- U07.1 Covid-19 med påvist smitte etter testing
- U07.2 Covid-19 mistanke, men uten påvist smitte
- U09.9 Postinfeksiøs tilstand etter covid-19 (Long Covid)
- U10.9 Multiorgan inflammatorisk syndrom assosiert med covid-19

(Kilde: https://www.fhi.no/op/dodsarsaksregisteret/koding-og-registrering-av-dodsfall-relatert-til-covid-19-i-dodsarsaksregist/)

I tillegg inkluderes følgende kode:

- U08.9 - Opplysning om covid-19 i egen sykehistorie

Det er relativt få tilfeller fra og med 2023. Utvider derfor med en annen postviral sykdom som minner om Long Covid:

- G93.3 ME/CFS
endblock

require no.fhi.npr:1 as npr
require no.ssb.fdb:60 as fdb

//----- Lager datasett av pasienter med enten covid eller ME -----
create-dataset episoder
import npr/SOM_EP_HOVEDTILSTAND1 as hovedtilstand1, values('U*','G933')
import npr/SOM_EP_HOVEDTILSTAND2 as hovedtilstand2, values('U*','G933') outer_join
import npr/SOM_EP_INNDATO as inndato
generate innår = year(inndato)

//Undersøker relevante diagnoser
tabulate hovedtilstand1
tabulate hovedtilstand2

generate covid = 1 if inlist(hovedtilstand1,'U071','U072','U089','U099','U109') | inlist(hovedtilstand2,'U071','U072','U089','U099','U109')

generate me = 1 if inlist('G933',hovedtilstand1,hovedtilstand2)

//Lager analysepopulasjon ved å trekke ut personer med Covid eller ME
keep if covid | me

textblock
Oversikt over diagnoser for endelig analysepopulasjon: Pasienter med Covid og ME. Merk: Dette er data på episodenivå, slik at antallet distinkte personer vil være lavere.
endblock
tabulate covid me, missing
tabulate hovedtilstand1
tabulate hovedtilstand2

textblock
Diagnoseår (pasienter med covid og ME)
endblock
barchart(count) innår if covid
barchart(count) innår if me

textblock
Behandlingsomfang (pasienter med covid og ME)
endblock
import npr/SOM_EP_OMSORGSNIVA as omsorgsnivå
piechart omsorgsnivå if covid
piechart omsorgsnivå if me

//Kobler personidentifikator på episodedataene
import npr/SOM_EP_PERSONID as episode_person

//Kloner datasettet før destruktiv collapse (aggregering)
clone-dataset episoder pasienter
use pasienter

//Skaper et persondatasett ved å kjøre collapse med episodens person-id som by-variabel. Man aggregerer da opp antall hovedtilstander til personnivå
collapse (count) inndato -> ant_episoder covid -> ant_episoder_covid me -> ant_episoder_me, by(episode_person)

//--- Henter og kobler på befolkningsdata om arbeidstilbud og demografi ---
create-dataset befolkning
import fdb/BEFOLKNING_FOEDSELS_AAR_MND as fdato
generate alder23 = 2023 - int(fdato/100)

import fdb/BEFOLKNING_KJOENN as kjønn
import fdb/BEFOLKNING_KOMMNR_FORMELL 2023-01-01 as kommune23

for år in 19:25
  import fdb/REGSYS_ARB_ARBEIDSTID date_fmt($år+2000,11,16) as arbeidstimer++$år
  replace arbeidstimer++$år = 0 if sysmiss(arbeidstimer++$år)
end

for år in 19:24
  import fdb/INNTEKT_LONN date_fmt($år+2000,12,31) as lønn++$år
  replace lønn++$år = 0 if sysmiss(lønn++$år)
end

merge kommune23 arbeidstimer19 arbeidstimer20 arbeidstimer21 arbeidstimer22 arbeidstimer23 arbeidstimer24 arbeidstimer25 lønn19 lønn20 lønn21 lønn22 lønn23 lønn24 alder23 kjønn into pasienter

//--------------------------- Kjører analyse ---------------------------
use pasienter
generate diagnose = 1 if ant_episoder_covid > 0
replace  diagnose = 2 if ant_episoder_me > 0

define-labels diagnoselbl 1 'Covid' 2 'ME'
assign-labels diagnose diagnoselbl

textblock
Antall personer med hhv. Covid og ME
endblock
tabulate diagnose

textblock
Gjennomsnittlig antall behandlingsepisoder for personer med hhv. covid og ME
endblock
tabulate diagnose, summarize(ant_episoder)

textblock
Gjennomsnittlig ukentlig arbeidstid i perioden 2019-2025 (målt i november hvert år). Personer uten jobb inkluderes (får arbeidstid satt til 0).
endblock
barchart(mean) arbeidstimer19 arbeidstimer20 arbeidstimer21 arbeidstimer22 arbeidstimer23 arbeidstimer24 arbeidstimer25, over(diagnose)

textblock
Gjennomsnittlig årslønn i perioden 2019-2024. Personer uten lønnsinntekt inkluderes (får lønn satt til 0).
endblock
barchart(mean) lønn19 lønn20 lønn21 lønn22 lønn23 lønn24, over(diagnose)

textblock
Demografisk fordeling på alder (per 2023), kjønn og bostedsfylke (per 1/1 2023)
endblock
barchart(mean) alder23, over(diagnose)
piechart kjønn if diagnose == 1
piechart kjønn if diagnose == 2

generate fylke23 = substr(kommune23,1,2)
define-labels fylkelabel '03' Oslo \
                         '11' Rogaland \
                         '15' 'Møre og Romsdal' \
                         '18' Nordland \
                         '30' Viken \
                         '34' Innlandet \
                         '38' 'Vestfold og Telemark' \
                         '42' Agder \
                         '46' Vestland \
                         '50' Trøndelag \
                         '54' 'Troms og Finnmark'

assign-labels fylke23 fylkelabel
barchart(percent) fylke23, over(diagnose)

```

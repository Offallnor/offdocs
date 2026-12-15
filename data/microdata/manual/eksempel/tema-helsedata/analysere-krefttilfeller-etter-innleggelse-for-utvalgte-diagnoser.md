<!-- kilde: https://microdata.no/manual/eksempel/Tema%20-%20Helsedata/Analysere%20krefttilfeller%20etter%20innleggelse%20for%20utvalgte%20diagnoser/ -->
<!-- Brukerveiledningen for microdata.no (SSB og Sikt), hentet automatisk. -->

# Analysere krefttilfeller etter innleggelse for utvalgte diagnoser

Dette eksempelet demonstrerer hvordan man kan koble sammen data fra Norsk pasientregister (NPR) og Kreftregisteret (KRG) for å se på kreftinsidens en viss tid etter innleggelse for utvalgte diagnoser.

Data om innleggelser fra NPR: For å kunne koble dette med kreft og demografi, så MÅ man aggregere til personnivå, siden det ikke eksisterer direktelinker mellom pasientepisoder og krefttilfeller.  note

Resultater produsert i microdata.no er ikke offisiell statistikk.

Analyseeksemplene i brukermanualen er laget for å demonstrere hvordan analyseverktøyet fungerer, og kan ikke regnes som fasit eller som offisiell statistikk på noen måte.

```
 require no.fhi.npr:1 as npr
require no.fhi.kreftregisteret:1 as kreg
require no.ssb.fdb:61 as ssb

create-dataset innleggelse
//Henter utvalgte diagnoser (G35 og G312 fra hovedtiltand 1 og 2)
import npr/SOM_EP_HOVEDTILSTAND1 as hovedtilstand1, values("G35","G312")
tabulate hovedtilstand1
import npr/SOM_EP_HOVEDTILSTAND2 as hovedtilstand2, values("G35","G312") outer_join
tabulate hovedtilstand2, missing
tabulate hovedtilstand1 hovedtilstand2, missing

//Slår sammen hovedtilstand 1 og 2 til en samlet hovedtilstandvariabel
generate hovedtilstand = hovedtilstand1
replace hovedtilstand = hovedtilstand2 if sysmiss(hovedtilstand1)
tabulate hovedtilstand

//Begrenser til døgnopphold
import npr/SOM_EP_OMSORGSNIVA as omsorgsnivå
tabulate hovedtilstand omsorgsnivå
keep if omsorgsnivå == '1'
tabulate hovedtilstand

//Henter dateringsvariabler, lager behandlingsvarighet (antall dager) og selekterer på et utvalgt år (2016)
import npr/SOM_EP_INNDATO as inndato
import npr/SOM_EP_UTDATO as utdato
generate innår = year(inndato)
generate utår = year(utdato)
generate varighet = utdato - inndato + 1

summarize innår utår inndato utdato varighet
tabulate hovedtilstand, summarize(varighet)
barchart(count) utår
keep if utår == 2016

//Lager opptellingsvariabel for de to diagnosene
generate g35 = 1 if hovedtilstand == 'G35'
generate g312 = 1 if hovedtilstand == 'G312'

//Legger til personid og aggregerer til personnivå
import npr/SOM_EP_PERSONID as personid
collapse (count) hovedtilstand -> episoder2016 g35 -> g35_episoder2016 g312 -> g312_episoder2016, by(personid)
barchart(count) g35_episoder2016
barchart(count) g312_episoder2016
barchart(count) episoder2016

//Kreftregisteret
create-dataset kreftinsidens
import kreg/S_DIAGNOSEDATO as diagnosedato
import kreg/S_DIAGNOSEAR as diagnoseår
import kreg/S_ALDERDIAGNOSE as diagnosealder

import kreg/P_PERSONSTATUS as personstatus
import kreg/P_STATUSAR as statusår
destring statusår

tabulate personstatus

summarize statusår diagnosedato diagnoseår diagnosealder

//Selekterer på personer med en kreftdiagnose fastslått etter 2016
keep if diagnoseår > 2016
barchart(count) diagnoseår
barchart(count) diagnosealder

//Aggregerer til personnivå og kobler med NPR-data. Bruker første diagnoseår som aggregeringsmål (og tar denne informasjonen med meg inn i NPR-datasettet)
import kreg/P_PERSONIDMICRODATA as personid
collapse (min) diagnoseår -> første_diagnoseår, by(personid)
merge første_diagnoseår into innleggelse

//Lager diverse statistikk over kreftinsidens i årene etter for de som har vært innlagt med de spesifikke diagnosene i 2016
use innleggelse
generate diagnose2016 = 1 if episoder2016 > 0
generate g35_diagnose2016 = 1 if g35_episoder2016 > 0
generate g312_diagnose2016 = 1 if g312_episoder2016 > 0
generate kreftdiagnose_etter_2016 = !sysmiss(første_diagnoseår)

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser
endblock
tabulate diagnose2016 kreftdiagnose_etter_2016, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for NPR-diagnosen G35
endblock
tabulate g35_diagnose2016 kreftdiagnose_etter_2016, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for NPR-diagnosen 312 (antallet insidenser har verdi under 5 og sensureres/settes til missing)
endblock
tabulate g312_diagnose2016 kreftdiagnose_etter_2016, freq rowpct

textblock
Kreftinsidenser fordelt på første år med bekreftet kreftdiagnose; totalt og for respektive NPR-diagnoser (for diagnosen 312 er tallene for små til at graf kan vises)
endblock
barchart(count) diagnose2016, over(første_diagnoseår)
barchart(count) g35_diagnose2016, over(første_diagnoseår)
barchart(count) g312_diagnose2016, over(første_diagnoseår)

```

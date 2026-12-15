<!-- kilde: https://microdata.no/manual/eksempel/Tema%20-%20Helsedata/Analysere%20krefttilfeller%20etter%20innleggelse%20for%20utvalgte%20diagnoser%20-%20med%20referansegruppe%20og%20sosio%C3%B8konomiske%20inndelinger/ -->
<!-- Brukerveiledningen for microdata.no (SSB og Sikt), hentet automatisk. -->

# Analysere krefttilfeller etter innleggelse for utvalgte diagnoser - med referansegruppe og sosioøkonomiske inndelinger

Dette eksempelet demonstrerer hvordan man kan koble sammen data fra Norsk pasientregister (NPR) og Kreftregisteret (KRG) for å se på kreftinsidens en viss tid etter innleggelse for utvalgte diagnoser.

I tillegg brukes data fra Statistisk sentralbyrå (SSB) til å legge til en tilfeldig referansegruppe (trekker blant personer generelt), og til å gruppere statistikken etter ulike sosioøkonomiske faktorer.

Data om innleggelser fra NPR: For å kunne koble dette med kreft og demografi, så MÅ man aggregere til personnivå, siden det ikke eksisterer direktelinker mellom pasientepisoder og krefttilfeller.  note

Resultater produsert i microdata.no er ikke offisiell statistikk.

Analyseeksemplene i brukermanualen er laget for å demonstrere hvordan analyseverktøyet fungerer, og kan ikke regnes som fasit eller som offisiell statistikk på noen måte.

```
 require no.fhi.npr:1 as npr
require no.fhi.kreftregisteret:1 as kreg
require no.ssb.fdb:61 as ssb

//A) Begynner med å opprette en totalpopulasjon med sosioøkonomiske opplysninger for hele den norske befolkningen registrert bosatt per 1/1 2016 (SSB-data)
create-dataset totalpopulasjon
import ssb/BEFOLKNING_KOMMNR_FORMELL 2016-01-01 as bosted
generate bostedsfylke = substr(bosted,1,2)

import ssb/BEFOLKNING_KJOENN as kjønn
import ssb/BEFOLKNING_FOEDSELS_AAR_MND as fdato
generate alder = 2016 - int(fdato/100)
recode alder (min/19 = 1 'Under 20 år')(20/39 = 2 '20-39 år')(40/59 = 3 '40-59 år')(60/max = 4 '60 år ->')
piechart alder
drop fdato

import ssb/BEFOLKNING_INVKAT as innvandrerstatus
generate innvandrer = innvandrerstatus == 'B'
piechart innvandrer

import ssb/REGSYS_ARB_ARBEIDSTID 2015-11-16 as arbeidstid15
recode arbeidstid15 (missing = 0 'Ikke i jobb')(1/29.99 = 1 'Deltid (under 30 timer)')(30/max = 2 'Fulltid')
piechart arbeidstid15

import ssb/REGSYS_ARB_YRKE_STYRK08 2015-11-16 as yrke15

//B) Lager så et datasett med NPR-innleggelser for utvalgte diagnoser (G35 og G312 fra hovedtiltand 1 og 2), tilrettelegger for analyse, og kobler opplysningene på datasettet totalpopulasjon
create-dataset innleggelse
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

//Merker analysegruppeindividene og kobler opplysningene på totalpopulasjon
generate analysegruppe = 1
merge analysegruppe episoder2016 g35_episoder2016 g312_episoder2016 into totalpopulasjon

//C) Plukker ut en referansegruppe tilfeldig trukket fra totalpopulasjonen (N=100 000), merker disse, og kobler opplysningen på datasettet totalpopulasjon
clone-dataset totalpopulasjon referansepopulasjon

use referansepopulasjon
keep analysegruppe
drop if analysegruppe == 1
sample 100000 9642

//Merker referansegruppeindividene og kobler opplysningene på totalpopulasjon
generate referansegruppe = 1
merge referansegruppe into totalpopulasjon

//D) Selekterer de som enten er i analysegruppen eller referansegruppen i datasettet totalpopulasjon (alle andre fjernes)
use totalpopulasjon
keep if analysegruppe == 1 | referansegruppe == 1

//E) Oppretter et KRG-datasett med relevante variabler, tilrettelegger, og kobler på totalpopulasjon-datasettet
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
merge første_diagnoseår into totalpopulasjon

//F) Lager diverse statistikk over kreftinsidens i årene etter 2016 for de som har vært innlagt med de spesifikke diagnosene i 2016 og referansegruppen. Grupperer etter analysegruppe vs. referansegruppe, og kombinerer med diverse sosioøkonomiske opplysninger
use totalpopulasjon
//Lager først en variabel om grupperer mellom analysegruppe og referansegruppe
recode analysegruppe (1 = 1 'Analysegruppe')(missing = 0 'Referansegruppe')
tabulate analysegruppe
drop referansegruppe

generate diagnose2016 = 1 if episoder2016 > 0
generate g35_diagnose2016 = 1 if g35_episoder2016 > 0
generate g312_diagnose2016 = 1 if g312_episoder2016 > 0
generate kreftdiagnose_etter_2016 = !sysmiss(første_diagnoseår)

textblock
Kreftinsidenser fordelt på første år med bekreftet kreftdiagnose; totalt og for respektive NPR-diagnoser
(diagnosen G312 har for få observasjoner til å kunne vises)
endblock
barchart(count) diagnose2016, over(første_diagnoseår)
barchart(count) g35_diagnose2016, over(første_diagnoseår)
barchart(count) g312_diagnose2016, over(første_diagnoseår)

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen
endblock
tabulate analysegruppe kreftdiagnose_etter_2016, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for NPR-diagnosen G35
endblock
tabulate g35_diagnose2016 kreftdiagnose_etter_2016, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for NPR-diagnosen 312 (antallet insidenser har verdi under 5 og sensureres/settes til missing)
endblock
tabulate g312_diagnose2016 kreftdiagnose_etter_2016, freq rowpct

//Fordeler på sosioøkonomiske faktorer

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen, fordelt på kjønn
endblock
tabulate analysegruppe kreftdiagnose_etter_2016 kjønn, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen, fordelt på aldersgrupper
endblock
tabulate analysegruppe kreftdiagnose_etter_2016 alder, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen, fordelt på innvandrerstatus
endblock
tabulate analysegruppe kreftdiagnose_etter_2016 innvandrer, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen, fordelt på bostedsfylke
endblock
tabulate analysegruppe kreftdiagnose_etter_2016 bostedsfylke, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for begge NPR-diagnoser vs. referansegruppen, fordelt på arbeidstid i 2015 (året før innleggelse)
endblock
tabulate analysegruppe kreftdiagnose_etter_2016 arbeidstid15, freq rowpct

textblock
Kreftinsidens i årene etter 2016 for totalpopulasjonen (personer med utvalgte NPR-diagnoser pluss referansegruppen), fordelt på yrkeskode i 2015 (året før innleggelse). Topp 10 yrker rangert etter andel krefttilfeller (yrker med størst andel kreftforekomst), sortert i stigende rekkefølge
endblock
tabulate yrke15 kreftdiagnose_etter_2016, rowpct rowsort(1) bottom(10)

textblock
Kreftinsidens i årene etter 2016 for totalpopulasjonen (personer med utvalgte NPR-diagnoser pluss referansegruppen), fordelt på yrkeskode i 2015 (året før innleggelse). Topp 10 yrker rangert etter andel krefttilfeller av totalen, sortert i stigende rekkefølge
endblock
tabulate yrke15 kreftdiagnose_etter_2016, colpct rowsort(1) bottom(10)

```

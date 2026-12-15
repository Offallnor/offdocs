<!-- kilde: https://microdata.no/manual/eksempel/Tema%20-%20Helsedata/Analysere%20trender%20i%20krefttilfeller%20og%20d%C3%B8dsandeler/ -->
<!-- Brukerveiledningen for microdata.no (SSB og Sikt), hentet automatisk. -->

# Analysere trender i krefttilfeller og dødsandeler

Dette eksempelet demonstrerer hvordan man kan bruke data fra Kreftregisteret (KRG) til å studere trender i krefttilfeller og dødsandeler fordelt på diagnoser.

Merk at skriptet kan brukes som mal til å lage statistikk over utvalgte diagnoser etter behov, og man kan også lage tilsvarende statistikk for andre diagnosevarianter (ICD7 m.m.), klassifiseringer eller behandlingsformer gjennom å erstatte ICD10-diagnosene med de aktuelle variablene som importeres fra KRG gjennom skriptet.  note

Resultater produsert i microdata.no er ikke offisiell statistikk.

Analyseeksemplene i brukermanualen er laget for å demonstrere hvordan analyseverktøyet fungerer, og kan ikke regnes som fasit eller som offisiell statistikk på noen måte.

```
 require no.fhi.kreftregisteret:1 as kreg
require no.ssb.fdb:61 as ssb

//A) Oppretter et KRG-datasett med relevante variabler, og tilrettelegger for analyse
create-dataset kreftinsidens

//Dateringer og personstatus
import kreg/S_DIAGNOSEDATO as diagnosedato
import kreg/S_DIAGNOSEAR as diagnoseår
import kreg/S_ALDERDIAGNOSE as diagnosealder

import kreg/P_PERSONSTATUS as personstatus
import kreg/P_STATUSAR as statusår
destring statusår

//Viser hovedtrender
tabulate personstatus, freq cellpct
tabulate personstatus, summarize(statusår) mean p50
summarize diagnoseår diagnosealder statusår
barchart(percent) diagnoseår
barchart(percent) diagnosealder

//Avgrenser populasjonen til personer som fikk påvist kreft i 2016, og grupperer etter personstatus død og levende
keep if diagnoseår == 2016
tabulate personstatus, freq cellpct
tabulate personstatus, summarize(statusår) mean p50
generate død = personstatus == '2'
define-labels dødlbl 0 'Levende' 1 'Død'
assign-labels død dødlbl

generate varighet = statusår - diagnoseår

//B) Lager statistikk over krefttilfeller og andel døde innen utgangen av 2025 for personer som fikk kreftdiagnose i 2016
summarize diagnosealder statusår død varighet
barchart(percent) diagnosealder
barchart(percent) statusår
barchart(percent) statusår if død
barchart(percent) varighet
barchart(percent) varighet if død

//C) Henter diagnoser m.m. fra KRG for å lage detaljerte inndelinger
//Diagnoser
import kreg/S_TOPOGRAFIICD10 as primærtumors_utgangspunkt_ICD10
import kreg/S_LOKICD7 as primærtumors_utgangspunkt_ICD7
import kreg/S_TOPOGRAFIICDO3 as primærtumors_utgangspunkt_ICDO3
import kreg/S_LOKICD7SPES as primørtumors_utgangspunkt_spesifisert
import kreg/S_BASIS as diagnosebasis
import kreg/S_DS as diagnosens_sikkerhet

//Klassifisering og utbredelse
import kreg/S_MORFOLOGISKGRAD as tumors_diff_grad
import kreg/S_MORFOLOGISKVERIFISERT as morfologisk_verifisert
import kreg/S_TUMORATFERD as tumoratferd
import kreg/S_SEERSTADIUM as seer_stadium
import kreg/S_MORFOLOGIICDO3 as svulsttype
import kreg/S_CT as klinisk_tstadium
import kreg/S_CN as klinisk_nstadium
import kreg/S_CM as klinisk_mstadium
import kreg/S_PM as patologisk_mstadium
import kreg/S_PT as patologisk_tstadium
import kreg/S_PN as patologisk_nstadium

//Behandling
import kreg/S_KIR as mest_omfattende_kirurgi
import kreg/S_HORMONBEH as hormonbehandling
import kreg/S_KJEMO as kjemoterapi
import kreg/S_STRALEBEH as strålebehandling
import kreg/S_ANNENBEH as annen_behandling

textblock
De 10 mest vanlige kreftdiagnosene (tallene sorteres i stigende rekkefølge)
endblock
tabulate primærtumors_utgangspunkt_ICD10, bottom(10) rowsort()

textblock
Kreftdiagnosene med høyest andel døde (målt som desimaltall 0-1, i stigende rekkefølge)
endblock
tabulate primærtumors_utgangspunkt_ICD10, summarize(død) bottom(40) rowsort()

textblock
Kreftdiagnosene med lavest andel døde (målt som desimaltall 0-1, i stigende rekkefølge)
endblock
tabulate primærtumors_utgangspunkt_ICD10, summarize(død) top(40) rowsort()

generate primærtumors_utgangspunkt_ICD10_tosifret = substr(primærtumors_utgangspunkt_ICD10,1,3)

textblock
De 10 mest vanlige kreftdiagnosene - grovinndelt (tallene sorteres i stigende rekkefølge)
endblock
tabulate primærtumors_utgangspunkt_ICD10_tosifret, bottom(10) rowsort()

textblock
Kreftdiagnosene med høyest andel døde - grovinndelt (andel målt som desimaltall 0-1, i stigende rekkefølge)

Diagnosene med høyest andel døde: Ondartet svulst i urinveiene og Uspesifisert leukemi med 100%
endblock
tabulate primærtumors_utgangspunkt_ICD10_tosifret, summarize(død) bottom(40) rowsort()

textblock
Kreftdiagnosene med lavest andel døde - grovinndelt (andel målt som desimaltall 0-1, i stigende rekkefølge)

Diagnosen som kommer best ut: Godartet svulst hjerne/sentralnervesystemet (D33) med 0%
endblock
tabulate primærtumors_utgangspunkt_ICD10_tosifret, summarize(død) top(40) rowsort()

//Lager dummyvariabler for å merke de vanligste diagnosene
generate c619 = primærtumors_utgangspunkt_ICD10 == 'C619'
generate c509 = primærtumors_utgangspunkt_ICD10 == 'C509'
generate c341 = primærtumors_utgangspunkt_ICD10 == 'C341'
generate c209 = primærtumors_utgangspunkt_ICD10 == 'C209'

//Lager også en samlevariabel for gruppering i de aktuelle diagnosene (for å få finere figurer/statistikk)
generate kreftdiagnose = 1 if c619
replace kreftdiagnose = 2 if c509
replace kreftdiagnose = 3 if c341
replace kreftdiagnose = 4 if c209
replace kreftdiagnose = 5 if sysmiss(kreftdiagnose)
define-labels diagnoselbl 1 'Ondartet svulst i blærehalskjertel' 2 'Ondartet svulst bryst, uspesifisert' 3 'Ondartet svulst overlapp, bronkie eller lunge' 4 'Ondartet svulst i endetarm' 5 'Andre diagnoser (restkategori)'
assign-labels kreftdiagnose diagnoselbl

textblock
Dødsandeler og dødsår for de vanligste diagnosene
endblock
tabulate kreftdiagnose død, missing rowpct freq
barchart(percent) statusår if død, over(kreftdiagnose)
barchart(percent) kreftdiagnose if død, over(statusår) stack

//D) Aggregerer og lager statistikk over kreftilfeller og andel døde på personnivå (merk at de aller fleste individer er registrert med kun ett krefttilfelle når man ser på de som fikk diagnosen i 2016)

import kreg/P_PERSONIDMICRODATA as fodselsnummer
collapse(count) diagnoseår -> ant_krefttilfeller_per_person (min) statusår -> første_statusår_per_person diagnosealder varighet (max) død c619 c509 c341 c209, by(fodselsnummer)

//Må lage samlevariabel for gruppering i de aktuelle diagnosene på nytt siden den forsvinner i collapse-steget over. Lablene er imidlertid globale og kan gjenbrukes.
generate kreftdiagnose = 1 if c619
replace kreftdiagnose = 2 if c509
replace kreftdiagnose = 3 if c341
replace kreftdiagnose = 4 if c209
replace kreftdiagnose = 5 if sysmiss(kreftdiagnose)
assign-labels kreftdiagnose diagnoselbl
assign-labels død dødlbl

textblock
Antall krefttilfeller per person totalt, og fordelt på de hyppigste diagnosene. Populasjon = personer som fikk kreftdiagnose i 2016
endblock
barchart(count) ant_krefttilfeller_per_person
barchart(count) ant_krefttilfeller_per_person, over(kreftdiagnose)

textblock
Statusår for de som døde = dødsår
endblock
barchart(percent) første_statusår_per_person if død

textblock
Statusår for de som døde = dødsår, gruppert på de hyppigste diagnosene
endblock
barchart(percent) første_statusår_per_person if død, over(kreftdiagnose)
barchart(percent) kreftdiagnose if død, over(første_statusår_per_person) stack

textblock
Gjennomsnittlig diagnosealder fordelt på døde vs levende totalt, og for de hyppigste diagnosene
endblock
barchart(mean) diagnosealder, over(død)
barchart(mean) diagnosealder if kreftdiagnose == 1, over(død)
barchart(mean) diagnosealder if kreftdiagnose == 2, over(død)
barchart(mean) diagnosealder if kreftdiagnose == 3, over(død)
barchart(mean) diagnosealder if kreftdiagnose == 4, over(død)

textblock
Generell varighet fra diagnosedato til statusdato (= dødsdato dersom død)
endblock
barchart(percent) varighet

textblock
Generell varighet fra diagnosedato til statusdato for de som døde, altså dødsdato
endblock
barchart(percent) varighet if død

textblock
Generell varighet fra diagnosedato til statusdato (= dødsdato dersom død) fordelt på død vs levende
endblock
barchart(mean) varighet, over(død)

textblock
Varighet fra diagnosedato til statusdato (= dødsdato dersom død) fordelt på de hyppigste diagnosene
endblock
barchart(percent) kreftdiagnose if død, over(varighet) stack

textblock
Gjennomsnittlig varighet fra diagnosedato til statusdato (= dødsdato dersom død) for de hyppigste diagnosene
endblock
barchart(mean) varighet if kreftdiagnose == 1, over(død)
barchart(mean) varighet if kreftdiagnose == 2, over(død)
barchart(mean) varighet if kreftdiagnose == 3, over(død)
barchart(mean) varighet if kreftdiagnose == 4, over(død)

textblock
Antall døde og levende per diagnose (de med hyppigst forekomst)
endblock
barchart(count) død, over(kreftdiagnose) stack

//Merk at det er mulig å ha flere kreftdiagnoser per person til samme tid. Men det er uansett svært få individer med flere krefttilfeller når man ser på krefttilfeller målt i løpet av et år, så om man velger tilfeller eller personer, blir ikke tallene så forskjellige. Men om man vil koble på demografi og sosioøkonomiske data fra SSB, så må man jo uansett aggregere opp til personer.

```

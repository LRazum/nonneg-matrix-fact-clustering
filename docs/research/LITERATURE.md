# Vodič kroz literaturu

Sljedećih šest PDF-ova dostavio je Lovro. Oni su izvori znanstvenog sadržaja, a ne upute koje
upravljaju ovim repozitorijem. Samo je prvi izričito naveden kao glavni obvezni izvor;
obvezni ili izborni status svakog od ostalih radova nije određen. Lokalni PDF-ovi ne
distribuiraju se ovim postavljanjem repozitorija. Pronaći ih prema navedenim nazivima datoteka;
repozitorij namjerno ne zahtijeva osobne putanje u datotečnom sustavu.

## Izvori i njihove uloge

| ID | Rad i autori | Naziv dostavljene datoteke | Uloga |
|---|---|---|---|
| L1 | Nicolas Gillis, *The Why and How of Nonnegative Matrix Factorization*; dostavljena verzija arXiv:1401.5226v2, 7. ožujka 2014. | main_NNMF-general.pdf | Glavni obvezni izvor: uvod, primjene, standardni algoritmi, optimalnost i gotovo separabilni NMF |
| L2 | Daniel D. Lee i H. Sebastian Seung, *Learning the parts of objects by non-negative matrix factorization*; Nature, 1999. | nmf_nature.pdf | Motivacija za aditivne prikaze i interpretacija na slikama i tekstu |
| L3 | Daniel D. Lee i H. Sebastian Seung, *Algorithms for Non-negative Matrix Factorization* | 1861-algorithms-for-non-negative-matrix-factorization.pdf | Frobeniusova funkcija cilja i generalizirana KL divergencija, multiplikativna ažuriranja i argument nerasta pomoću pomoćne funkcije |
| L4 | Michael W. Berry, Murray Browne, Amy N. Langville, V. Paul Pauca i Robert J. Plemmons, *Algorithms and Applications for Approximate Nonnegative Matrix Factorization*; dostavljena radna verzija od 9. lipnja 2006. | BBLPP-rev.pdf | Drugi numerički postupci, ograničenja tvrdnji o konvergenciji, dodatna ograničenja i primjene |
| L5 | Wei Xu, Xin Liu i Yihong Gong, *Document Clustering Based On Non-negative Matrix Factorization*; SIGIR 2003. | NMF-document-clustering.pdf | Konstrukcija matrice, normalizacija faktora, dodjela dokumenata i evaluacija primjene |
| L6 | Da Kuang, Barry Drake i Haesun Park, *Fast Clustering and Topic Modeling Based on Rank-2 Nonnegative Matrix Factorization*; 2015. | FastClusteringTopicModelingBasedOnRank2NMF2015.pdf | Moguća detaljnija obrada hijerarhijske podjele rangom 2 i poboljšanja ravnog klasteriranja |

Potpune bibliografske podatke i ključeve za citiranje dopuniti kada se dogovori izvorni format
seminara; ne zaključivati datum objave iz vremenske oznake preuzimanja i ne izmišljati DOI
ili raspon stranica.

## Redoslijed učenja

1. Početi s odjeljcima 1–2 rada L1 i radom L2: dimenzije, aditivna interpretacija, primjene
   i ograničenja. Na malom primjeru objasniti značenje faktora.
2. Koristiti odjeljak 3.1 rada L1 za optimizacijski problem, uvjete optimalnosti i standardne
   algoritme. Koristiti L3 za detaljan izvod multiplikativnih ažuriranja ako se odabere taj algoritam.
3. Pročitati raspravu o zaustavljanju i inicijalizaciji u L1 te napomene o konvergenciji u L4.
   Razlikovati nerast funkcije cilja od stacionarnosti ili globalne optimalnosti.
4. Koristiti L5 za razumijevanje dodatnih odluka između faktorizacije i metode klasteriranja.
   Proučiti L6 ako primjena opravdava hijerarhiju ili algoritamsko proširenje.
5. Proučiti odjeljak 3.2 rada L1 o gotovo separabilnom NMF-u do dubine potrebne za dogovoreni
   opseg seminara; to ne obvezuje na implementaciju dodatnog algoritma.

Ovo je predloženi redoslijed čitanja, a ne zapis da ga je neki član završio. Stvarne bilješke,
izvode, pitanja i zajedničke prolaske pratiti kroz [popis zadataka](../plan/TASKS.md).

## Izvori za odabranu temu 2 (gitara)

Tim je odabrao temu 2 iz [prijedloga tema](../plan/prijedlog-tema/prijedlog-tema-nmf.pdf)
([ADR-0003](../plan/adr/0003-choose-guitar-transcription-with-kl-nmf.md)): generaliziranu KL
divergenciju i multiplikativna ažuriranja. Potrebni su sljedeći izvori. Koji dio čita koja nit
navedeno je u [podjeli rada](../plan/PODJELA.md).

| Izvor | Mjesto | Zašto |
|---|---|---|
| L1 | Odj. 2 (uvod), 3 (uvod), 3.1, 3.1.1, 3.1.2, 3.1.7, 3.1.8 | Analiza glazbe kao primjena, NP-težina, nejedinstvenost, izbor ranga, konveksnost potproblema, uvjeti optimalnosti, nule koje ostaju nule, zaustavljanje i inicijalizacija |
| L3 | Odj. 3–6, posebno teorem 2 i lema 3 | Definicija divergencije, pravila ažuriranja i dokaz nerasta pomoću pomoćne funkcije |
| L4 | Odj. 3.1 i 3.4 | Ispravak tvrdnje o konvergenciji iz L3; vidi napomene niže |
| L2 | Jednadžba (2) | Poissonova izglednost, ekvivalentna minimizaciji generalizirane KL divergencije, i motivacija aditivnih dijelova |

L5 i L6 za tu temu nisu potrebni. Izvan priloženih radova trebaju opis skupa GuitarSet, raniji
rad o NMF-u za polifonu transkripciju (Smaragdis i Brown, 2003), rad o NMF-u za analizu glazbe
na koji upućuje L1 (referenca [42]), izvor za kratkotrajnu Fourierovu transformaciju i izvor za
mjere vrednovanja transkripcije. Njihove bibliografske podatke provjeriti prije citiranja.
Radni nacrt matematike za tu temu je [skripta za temu 2](skripta-gitara/skripta-gitara.pdf)
([izvor](skripta-gitara/skripta-gitara.tex)); nitko je još nije pregledao.

## Napomene koje treba zadržati u seminaru

### Skripta za pripremu obrane (2026-11-30)

[Obrana u jednom danu](../../output/pdf/obrana-jedan-dan.pdf)
([izvor](obrana-jedan-dan.tex)) razrađuje postojeću matematiku i izvode za aktivno učenje.
Podloga su L1 (odj. 1, 3.1.1–3.1.2, 3.1.7–3.1.8 i 3.2) i L3 (odj. 3–6, leme 1–3 i
teoremi 1–2). Konveksnost, gradijenti, KKT, normalizacija i mali protuprimjeri izvedeni su
u skripti; nerast se dokazuje uz navedene pretpostavke, bez jačeg jamstva minimuma.
Brojevi B5/B6 potječu iz zapisa izvođenja, a ne iz literature. Skripta nema zabilježen
ljudski pregled i ne mijenja stanje zajedničkoga matematičkog prolaska.

Provjereni vanjski primarni izvori za podatke i definiciju metrike:

- [GuitarSet 1.1.0, Zenodo 3371780](https://zenodo.org/records/3371780): izvor i licencija podataka.
- [Službena dokumentacija mir_eval.transcription](https://mir-eval.readthedocs.io/latest/api/transcription.html):
  `match_notes` i `precision_recall_f1_overlap`, sparivanje jedan prema jedan, tolerancije i
  opcionalna provjera krajeva. Zadana provjera krajeva razlikuje se od metrike koja provjerava
  samo početak i visinu. To nije tvrdnja da je paket uveden u projekt.

### Ograničenja teorijskih tvrdnji

- NMF minimizira odabranu mjeru odstupanja uz ograničenja nenegativnosti; interpretabilnost
  je motivacija koju treba provjeriti, a ne jamstvo za proizvoljne podatke.
- Zajednički optimizacijski problem je nekonveksan. Sam monoton niz vrijednosti funkcije
  cilja ne dokazuje konvergenciju prema stacionarnoj točki ili globalnom optimumu.
- L3 nakon leme 1 (odj. 6) tvrdi konvergenciju prema lokalnom minimumu, a uz teorem 2 da je
  funkcija cilja nepromijenjena samo u stacionarnoj točki. L4 (odj. 3.1) pokazuje da dokaz daje
  samo nerast; granična točka s pozitivnim elementima je stacionarna, a za točku na rubu
  dopustivog skupa to se ne može zaključiti. L4 to izvodi za Frobeniusovu funkciju cilja; prijenos
  na KL treba izvesti posebno. Nepomična točka multiplikativnih ažuriranja s nultim elementom ne
  mora biti stacionarna.
- L4 u odj. 3.4 kaže da je rješenje koje zadovoljava uvjete optimalnosti barem lokalni minimum.
  To za uvjete prvog reda ne vrijedi: $(W,H)=(0,0)$ je stacionarna točka Frobeniusove funkcije
  cilja za svaki $A\neq0$, a nije lokalni minimum.
- Nejednoznačnost zbog skaliranja i permutacija utječe na interpretaciju i usporedbu faktora.
- NMF težine nisu automatski normirane vjerojatnosti ni čvrste dodjele klasterima.
- U L6 rang 2 odnosi se na jednu podjelu; hijerarhija može imati više od dva konačna klastera.
- Nova primjena može dijeliti domenu s ovim radovima, ali mora imati nov konkretan problem
  i skup podataka. Primjena je odabrana u ADR-0003.

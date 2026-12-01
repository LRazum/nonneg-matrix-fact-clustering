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
  i skup podataka. Odabrana primjena jest prepisivanje gitare na GuitarSetu (ADR-0003).

## Radna provjera B9 (2026-12-01)

Na [Overleafu](https://www.overleaf.com/project/6ae2f9a8f7dbb8dab055a34b) pripremljena je
bilješka [dodatak/b9_provjera.tex](https://www.overleaf.com/project/6ae2f9a8f7dbb8dab055a34b): izravni izvodi nejedinstvenosti, normalizacije,
nekonveksnosti i Hessijana po H, primjer nepomične KL točke s negativnim gradijentom te
ograničenja maskiranog modela. To su referentni izvodi za usporedbu s budućim C1, ne
zapis ljudskog odobrenja ili dovršenoga B9. U pregledanom projektu datoteka
005_model_struktura_WH/model.tex imala je samo naslov; mape
`011_dokazano_nedokazano` i `013_primjena` bile su prazne.

- L1, odjeljci 3.1, 3.1.1 i 3.1.2: konveksni potproblem, KKT uvjeti i zapinjanje na
  početnim nulama. Provjerena je verzija [arXiv:1401.5226v2](https://arxiv.org/abs/1401.5226v2).
- L3, odjeljak 6, lema 1 i teorem 2: pomoćna funkcija i nerast KL cilja;
  [izvorni rad](https://proceedings.neurips.cc/paper/2000/file/f9d1152547c0bde01830b7e8bd60024c-Paper.pdf).
  Primjena istog argumenta samo na dopuštene koordinate maske vlastita je razrada.
  Nije preuzet zaključak da nerast sam dokazuje stacionarnost ili lokalni minimum.
- L4, odjeljak 3.1: praznina u tvrdnji o konvergenciji i uvjeti na rubu.
  Provjerena [mrežna verzija na stranici autorice](https://langvillea.people.charleston.edu/CSDA.pdf)
  datirana je 8. lipnja 2006.; ne tvrdi se da je svaka stranica jednaka priloženoj verziji.
- Za masku, KKT se odnosi na slobodne koordinate, uz konačnu domenu KL-a.
  `gitara.nmf.stationarity` provjerava nemaskirani ortant; to je razjašnjeno u
  [metodologiji](../plan/METHODOLOGY.md), odjeljak 2.2, i u Overleaf poglavlju B7.

Numeričke provjere iz PR-a #63 (`b9802d5`) dale su 13 uspješnih testova u Pythonu 3.12.
One potvrđuju formule i primjere na zadanim ulazima; nisu zamjena za dokaze niti za
usporedbu s nedostajućim tekstom C1. Sažetak otvorenih pitanja ostaje u zadatku #20.

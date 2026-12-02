# ADR-0007: Protokol završnog eksperimenta Z2

**Datum:** 2026-12-01 · **Status:** prihvaćeno (tim prema Lovrinoj izjavi, 2026-12-02)

## Kontekst

Z2 (#24) treba zaključiti prije C5 (#30). Prijedlog je pripremljen 2026-12-01, a tim ga je
prihvatio 2026-12-02 (odjeljak *Potvrda tima*). Prihvaćanje samo po sebi ne pokreće C5:
završno pokretanje smije početi tek kad su ispunjeni uvjeti iz odjeljka o proračunu. Odluke o temi iz ADR-0003 i o
mikro-$F_1$ iz PR-a #49 ostaju važeće. Polazište su B5/B6 i A4 opisani u
[metodologiji](../METHODOLOGY.md); usporedba predložaka iz PR-a #62 razvojni je pokus na
dvama unutarnjim foldovima. Odabir na istom validacijskom skupu daje optimističan rezultat
i ne dokazuje prednost metode na vanjskim foldovima.

## Odluka

Tim prihvaća sljedeći cjelovit protokol.

### Podaci, prikaz i predlošci

- GuitarSet 1.1.0, mikrofon, manifest iz repozitorija. Iz učenja i vrednovanja izostaviti
  dvije unaprijed poznate snimke s pomaknutim anotacijama, kako ih navodi
  `gitara.data.SHIFTED_TRACKS`: preostaje 358 snimki; gitarist 4 ima 58, ostali po 60.
- Zadržati $f_s=22050$ Hz, $N=2048$, korak 512, gornju frekvenciju 5500 Hz i amplitudu
  STFT-a. Raspon `PITCHES` ostaje 40–88 ($K=49$). Tonove 82–88 ne uklanjati na temelju
  anotacija svih gitarista; neaktivni tonovi ostaju na svojim indeksima. Ovaj prijedlog
  zamjenjuje prijedlog $K=42$ iz [metodologije](../METHODOLOGY.md), odjeljak 4.3, točka 3,
  koji Sara povlači u PR-u #71. Promjena $K$ mijenja i inicijalizaciju (P2 u #58), a C3
  rezultati iz #62 dobiveni su uz $K=49$.
- Normalizirati svaku snimku zasebno: $\widetilde A_b=A_b/\bar a_b$,
  $\bar a_b=(mn_b)^{-1}\sum_{ij}(A_b)_{ij}$. Sredina mora biti konačna i pozitivna;
  snimka nulte energije prijavljuje se, bez zamjene podataka. Primijeniti isto u učenju,
  validaciji i testu. To ne procjenjuje parametar iz drugih snimki niti koristi anotacije.
  A4 je razvojni pregled cijelog skupa. Isto vrijedi za izbor STFT-a u A6 (#68): gitarist 4
  tamo je validacijski, a u vanjskom foldu $g=4$ testni. Rezultate stoga opisati kao
  evaluaciju na istom korpusu nakon razvoja protokola, bez tvrdnje o potpuno netaknutom
  vanjskom skupu.
- Normalizacija uklanja razliku u ukupnoj razini, ali ne daje svakoj snimci istu težinu:
  $\sum_{ij}\widetilde a_{b,ij}=mn_b$ ovisi o broju okvira. Za KL vrijedi
  $D(A_b/\bar a_b\|WH_b)=\bar a_b^{-1}D(A_b\|\bar a_bWH_b)$; za Frobenius je
  odgovarajući faktor $\bar a_b^{-2}$. To je dio modela, ne nevažna promjena jedinica.
  Mnogo tišine smanjuje sredinu; to ostaje navedeno ograničenje.
- Uz fiksni $W$ normalizacija ne mijenja transkripciju, nego samo težinu snimki pri učenju
  predložaka. Ako se $A_b$ zamijeni s $cA_b$, $c>0$, multiplikativna pravila za $H$ i za KL i
  za Frobenius već nakon prvog koraka daju točno $c$ puta veće iterate. Relativni pad cilja
  ostaje isti, a `extract_notes` aktivacije dijeli maksimumom snimke. Iznimka je samo
  numerička zaštita $\varepsilon$, ako ona promijeni neki nazivnik.
- U obje NMF metode koristiti maskirano učenje, pozadinsku komponentu i $r=50$.
  Učenje prosječnih spektara ostaje razvojna usporedba iz C3. Pozadina pri izdvajanju
  nota ne sudjeluje. Isti prikaz ($N=2048$, korak 512) i pravila za note koriste spektralni
  vrhovi (A6). Zaseban STFT po metodi ne uvodi se: tražio bi novu podršku u pokretaču pred
  samu obranu. Rezultat A6 ide u seminar kao ograničenje referentne metode. Uz $N=4096$
  vrhovi na validacijskom gitaristu imaju 0,474 umjesto 0,416, što je i dalje znatno ispod
  KL-a s 0,740 (#68, optimističan izbor na istom gitaristu). Sara je to predložila u pregledu
  #65, a tim je prihvatio.
- Anotacije ne pomicati; referentne MIDI visine zadržati kao necijele vrijednosti za
  vrednovanje. Klavirska rola za učenje koristi postojeće zaokruživanje.

### Slučajnost, pravila i zaustavljanje

- Glavno unaprijed odabrano sjeme jest 0. Redoslijed je unaprijed zadan: prvo se za sve
  metode izvodi cijeli protokol sa sjemenom 0, a zatim za KL i Frobenius sa sjemenima 1 i 2.
  Ako sjemena 1 i 2 ne završe do predaje, navode se kao neizvedena, a ne prešućuju se.
  Redoslijed se ne mijenja nakon gledanja rezultata sjemena 0. Sva izvedena sjemena
  prikazuju se zasebno. Ne birati najbolje sjeme.
- Zadržati postojeće inicijalizacije, redoslijed H pa W, normalizaciju koja čuva WH,
  numeričku zaštitu $\varepsilon=10^{-12}$ i izračun stvarnog cilja u svakoj iteraciji.
- Učenje predložaka: najviše 200 iteracija, `tol=1e-4`. Transkripcija uz fiksni W:
  najviše 500 iteracija, `tol=1e-5`. Relativni pad nije provjera stacionarnosti niti
  udaljenost do optimuma. Prikazati dosezanje granice iteracija i numeričke neuspjehe.
- Jedna BLAS/OpenMP/MKL dretva. Rjeđi izračun cilja i odsijecanje malih elemenata ne
  uvoditi u ovo pokretanje; promijenili bi numerički postupak koji je ispitan u B5.

### Ugniježđena podjela i izbor hiperparametara

Za svaki vanjski gitarist $g$ pet unutarnjih podjela izostavlja par $(g,j)$ iz učenja i
vrednuje gitarista $j$. Vanjski gitarist $g$ ne sudjeluje u izboru hiperparametara.
Svaka metoda i svako sjeme biraju svoju postavku prema srednjem $F_1$ unutarnjih snimki,
kao u postojećem C4. To je kriterij izbora, a glavna završna mjera ostaje mikro-$F_1$.

| Parametar | Početne vrijednosti | Proširenje |
|---|---|---|
| Prag aktivacije $\theta$ | 0,025; 0,05; 0,1; 0,2; 0,4 | Podijeli ili pomnoži rub s 2; $0<\theta\le1$ |
| Prag ponovnog početka $\delta$ | 0,1; 0,2; 0,4; bez dijeljenja (`None`) | Pozitivni rub podijeli ili pomnoži s 2; `None` nije rub |
| Najkraće trajanje $d_{\min}$ | 0; 0,03; 0,06; 0,1 s | Rub pomakni za 0,03 s; donja granica 0 |

Početna mreža ima 80 kombinacija. Proširiti odabrane rubove najviše triput, prema
`select_hyperparameters`; preostale rubove izričito objaviti. Izjednačenja unutar
$10^{-12}$ rješava postojeće pravilo: manje rubnih koordinata, zatim redoslijed mreže.
Nakon izbora predlošci se uče na svih pet dostupnih gitarista i tek se tada boduju
snimke vanjskog gitarista. Ne mijenjati protokol na temelju tih rezultata.

### Mjere, hipoteze i izvještavanje

Prije završnog pokretanja zapisati smjerne hipoteze: KL ima veći mikro-$F_1$ od
Frobeniusa; KL ima veći mikro-$F_1$ od vrhova; srednji notni $F_1$ za `comp` manji je
nego za `solo`. Treću usporedbu tumačiti opisno jer se izvedbe razlikuju i po sadržaju.
Za drugu hipotezu postoji razvojni podatak iz A6 (#68, 0,740 naspram 0,416 na jednom
validacijskom gitaristu). Taj je izbor optimističan, pa se hipoteza zapisuje bez tvrdnje
da je time potvrđena.

- Dopušten pogodak: početak unutar 50 ms i visina unutar 50 centi; kraj se ne uspoređuje.
  Maksimalno bipartitno sparivanje i rubne konvencije ostaju kao u A5.
- Glavna tablica za sjeme 0: svih šest mikro-$F_1$ po gitaristu za KL, Frobenius i
  vrhove, jednako ponderiran prosjek, raspon i uzoračka standardna devijacija.
- Sporedno: srednji $F_1$ po snimci za `comp` i `solo`; po snimci sačuvati TP, broj
  referentnih i procijenjenih nota, P, R i F1 te odabrane parametre i rubove mreže.
- Prikazati uparene razlike po gitaristu i po snimci; gitarist je jedinica za zaključivanje,
  a 358 snimki i dodatna sjemena nisu 358 odnosno 18 neovisnih gitarista.
- Statistika je samo opisna; zaključak se ne gradi na p-vrijednostima. Za dvije glavne
  usporedbe na šest gitarista izračunati dvostrani egzaktni test predznaka, uz
  izostavljanje nultih razlika i prikaz njihova broja; prikazati sirove i Holm-korigirane
  p-vrijednosti. Najmanja moguća dvostrana p-vrijednost uz šest gitarista je
  $2/2^6\approx0{,}031$, a uz Holmovu korekciju za dvije usporedbe $0{,}0625>0{,}05$. Test
  na razini 0,05 dakle ne može odbaciti nultu hipotezu ni kad svih šest razlika ima isti
  predznak.
- Bootstrap intervali: 10000 ponovnih uzoraka šest uparenih gitarista, sjeme 20261201,
  percentili 2,5 i 97,5 % za srednju razliku. Postoji samo $\binom{11}{6}=462$ različita
  uzorka, pa je interval grub i opisan je kao takav, bez tvrdnje o populacijskoj
  nesigurnosti. Ne bootstrapirati snimke kao neovisne umjesto gitarista.
- Dodatna sjemena prikazati zasebno, uključujući neuspjehe. Izostavljanje gitarista
  provjerava prijenos na drugog svirača unutar zajedničkog repertoara, ne na novu glazbu.

### Računalni proračun i uvjeti početka C5

Za jednu NMF metodu i sjeme postoje 6 vanjskih i 15 različitih unutarnjih učenja,
ukupno 21; za 358 snimki potrebno je $6\cdot358=2148$ rješavanja aktivacija.
Za oba NMF cilja i tri sjemena to je 126 učenja i 12888 rješavanja aktivacija.
Vrhovi ne uče predloške; hiperparametre ipak biraju u istim unutarnjim podjelama.

Gruba procjena, koja nije mjerenje: #66 je za 16 učenja i 960 rješavanja trebao 85 min uz
jednu dretvu. Skaliranje na 126 učenja i 12888 rješavanja daje red veličine desetak sati ili
više na istom računalu. Zato je redoslijed sjemena zadan gore. Vrijeme ne izmišljati iz
broja poslova; prije C5 izmjeriti jedno učenje na cijelom
foldu i transkripciju te provjeriti najveću zauzetu memoriju. Podatke i cache obrađivati
po snimkama; ako učitavanje cijelog korpusa i privremene matrice prelaze raspoloživu
memoriju, prvo uvesti učitavanje po potrebi. Ne izostavljati snimke radi stjecanja vremena.
Zabilježiti procjenu ukupnog vremena, hardver i dretve; preduga izvođenja ne skraćivati
naknadnim biranjem povoljnih sjemena.

C5 smije početi tek kada su:

1. ovaj protokol prihvaćen i zapisan prije završnih rezultata;
2. pregled #62 i reprodukcija u Pythonu 3.12 završeni, a A6 spreman;
3. podržane odvojene tolerancije i granice iteracija za učenje i transkripciju u C4.
   Obje ulaze u `learning_settings` i u ključ predmemorije aktivacija;
4. normalizacija implementirana, testirana i uključena u `data_key` i u ključ
   spektrograma C4, da se stari spektrogrami bez normalizacije ne bi tiho ponovno koristili;
5. Z3 izveden na jednoj podjeli i računalni proračun izmjeren.

### Potvrda tima (2026-12-02)

Recenzenti su dokument odobrili u #65, a stajališta Sare i Mislava unesena su gore. Sara je u
pregledu #65 (2026-12-01) prihvatila protokol uz svoja stajališta, koja su unesena. Mislav je
#65 ponovno odobrio 2026-12-02 nakon unosa svojih primjedbi, a prema Lovrinoj izjavi od
2026-12-02 potvrdio je protokol i izvan GitHuba. Lovro je autor prijedloga. Time su potvrđeni:

1. cijeli protokol, pa je status „prihvaćeno”;
2. isti spektrogram za vrhove ($N=2048$) uz navedeno ograničenje, bez zasebnog STFT-a;
3. redoslijed sjemena: najprije 0, a sjemena 1 i 2 ako stignu.

Stanje preduvjeta na dan prihvaćanja, bez dodatne timske odluke o rokovima:

- preduvjete 3 i 4 (odvojene tolerancije i normalizacija u `experiments/cv.py`) uvodi
  Lovrin PR #72, koji čeka pregled;
- preduvjet 5 shvaćen je kao jedno mjereno pokretanje na jednoj podjeli. Razvojni tehnički
  Z3 `20261202T014710Z-full-z3-83fda2` (vanjski gitarist 5, sjeme 0) opisan je u PR-u #73,
  koji čeka pregled. To nije zajednički ljudski prolaz Z3 ni završni rezultat;
- A6 je u PR-u #68, koji čeka pregled.

C5 (#30) vodi nit C. Rok nije zapisan; zbog obrane 2026-12-03 sjeme 0 treba pokrenuti
čim su preduvjeti spojeni.

## Obrazloženje

B5 podupire predložene tolerancije na uzorku, a B6 pokazuje da relativni pad ne potvrđuje
stacionarnost. A4 podupire razmatranje normalizacije i potrebu za ograničenjem tvrdnji
o repertoaru. Čuvanje raspona tonova i numeričkih pravila smanjuje broj istodobnih
promjena. Usporedba predložaka iz #62 razvojni je dokaz izvedivosti; ne služi kao
procjena konačnog rezultata. U svim izvještajima ostaje razlika između mikro-prosjeka,
prosjeka po snimkama i varijabilnosti kroz sjemena.

## Odbačene mogućnosti

- Globalni odabir hiperparametara na svih šest gitarista: uključio bi testne rezultate.
- Izbor najboljeg od više sjemena nakon gledanja vanjskog F1: optimistično vrednovanje.
- Uklanjanje tonova na temelju cijelog skupa i istodobna promjena inicijalizacije:
  nepotrebna dodatna promjena pred C5.
- Rjeđi izračun cilja ili odsijecanje subnormalnih elemenata: novi numerički postupak i
  novo pravilo zaustavljanja zahtijevali bi zasebnu provjeru.
- Smanjenje mreže nakon gledanja vanjskih rezultata: naknadno prilagođavanje testa.

## Posljedice

Prihvaćanje samo po sebi ne mijenja kod ni daje nove konačne rezultate. Treba
ažurirati C4, njegove testove i ključeve predmemorije, konfiguracije C5, metodologiju,
stanje zadataka i odgovarajuće dijelove seminara/slajdova. Stare B5/B6 i C3 rezultate
zadržati uz njihove izvorne postavke; normalizacija ih ne mijenja retroaktivno.
Odluka je zabilježena 2026-12-02; Z2 (#24) ostaje otvoren dok preduvjeti nisu spojeni.

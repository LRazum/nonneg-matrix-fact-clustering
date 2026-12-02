# Matematička i eksperimentalna metodologija

Ovo je okvir potrebne dubine obrade i donošenja odluka, a ne dovršeno teorijsko poglavlje ili
prihvaćena specifikacija implementacije. Gillis je glavni izvor; dopunski su radovi navedeni
u [vodiču kroz literaturu](../research/LITERATURE.md). Funkcija cilja i algoritam odabrani su u
[ADR-0003](adr/0003-choose-guitar-transcription-with-kl-nmf.md) (vidi odjeljak 2.1). Detalji
implementacije i eksperimenata dogovaraju se u zadacima iz [podjele rada](PODJELA.md).

## 1. Oznake i model

Dosljedno koristiti orijentaciju: $A\in\mathbb{R}_{\geq0}^{m\times n}$ ima po jedan uzorak
u svakom stupcu, $W\in\mathbb{R}_{\geq0}^{m\times r}$ sadrži komponente, a
$H\in\mathbb{R}_{\geq0}^{r\times n}$ njihove težine. Model je $A\approx WH$;
$\operatorname{rank}(WH)\leq r$. Navesti što retci, stupci i unutarnja dimenzija znače za
odabrane podatke. Ako kod pohranjuje uzorke po retcima, izričito objasniti transponiranje.

Za prepisivanje gitare koristimo iste oznake kao seminar: $i$ je frekvencijski bin (redak od
$A$ i $W$), $j$ vremenski okvir (stupac od $A$ i $H$), $k$ ton, odnosno komponenta (stupac od
$W$, redak od $H$), $\tau$ indeks uzorka, $N$ duljina prozora i $L$ korak STFT-a. Korak nije
$H$ jer je $H$ matrica aktivacija. Imaginarna jedinica piše se uspravno, $\mathrm{i}$, i
pojavljuje se samo u $\omega_N = e^{-2\pi\mathrm{i}/N}$. Početak note je $t^{\mathrm{on}}$, a
vrijeme okvira $t_j$. U kodu se korak zove `hop`, a indeksi u docstringovima mogu imati druga
imena; značenje je isto.

Objasniti aditivne kombinacije, konus generiran komponentama, kompresiju niskim rangom,
odnos prema skraćenom SVD-u i PCA-u te ograničenja interpretabilnosti. Nenegativni faktori
ne moraju biti jedinstveni, rijetki ni semantički smisleni.

## 2. Funkcija cilja i optimizacija

Referentna formulacija za raspravu jest

$$
\min_{W,H\geq0} f(W,H)=\frac12\lVert A-WH\rVert_F^2.
$$

Za odabranu temu ova formulacija je referentna metoda, a odabrana funkcija cilja opisana je u
odjeljku 2.1. Objasniti pretpostavke obiju formulacija o pogrešci i usporediti ih.
Za ovaj primjer izvesti gradijente:

$$
\nabla_W f=(WH-A)H^T,\qquad \nabla_H f=W^T(WH-A).
$$

Pokazati zašto fiksiranje jednog faktora daje konveksni potproblem najmanjih kvadrata uz
ograničenje nenegativnosti, dok je zajednički problem nekonveksan. Izvesti KKT uvjete prvog reda: nenegativnost
faktora, nenegativne elemente gradijenta u stacionarnoj točki te komplementarnost
$W\odot\nabla_W f=0$ i $H\odot\nabla_H f=0$. Objasniti zašto oni ne potvrđuju globalni
optimum zajedničkog problema.

Izričito obraditi nejednoznačnost zbog skaliranja i permutacija: za pozitivnu dijagonalnu
matricu $D$ vrijedi $(WD)(D^{-1}H)=WH$. Zato pojedinačne faktore općenito nije moguće
provjeravati zahtjevom da im se svi elementi točno podudaraju s drugim pokretanjem.
Normalizacija mijenja interpretaciju faktora i mora sačuvati rekonstrukciju ako joj je svrha
samo ukloniti nejednoznačnost skaliranja.

### 2.1 Odabrana formulacija (ADR-0003)

Za temu prepisivanja gitare $A$ je amplitudni spektrogram s $m$ frekvencijskih binova u retcima i
$n$ vremenskih okvira u stupcima. Stupci od $W$ su predlošci tonova, a retci od $H$ aktivacije.
Minimiziramo generaliziranu KL divergenciju

$$
D(A\,\|\,WH)=\sum_{i,j}\Bigl(a_{ij}\log\frac{a_{ij}}{(WH)_{ij}}-a_{ij}+(WH)_{ij}\Bigr),
\qquad 0\log0=0,
$$

s gradijentima $\nabla_H D=W^T(\mathbf 1-A\oslash WH)$ i $\nabla_W D=(\mathbf 1-A\oslash WH)H^T$.
Pritom je $\oslash$ dijeljenje po elementima, a $\mathbf 1$ matrica jedinica dimenzija
$m\times n$. Multiplikativna pravila Leeja i Seunga (L3, teorem 2) glase

$$
H\leftarrow H\odot\frac{W^T(A\oslash WH)}{W^T\mathbf 1},\qquad
W\leftarrow W\odot\frac{(A\oslash WH)H^T}{\mathbf 1H^T},
$$

uz dijeljenje po elementima. Frobeniusova formulacija gore ostaje referentna metoda. Izvode
razrađuju zadaci A3, B4 i C1. Izvor pravila su odjeljci 4–6, teoremi 1 i 2 u
[radu Leeja i Seunga](https://proceedings.neurips.cc/paper/2000/file/f9d1152547c0bde01830b7e8bd60024c-Paper.pdf).

### 2.2 Numerička izvedba B2

Za blok $b$ neka je $A_b$ oblika $m\times n_b$, $W$ oblika $m\times r$, a $H_b$ oblika
$r\times n_b$. Cilj je zbroj divergencija ili pogrešaka po blokovima. U jednoj iteraciji
najprije se izračuna svaki slobodni $H_b$ uz isto $W$. Zatim se ažurira slobodni $W$, uz zbroj
brojnika i nazivnika preko blokova. Kad se ažuriraju oba faktora, svaki nenulti stupac od $W$
dijeli se svojim zbrojem, a pripadni redci svih $H_b$ množe se istim zbrojem. Time se
$WH_b$ čuva do pogreške zaokruživanja. Blokovi se ne spajaju. Privremeni spektrogram i
rekonstrukcija zauzimaju prostor reda $m\max_b n_b$, uz spremljene faktore i akumulatore.

Podaci i faktori računaju se u aritmetici `float64`. Za omjer ažuriranja s nulom i u brojniku
i u nazivniku faktor je 1. Nulti elementi faktora zadržavaju se, a nulte komponente ostaju na
istim indeksima. Za $A\oslash WH$ mjesta s $A=0$ daju nulu. Pozitivan $A$ uz $WH=0$ izvan je
domene konačne KL divergencije. Funkcija cilja tada vraća $+\infty$, a `fit` prijavljuje
neuspjeh. Kada je ε pozitivan, djelitelji u ažuriranju i u $A\oslash WH$ imaju donju granicu ε
(zadano $10^{-12}$). S ε = 0 koriste se izvorni djelitelji i opisane konvencije za nule.
Funkcija cilja računa se na stvarnom $WH$ bez ε. Za bliske pozitivne vrijednosti $a$ i $v$
račun koristi $t=(a-v)/v$ i $(1+t)\log(1+t)-t$. Za $|t|<10^{-4}$ evaluira se razvoj do
člana $t^4$, a ostatak počinje članom $-t^5/20$. To smanjuje poništavanje znamenki blizu nule.

Povijest cilja uključuje početnu vrijednost i vrijednost nakon svake iteracije. Iteracija
završava kad cilj dosegne nulu, dosegne se najveći broj iteracija ili je nenegativni relativni
pad strogo manji od tolerancije. Tolerancija nula isključuje tu provjeru. Porast se zadržava
u povijesti. Nerast iz izvornog dokaza odnosi se na točna multiplikativna pravila pod njihovim
pretpostavkama. U kodu su porasti mogući zbog zaštite ε ili aritmetike s pomičnim zarezom.
Ograničenja stacionarnosti opisuje [Gillis, odjeljak 3.1.2](https://arxiv.org/abs/1401.5226v2).

Za mjerenje udaljenosti od stacionarnosti `gradients` vraća $\nabla_W f$ i svaki
$\nabla_{H_b} f$. Uz $R_b = \mathbf 1 - A_b\oslash WH_b$ za KL, s nulom na mjestima gdje
je $A_b=0$, i $R_b = WH_b - A_b$ za $\tfrac12\|A_b-WH_b\|_F^2$, vrijedi
$\nabla_{H_b} f = W^TR_b$ i $\nabla_W f = \sum_b R_bH_b^T$. `stationarity` vraća
$\|\min(W,\nabla_W f)\|_F$ i $\bigl(\sum_b\|\min(H_b,\nabla_{H_b} f)\|_F^2\bigr)^{1/2}$.
Za $x\ge0$ vrijedi $\min(x,g)=0$ točno kada su $g\ge0$ i $xg=0$. Obje su vrijednosti
zato nula točno u točki koja zadovoljava uvjete prvog reda (KKT) na nenegativnom ortantu.
To je nužan uvjet, a ne dokaz lokalnog minimuma: za Frobeniusov cilj točka $W=0$, $H=0$
zadovoljava uvjete, a nije lokalni minimum. Sama mjera mijenja se pri preskaliranju $WD$,
$D^{-1}H$, koje čuva $WH$. Zato je `stationarity` zadano računa u uravnoteženom prikazu, u
kojem stupac $k$ od $W$ i redak $k$ od $H$ (preko svih blokova) imaju jednaku $\ell_2$-normu.
Taj je prikaz isti za svaku pozitivnu dijagonalnu $D$, pa rezultat ne ovisi o skaliranju.
Uz $\ell_1$-normalizaciju iz `fit` elementi od $W$ su reda $1/m$, pa je
$\min(W,\nabla_W f)\le W$ umjetno malen, a ostaci za $W$ i $H$ nisu usporedivi. Komponenta s
nul-stupcem u $W$ ili nul-retkom u $H$ ne preskalira se. Test provjerava gradijente središnjim
razlikama, a multiplikativna pravila kao skalirane gradijentne korake s koracima
$\eta = H\oslash(W^T\mathbf 1)$ i $W\oslash(\mathbf 1H^T)$ za KL te
$H\oslash(W^TWH)$ i $W\oslash(WHH^T)$ za Frobenius.

### 2.3 Ponašanje na stvarnim spektrogramima (B5)

**Dopuna dijagnostike, 2026-12-02.** `Templates` zadržava stvarni broj iteracija i razlog
zaustavljanja iz jezgre, a `transcribe.activation_result` vraća cijeli `NMFResult` istog
rješavanja koje koristi `activations`. Predmemorija C4 sprema te podatke, povijest cilja,
neaktivne komponente i trajanje uz pripadni faktor u istoj atomski zapisanoj NPZ datoteci.
Numerička metoda, inicijalizacije i ključevi numeričkih rezultata ostaju isti. Postojeći
zapis bez dijagnostike ostaje bez nje: broj iteracija i razlog ne zaključuju se naknadno.

Pokretač `experiments.full_validation` odvaja tri razvojne provjere: mjerenje na cijelom
skupu za učenje jednog folda (`budget`), jednu cijelu ugniježđenu podjelu (`z3`) i
stabilnost predložaka cijelih foldova (`stability`). Koristi postojeći C3 i C4. Spektrogrami
su nepromijenjene matrice `float64`, mapirane iz datoteka samo za čitanje. Na sustavima s
`madvise` jezgra nakon uporabe bloka oslobađa njegove rezidentne stranice; sljedeći pristup
ponovno čita iste bajtove. Obične matrice i mape s dopuštenim izmjenama ne odbacuju se.
Regresija za oba cilja provjerava identične faktore i povijesti običnih i mapiranih blokova,
te da se privatne izmjene u mapi s kopiranjem pri pisanju ne izgube. Zapis navodi predobradu, odabir, sadržajni ključ,
reviziju s diffom, dretve, trajanje i najveći RSS na Linuxu. Drugi sustavi bez modula
`resource` izričito imaju `null` za RSS. Zadana normalizacija sredinom pripada prijedlogu
Z2, a ova razvojna izvođenja ne prihvaćaju Z2 niti postaju završni C5. Raniji B5/B6 rezultati
ostaju vezani uz izvornu predobradu bez normalizacije razine.

Razvojni pokretač čuva kontrolnu točku učenja svakih pet iteracija: W, sve blokove H,
povijest cilja i razlog zaustavljanja. Početak je zajednička inicijalizacija C3; svaki
nastavak koristi iste funkcije jezgre i provjerava isti relativni pad nakon svake iteracije.
Na granici se cilj dodatno izračuna radi provjere identiteta, ali se ne dodaje dvaput u
povijest. Identitet kontrolne točke uključuje sadržajni ključ podataka, postavke učenja,
redoslijed snimki i verziju NumPyja. Regresija za oba cilja simulira prekid nakon spremljenog
koraka i zahtijeva bitovno iste predloške i povijesti kao neprekinuti C3. Završena tolerancija
pri nastavku ne dodaje iteracije. Vrijeme nastavljenog pokušaja i zbroj vremena optimizatora
navode se odvojeno; dodatno čitanje kontrolne točke i zapisivanje imaju stvaran trošak.

Brojevi u ovom odjeljku potječu iz pokretanja `20261126T081632Z-convergence-f0a504`
(`python -m experiments.convergence`, commit `df7d34b`, čisto radno stablo, jedna BLAS
dretva). Ranije pokretanje `20261125T092016Z-convergence-6f2ff9` (commit `eb94a59`) dalo je
iste povijesti funkcije cilja; razlikuje se samo mjerenje vremena. Slike i sažetak zapisa nalaze se u mapi
[results/convergence/](../../results/convergence/README.md). Učitani su samo gitaristi 0–4;
gitarist 5 (testni u ovom foldu) nije učitan. Svaka postavka pokrenuta je za KL i Frobenius,
za ε jednak $10^{-12}$, $10^{-9}$ i 0 te za sjemena 0, 1 i 2. Svako pokretanje ima `tol=0`, pa
jedna povijest pokazuje gdje bi `fit` stao za svaku toleranciju.

- **Bez nadzora:** snimka `00_BN1-129-Eb_comp` ($511\times962$), $r=49$, $W_0$ i $H_0$ iz
  $U(0{,}5;\,1{,}5)$, 2000 iteracija.
- **Učenje s maskom:** 20 snimki, po dvije za svaki par gitarista 0–4 i načina (sjeme odabira 0),
  ukupno 26 438 okvira. $H_0$ je maska iz klavirske role s pozadinskim retkom. $W_0$ je iz
  $U(0{,}5;\,1{,}5)$ za 38 označenih tonova i pozadinu; ostalih 11 tonova ima nul-stupac.
  Ovo je zamjena za C3 prema njegovom planu, a ne konačna metoda. 200 iteracija.
- **Transkripcija:** ista snimka kao bez nadzora, koja nije u uzorku za učenje. $W$ je fiksan i
  jednak predlošcima iz učenja s maskom s istim ciljem i sjemenom. $H_0$ ima jedinice za
  nenulte predloške, prema planu C2. Ažurira se samo $H$, 1000 iteracija.

Opažanja su empirijska i vrijede za ove podatke i početke:

1. Ni u jednom od 54 pokretanja funkcija cilja nije porasla. To je u skladu s nerastom točnih
   pravila (L3, teoremi 1 i 2), ali to opažanje nije dokaz.
2. Povijesti za tri vrijednosti ε jednake su bit po bit. Pokretač to provjerava za svaku
   postavku, cilj i sjeme, a rezultat je u sažetku (`eps_histories_identical`). Donja granica
   ε, dakle, ni u jednom pokretanju nije promijenila izračun, a uz ε = 0 nijedno pokretanje nije
   palo. Izvedeno pravilo ovdje je jednako izvornom. Uz ε = 0 nulti nazivnik uz nenulti faktor
   i brojnik prekinuo bi izvođenje, pa se to nije dogodilo; element s nultim faktorom ili s
   nultim brojnikom i nazivnikom (npr. neaktivni tonovi s maskom) pravilo ne mijenja. Ovaj
   rezultat zato ne govori što ε radi kad nazivnik nije pozitivan; to pokrivaju sintetički
   testovi u `tests/test_nmf.py`.
3. Iteracija u kojoj relativni pad prvi put padne ispod tolerancije, uz raspon po sjemenima. U
   zagradi je koliko je vrijednost cilja u toj iteraciji veća od vrijednosti u posljednjoj
   iteraciji:

   | Postavka | Cilj | $10^{-3}$ | $10^{-4}$ | $10^{-5}$ |
   |---|---|---|---|---|
   | Bez nadzora | KL | 117–132 | 481–588 (2,8–5,0 %) | 1545, 1879, iza 2000 |
   | Bez nadzora | Frobenius | 259–297 | 1499–1953 (0,4–5,3 %) | iza 2000 |
   | S maskom | KL | 15 | 27–29 (0,12–0,22 %) | 58–95 |
   | S maskom | Frobenius | 30–34 | 68–73 (0,34 %) | 165–171 |
   | Transkripcija | KL | 23 | 46 (0,17 %) | 88 |
   | Transkripcija | Frobenius | 35 | 84–86 (0,52–0,55 %) | 210–217 |

   Relativni padovi KL-a i Frobeniusa nisu u istim jedinicama, pa se brojevi iteracija dvaju
   ciljeva ne uspoređuju izravno. Razlika do posljednje iteracije nije udaljenost od optimuma.
   Bez nadzora relativni pad po iteraciji nije monoton, pa pravilo zaustavljanja može stati na
   privremenom usporavanju. Kod transkripcije, gdje je problem po $H$ konveksan, pad glatko
   opada.
4. Bez nadzora različita sjemena završavaju na različitim vrijednostima: KL od 3109,7 do 3177,4,
   a Frobenius od 1114,0 do 1125,4 nakon 2000 iteracija. To je u skladu s nekonveksnošću
   punog problema. S maskom se završne vrijednosti razlikuju najviše 0,03 % (KL) i 0,12 %
   (Frobenius).
5. Vrijeme je okvirno, jer računalo nije bilo izolirano za mjerenje. Prosjek po iteraciji
   cijelog pokretanja (medijan po sjemenima i ε, jedna dretva, uključuje izračun cilja u
   svakoj iteraciji):

   | Postavka | KL | Frobenius |
   |---|---|---|
   | Bez nadzora | 23,1 ms | 14,3 ms |
   | S maskom | 613 ms | 120 ms |
   | Transkripcija | 18,3 ms | 4,6 ms |

   Udio izračuna cilja mjeri se na završnim faktorima: medijan od pet izračuna cilja
   podijeljen je medijanom od pet cijelih iteracija iz istih faktora, istim funkcijama kao u
   `fit`. Udio je 0,69 za KL s maskom, 0,58–0,60 za KL bez nadzora i 0,64–0,80 za KL u
   transkripciji. Za Frobenius je 0,39–0,48, a u transkripciji 0,61–0,68. Izračun KL cilja
   dakle nosi većinu vremena KL iteracije. Uz linearni rast s brojem okvira KL iteracija s
   maskom na cijelom skupu za učenje jednog folda (oko 390 000 okvira) trajala bi oko 9 s.
6. Bez nadzora iteracija na kraju traje dulje od prosjeka: 28 ms prema 23 ms za KL i 46 ms
   prema 14 ms za Frobenius. Pravila elemente približavaju nuli, ali ih ne postavljaju na nulu
   (svojstvo „nule ostaju nule” vrijedi samo za početne nule). Takvi elementi postaju
   subnormalni brojevi, a račun s njima je spor. Na kraju Frobeniusovog pokretanja bez
   nadzora 886–1049 od 25 039 elemenata od $W$ i 412–465 elemenata od $H$ subnormalni su; kod
   KL-a ih je 27–44 u $W$ i 207–268 u $H$. S maskom subnormalnih elemenata nema, a u
   transkripciji ih ima 164–257 u $H$. Prvo pokretanje mjerilo je zato pogrešan udio: vrijeme
   cilja na završnim faktorima dijelilo je prosjekom iteracija cijelog pokretanja, pa je za
   Frobenius bez nadzora udio bio veći od 1.
7. Uz podatke `fit` je dodatno zauzeo najviše 73 MiB pri učenju s maskom (KL, 103 MiB
   podataka) i 32 MiB bez nadzora. Za cijeli fold to treba ponovno izmjeriti.

**Prijedlog za Z2** (#24), prihvaćen 2026-12-02 u [ADR-0007](adr/0007-propose-final-experiment-protocol.md):

- učenje predložaka: `tol` $=10^{-4}$, uz `max_iter` $=200$ kao gornju granicu. S maskom je
  vrijednost cilja pri tom zaustavljanju 0,12–0,34 % iznad vrijednosti nakon 200 iteracija;
- transkripcija: `tol` $=10^{-5}$, uz `max_iter` $=500$, jer je jedna snimka jeftina. Pri tom
  zaustavljanju vrijednost cilja je 0,03–0,12 % iznad vrijednosti nakon 1000 iteracija.
  `experiments.cv` ima za to zasebna polja `transcribe_max_iter` i `transcribe_tol` u
  `CVConfig`. Zadane vrijednosti su još 200 i $10^{-4}$, kao za učenje, dok ADR-0007 nije
  prihvaćen. Aktivacije se spremaju pod ključem koji uključuje te postavke, pa njihova
  promjena ponovno rješava $H$, a naučeni $W$ uzima iz predmemorije;
- ε ostaje $10^{-12}$: ovdje nije utjecao, a štiti od dijeljenja nulom;
- razmotriti rjeđi izračun funkcije cilja u `fit`, jer on nosi 58–80 % vremena KL iteracije.
  To mijenja pravilo zaustavljanja, pa traži odluku tima, izmjenu B2 i testove;
- subnormalne elemente za sada ne dirati. Uz predložene tolerancije učenje s maskom ih nema,
  a u transkripciji je usporenje malo. Postavljanje malih elemenata na nulu promijenilo bi
  pravilo i jamstvo nerasta, pa bi tražilo izvod i odluku tima;
- brojeve iteracija provjeriti na cijelom foldu kada postoje C3 i C4, jer je ovdje uzorak od 20
  snimki.

## 3. Izvod odabranog algoritma

Nakon odabira algoritma izvesti njegova stvarna ažuriranja iz funkcije cilja, umjesto pukog
navođenja pseudokoda. Objasniti redoslijed izmjeničnog ažuriranja, dimenzije, inicijalizaciju,
nenegativnost, računalni trošak i kriterij zaustavljanja. Ako su odabrana multiplikativna
ažuriranja, obraditi njihovu vezu sa skaliranim gradijentnim korakom i argument pomoću
pomoćne funkcije kojim se pokazuje da funkcija cilja ne raste.

Razdvojiti tri tvrdnje: nerast funkcije cilja, konvergenciju i stacionarnost iterata te globalnu
optimalnost. Točno navesti pretpostavke koje podupiru pojedinu tvrdnju. Raspraviti nule koje
ostaju nule, nulte nazivnike, neaktivne komponente, konačnu preciznost i svaku zaštitu koja se
stvarno koristi u kodu; dodavanje epsilona mijenja implementirano pravilo i traži objašnjenje.

Uključiti barem jednu malu razrađenu iteraciju ili neovisno provjerljiv numerički primjer.
Usporedba s drugim algoritmom mora biti opravdana pitanjem; ovaj je plan ne zahtijeva.

## 4. Od stvarnog problema do matrice

Prije odabira podataka zapisati pitanje i što bi korisna komponenta ili težina predstavljala.
Zabilježiti izvor, licencu i pristup, verziju ili kontrolni zbroj, uzorke i značajke, nedostajuće
vrijednosti, predobradu i orijentaciju matrice. Objasniti zašto prikaz i funkcija cilja imaju
smisla za ta mjerenja. Ne pomicati negativne podatke prešutno samo da bi se NMF mogao pokrenuti.

Ako je primjena klasteriranje, definirati pretvorbu težina u dodjelu klasterima, uključujući
normalizaciju i nejednoznačne dodjele. Prikaz temama ili komponentama i čvrsta particija
različiti su rezultati. Težine uz dodatne pretpostavke mogu predstavljati vjerojatnosti.

### 4.1 Podaci i učitavanje (A1)

Koristimo GuitarSet 1.1.0 (Zenodo 3371780, CC BY 4.0): 360 snimki šest gitarista, za svaki od
30 isječaka po jednu snimku pratnje (`comp`) i jednu solo snimku (`solo`). Ulaz je snimka
mikrofona (mono, 16 bita, 44 100 Hz), a referentne note potječu iz heksafonskog pickupa.
Izvor, kontrolni zbrojevi, provjere i poznate greške zapisani su u
[opisu podataka](../../data/README.md); arhive i datoteke provjeravaju se prema MD5 vrijednostima
i manifestu `data/manifest.csv`.

`gitara.data.load_audio` dijeli uzorke s $2^{15}$, pa su u $[-1,1)$, a zatim ih preuzorkuje na
22 050 Hz funkcijom `scipy.signal.resample_poly`, čiji niskopropusni filtar uklanja sadržaj iznad
nove Nyquistove frekvencije od 11 025 Hz prije prorjeđivanja. Harmonici koje koristimo leže
ispod oko 5,5 kHz. Razina se ne normalizira i vrijednosti se ne odrezuju: generalizirana KL
divergencija je homogena, $D(cA\,\|\,cV)=c\,D(A\,\|\,V)$, pa bi normalizacija promijenila
težinu snimki u funkciji cilja. Najveće vrijednosti snimki razlikuju se oko 17 puta; odluka o
normalizaciji pripada provjeri pretprocesiranja (A4).

`gitara.data.load_notes` vraća note iz anotacija `note_midi` kao intervale $[t^{\mathrm{on}}, t^{\mathrm{on}}+d]$ u
sekundama, izvorne necijele MIDI visine i žice 0–5, sortirano po početku. Zaokruživanje visina
na tonove iz `PITCHES` dio je klavirske role (A2). Postupanje s poznatim greškama (dvije snimke
s pomaknutim anotacijama, unisoni i duplikati na susjednim žicama) predlaže se u issueu #7 i
čeka potvrdu tima.

### 4.2 Spektrogram i klavirska rola (A2)

`gitara.spectrogram.stft_magnitude` računa amplitudni spektrogram
$a_{ij}=\bigl|\sum_{\tau=0}^{N-1} g[\tau]\,y[jL+\tau-N/2]\,\omega_N^{\,i\tau}\bigr|$, gdje je
$g[\tau]=\tfrac12-\tfrac12\cos(2\pi \tau/N)$ periodični Hannov prozor, a signal je s obje strane
dopunjen s $N/2$ nula. Okvir $j$ centriran je na uzorku $jL$, pa je
$t_j = jL/f_s$; to je zajedničko sučelje iz [podjele rada](PODJELA.md). Implementacija koristi
`numpy.fft.rfft`, a test je uspoređuje sa `scipy.signal.stft` (podudaranje do $10^{-9}$).

Početni parametri (konačan izbor u A6) su $f_s = 22\,050$ Hz, $N = 2048$ (92,9 ms),
$L = 512$ (23,2 ms, preklapanje 75 %) i $f_{\max} = 5{,}5$ kHz, pa je
$\Delta f = f_s/N \approx 10{,}77$ Hz i $m = 511$ binova. Ispod granice ostaje 66 harmonika
tona E2 (82,4 Hz), 6 harmonika tona A5 (880 Hz, najviši ton u anotacijama) i 4 harmonika tona E6
(1318,5 Hz, vrh raspona `PITCHES`). Polustepen ispod oko 181 Hz uži je od jednog bina (kod E2
iznosi 4,9 Hz), pa se susjedni duboki tonovi razlikuju po višim harmonicima, a ne po osnovnoj
frekvenciji. Dulji prozor poboljšao bi frekvencijsku, a pogoršao vremensku rezoluciju.

Amplituda se ne normalizira: sinus amplitude $c$ točno na frekvenciji bina daje $c\sum_\tau g[\tau]/2 = cN/4$.
Model $A\approx WH$ pretpostavlja da se amplitude nota zbrajaju. Za kompleksne spektre to vrijedi
točno, a za module vrijedi samo nejednakost trokuta $|X_1+X_2|\le|X_1|+|X_2|$; jednakost je
približna kad se spektri ne preklapaju. Kod tonova s zajedničkim harmonicima (npr. oktava) zbroj
modula može precijeniti stvarni spektar. Test to ilustrira na dvama udaljenim sinusima
(relativna razlika ispod $10^{-4}$ u unutrašnjim okvirima); u rubnim okvirima nagli početak i
kraj signala razlijevaju energiju po svim binovima.

`gitara.spectrogram.piano_roll` vraća logičku matricu $R\in\{0,1\}^{K\times n}$ s
$R_{kj}=1$ ako neka nota visine $\lfloor p+\tfrac12\rfloor=\texttt{PITCHES}[k]$ zadovoljava
$t^{\mathrm{on}}\le t_j<t^{\mathrm{on}}+d$. Note izvan raspona `PITCHES` (MIDI 40–88, $K = 49$) izostavljaju se uz
upozorenje s njihovim brojem. Najkraća nota traje 0,029 s, dulje od koraka od 23,2 ms, pa svaka
nota pokriva barem jedan okvir.

Na svih 360 snimki (2026-11-24): svaka ima 511 binova i 621–1969 okvira (14,4–45,7 s), ukupno
472 560 okvira (oko 3,05 h zvuka). Spektrogram svih snimki u `float64` zauzeo bi oko 1,9 GB, pa
se računa po snimci. Najveća vrijednost u $A$ je 368,5. Nijedna nota nije bez okvira i nijedna
nije izvan raspona 40–88.

### 4.3 Provjera pretprocesiranja (A4)

`python -m experiments.data_checks` mjeri na svih 360 snimki, bez izmjene podataka, ono o čemu
ovise odluke prije modela. Rezultati su u [results/data_checks/](../../results/data_checks/README.md).

1. **Razina.** Vršna razina i RMS pohranjenog 16-bitnog signala mikrofona u dBFS, broj
   odrezanih uzoraka (vrijednosti $-32\,768$ i $32\,767$) i srednja vrijednost spektrograma $A$
   s projektnim parametrima, po snimci i po gitaristu. Zbog homogenosti KL-a
   ($D(cA\,\|\,cV)=c\,D(A\,\|\,V)$) glasnije snimke imaju veću težinu pri učenju predložaka.
   Uz $\ell_1$-normirane stupce od $W$ glasnoća snimke prelazi u $H$; prag u
   `gitara.transcribe.extract_notes` ipak se primjenjuje na $H$ podijeljen njegovim maksimumom
   u snimci, pa prag sam po sebi ne ovisi o glasnoći. Normalizacija smije koristiti samo
   vrijednosti iste snimke.
   Prihvaćenu normalizaciju srednjom vrijednošću (ADR-0007) provodi
   `gitara.spectrogram.normalize_mean`: $\widetilde A_b=A_b/\bar a_b$. Snimka bez energije
   javlja `ValueError` i ne zamjenjuje se. U `experiments.cv` uključuje se zastavicom
   `--normalize mean`. Tada ulazi u ključ spektrograma, u `data_key` i u zapis pokretanja.
   Bez zastavice ključevi su isti kao prije. Uz fiksni $W$ multiplikativna pravila za $c A$ daju
   $c$ puta veće aktivacije, a `extract_notes` dijeli maksimumom snimke. Normalizacija zato
   ne mijenja transkripciju nego samo težinu snimki pri učenju predložaka, uz iznimku zaštite
   $\varepsilon$ ako ona promijeni nazivnik (provjereno testom u `tests/test_cv.py`).
2. **Poravnanje anotacija s mikrofonom.** Anotacije potječu iz heksafonskog pickupa. Funkcija
   početaka je spektralni tok: zbroj po binovima porasta $\log(1+\gamma|X|)$ između susjednih
   okvira, uz $N=1024$ (46,4 ms), korak 128 (5,8 ms) i $\gamma=100$. Za svaku snimku traži se
   pomak do $\pm0{,}5$ s koji maksimizira kroskorelaciju toka s nizom anotiranih početaka (početci
   bliži od 30 ms spajaju se), a za svaku notu vrh toka unutar $\pm50$ ms. Pomak je vrijeme
   vrha toka minus anotirani početak. Ako je najveća vrijednost toka na prvom ili zadnjem
   okviru prozora, unutar prozora nema vrha (npr. tiha nota), pa se takva nota broji
   zasebno; izvještavaju se njezin udio i pomak samo nota s vrhom unutar prozora. Sam detektor ima pristranost: na sintetičkom signalu s
   poznatim početcima vrh toka dolazi oko 15 ms prije početka (centrirani prozor od 46 ms
   „vidi” notu prije njezina središta). Zato se pristranost mjeri u istom pokretanju i
   oduzima.
3. **Comp i solo:** broj nota u sekundi, polifonija (srednji broj istodobnih nota u okvirima
   u kojima nešto svira, udio tišine) i raspon tonova.
4. **Raspon tonova i savijanje žica:** najniža i najviša visina, broj nota po zaokruženom tonu
   iz `PITCHES` i udio nota koje od najbližeg polutona odstupaju više od 25 i 40 centi.
5. **Repertoar:** sviraju li svi gitaristi iste isječke. Uspoređuju se nazivi isječaka
   (stil, progresija, tempo, tonalitet), a ne note: pratnja i solo svakog gitarista svoja su
   izvedba, a solo je improviziran.

**Pravila odluke.** Prvo pokretanje (`20261129T123344Z-data_checks-f8f368`) napravljeno je prije
nego što su pravila zapisana; zapisana su nakon njega, na Mislavljev prijedlog u pregledu
PR-a #58. Zato se uz svako pravilo navodi koliko je odluka osjetljiva na izbor praga.

- *Poravnanje:* stalni pomak cijelog skupa ispravlja se ako je medijan pomaka po snimci, nakon
  oduzimanja pristranosti detektora, po iznosu veći od 10 ms (petine tolerancije od 50 ms).
  Pojedina snimka s pomakom većim od 50 ms izostavlja se kao i dvije poznate.
- *Normalizacija:* razina se normalizira ako se srednje vrijednosti spektrograma snimki
  razlikuju više od 2 puta, jer bi tada uz KL neka snimka imala dvostruko veću težinu od druge.
- *`PITCHES`:* tonovi bez ijedne anotirane note na krajevima raspona izbacuju se.

Popis snimki s pomaknutim anotacijama sada je `gitara.data.SHIFTED_TRACKS`, na jednom mjestu
za sve pokretače. Prijedlog postupanja s poznatim greškama iz [opisa podataka](../../data/README.md)
već koriste B5 i B6; tim ga potvrđuje u PR-u za A4.

**Rezultati** pokretanja `20261129T193424Z-data_checks-9835d4` (commit `7dd918f`, čisto
radno stablo, Python 3.12, Windows; sve snimke). Sve brojke osim novog udjela vrhova na rubu
prozora jednake su onima iz prvog pokretanja `20261129T123344Z-data_checks-f8f368`
(commit `43f275f`):

- **Razina.** RMS snimki je od $-44{,}5$ do $-14{,}9$ dBFS (medijan $-26{,}5$), a srednja
  vrijednost $A$ razlikuje se 31 puta između najtiše i najglasnije snimke; RMS i srednja
  vrijednost $A$ koreliraju s $0{,}91$. Medijan RMS-a po gitaristu: $-32{,}4$, $-31{,}5$,
  $-21{,}7$, $-23{,}8$, $-25{,}7$ i $-26{,}7$ dBFS za gitariste 0–5, pa su gitaristi 0 i 1 oko
  10 dB (oko 3 puta po amplitudi) tiši od gitarista 2. U 36 snimki (26 su pratnje gitarista 2)
  signal dodiruje punu skalu, ali u samo jednom ili dva uzorka po snimci (ukupno 38 uzoraka od
  oko $4{,}8\cdot10^8$); to nije trajno odsijecanje i ne mijenja spektrogram primjetno.
- **Poravnanje.** Pristranost detektora na sintetičkom signalu je $-14{,}7$ ms (IQR 2,2 ms).
  Pomak po snimci (bez dviju poznatih) ima medijan $-17{,}4$ ms i raspon od $-29{,}0$ do
  $-11{,}6$ ms, odnosno $-2{,}7$ ms nakon oduzimanja pristranosti; nijedna snimka nema pomak veći
  od 50 ms. Po noti ($37\,155$ spojenih početaka) medijan je $-18{,}4$ ms uz IQR 6,9 ms, odnosno
  $-3{,}7$ ms nakon oduzimanja pristranosti. Kod 2,8 % nota najveća vrijednost toka je na rubu
  prozora od $\pm50$ ms (bez pravog vrha); bez njih ($36\,125$ nota) medijan je $-18{,}3$ ms uz
  IQR 6,6 ms, pa rubne točke ne mijenjaju zaključak. Dvije poznate snimke imaju izmjereni pomak
  $-406$ ms (`04_BN3-154-E_comp`) i $-319$ ms (`04_Jazz1-200-B_comp`), u skladu s prijavljenih
  $+409$ i $+309$ ms kasnijih anotacija.
- **Comp i solo** (medijani po snimkama): pratnja ima 7,8 nota u sekundi, u prosjeku 3,0
  istodobne note i 14 % tišine; solo ima 3,0 note u sekundi, 1,06 istodobnu notu i 26 % tišine.
- **Raspon i savijanje.** Visine su od 39,79 do 80,98, pa su zaokruženi tonovi 40–81; nijedna
  nota nije izvan `PITCHES`, a tonovi 82–88 nemaju nijednu notu. Tonovi 78–81 imaju redom 29,
  11, 12 i 1 notu. Medijan odstupanja od polutona je 8,6 centi; 5,4 % nota odstupa više od 25
  centi, a 1,3 % više od 40 centi.
- **Repertoar.** Svih šest gitarista svira istih 30 isječaka u obje izvedbe (60 parova).
  Unakrsna provjera s izostavljenim gitaristom zato mjeri prijenos na novog svirača i snimku,
  a ne na novu glazbu.

**Prijedlozi** za Z2 (#24); odluka je u [ADR-0007](adr/0007-propose-final-experiment-protocol.md), prihvaćenom 2026-12-02:

1. *Normalizacija:* razlika od 31 puta daleko je iznad praga od 2 puta iz pravila odluke
   (i bilo kojeg praga do 30 puta). Spektrogram svake snimke podijeliti njegovom srednjom vrijednošću,
   $A \leftarrow A/\bar a$. Koristi samo tu snimku, ne koristi anotacije i jednako se
   primjenjuje na snimke za učenje i za test. Uklanja razliku od 31 puta u težini snimki u
   funkciji cilja pri učenju predložaka. (Prag aktivacije već je neovisan o glasnoći, jer
   `extract_notes` dijeli $H$ maksimumom u snimci.) Ograničenje: snimka s
   mnogo tišine ima manju srednju vrijednost, pa se više pojača. Ako se to pokaže važnim,
   alternativa je srednja vrijednost glasnijih okvira; usporedba ide u A6 samo na gitaristima
   za učenje.
2. *Poravnanje:* ne ispravljati. Preostali pomak od oko 3 ms ispod je praga od 10 ms iz
   pravila odluke, a i bilo kojeg praga od 5 do 50 ms; dvije poznate snimke ostaju izostavljene.
3. *`PITCHES`:* zadržati 40–88 ($K=49$), kako predlaže prijedlog Z2 u PR-u #65 (ADR-0007).
   Ranije predloženo smanjenje na 40–81 ($K=42$) povučeno je 2026-12-01. Razlozi: promjena
   $K$ mijenja inicijalizaciju (Lovrin P2 u #58), C3 rezultati u #62 već su uz $K=49$, a
   uklanjanje tonova na temelju anotacija svih gitarista koristilo bi i testne podatke.
   Neaktivni tonovi 82–88 ostaju na svojim indeksima. Povučeni prijedlog i njegovo
   obrazloženje slijede radi zapisa. Smanjiti na 40–81 ($K=42$), jer tonovi 82–88 nemaju
   nijednu notu ni u jednom foldu i u učenju s maskom ionako ostaju nul-stupci. Njihovo uklanjanje ne mijenja skup
   mogućih rekonstrukcija maskiranog modela, ali postojeća inicijalizacija ovisi o broju
   komponenti, pa isto sjeme nakon promjene ne daje iste početne aktivne faktore. Za NMF bez
   nadzora smanjenje ranga mijenja i sam model. Pogođene eksperimente treba ponovno provjeriti,
   a prethodne rezultate zadržati uz izvorne postavke. Promjena dira B5, B6, C2 i C3, pa se
   uvodi zasebnim PR-om nakon odluke.
4. *Savijanje žica:* ne mijenjati zaokruživanje. Za 1,3 % nota bliskih granici od 50 centi
   klavirska rola i vrednovanje mogu se ne slagati sa sviranim tonom; to se navodi kao
   ograničenje.
5. *Repertoar:* navesti kao ograničenje u C6 i u seminaru.

### 4.4 Spektralni vrhovi i osjetljivost STFT-a (A6)

**Metoda spektralnih vrhova** (`gitara.peaks.pitch_salience`) referentna je metoda bez
učenja. Salijencija tona $k$ u okviru $j$ jest
$$
s_{kj}=\max_{i\in B(k)} a_{ij},\qquad
B(k)=\Bigl\{i : f_i>0,\ \bigl|12\log_2\bigl(f_i/f_0(k)\bigr)\bigr|\le\tfrac12\Bigr\},
$$
gdje je $f_i$ frekvencija bina, a $f_0(k)=440\cdot2^{(p_k-69)/12}$ Hz osnovna frekvencija
tona $p_k$. Ako je $B(k)$ prazan, uzima se jedan bin najbliži $f_0(k)$ u Hz. Ton čija
osnovna frekvencija leži izvan $(\min_i f_i,\ \max_i f_i]$ (ovdje je najniži bin 0 Hz) izaziva `ValueError`, umjesto da prešutno
posudi rubni bin. Matrica $S\in\mathbb{R}_{\ge0}^{K\times n}$ prolazi isti postupak za note
(`gitara.transcribe.extract_notes`) i isti ugniježđeni izbor $(\theta,\delta,d_{\min})$ u
`experiments.cv` kao aktivacije NMF-a. Pokretač u ključ predmemorije upisuje oznaku inačice
funkcije salijencije, pa njezina promjena ne ponovno koristi stare aktivacije.

*Ograničenje dubokih tonova (očekivano, nije pogreška).* Prozor od $\pm\tfrac12$ polustepena
širok je oko $0{,}058 f_0$ Hz, a razmak binova je $f_s/N$. Za $f_0 \lesssim 17 f_s/N$ prozor je
uži od razmaka binova, pa može ostati prazan. Uz $N=2048$ to je ispod oko 186 Hz: pet tonova
(40, 42, 44, 47 i 51) nema bin u prozoru, a deset tonova u pet parova (40–41, 42–43, 44–45,
46–47 i 50–51) čita točno iste binove i ima jednake retke salijencije. Primjer: E2 (82,41 Hz)
nema bin u $[80{,}1;\,84{,}8]$ Hz, najbliži je bin 8 (86,13 Hz), a on leži i u prozoru tona F2
$[84{,}8;\,89{,}9]$ Hz. Uz $N=4096$ (razmak 5,38 Hz) svaki od 49 tonova ima vlastiti
neprazan prozor. Metoda koristi samo osnovnu frekvenciju, pa nota sa slabim osnovnim tonom
(česte kod dubokih nota gitare) ima nisku salijenciju i kad su njezini harmonici jaki.
Testovi u `tests/test_peaks.py` pokazuju oba slučaja.

**Osjetljivost STFT-a** (`python -m experiments.stft_sensitivity`). Uspoređuju se
$N\in\{2048, 4096\}$ i $L\in\{256, 512\}$, uz $f_s = 22\,050$ Hz i $f_{\max}=5{,}5$ kHz, za
KL s maskiranim predlošcima i za spektralne vrhove. Protokol:

- testni gitarist 5 ne učitava se; gitarist 4 ima ulogu jednog unutarnjeg folda iz
  `experiments.cv`;
- predlošci se uče na uzorku od 3 snimke po (gitarist, način) gitarista 0–3 (24 snimke,
  `default_rng(0)` kao u B5), a prepisuju se sve snimke gitarista 4 osim dviju s pomaknutim
  anotacijama (58 snimki);
- učenje i aktivacije koriste zadane postavke `CVConfig` (200 iteracija, `tol` $= 10^{-4}$,
  sjeme 0, pozadinska komponenta), bez normalizacije razine, kao trenutačni pokretač;
- za svaku postavku $(\theta,\delta,d_{\min})$ se bira na gitaristu 4 istom mrežom i pravilom
  kao u `experiments.cv`. Prijavljeni $F_1$ je zato najbolji $F_1$ na validacijskom gitaristu:
  jednako je optimističan za sve postavke i služi samo za usporedbu postavki, nikad kao
  rezultat testa;
- svaka postavka i metoda pokreću se do kraja; neuspjeh se bilježi s porukom, a ostatak se
  nastavlja.

Ograničenje: parametri odabrani na gitaristima 0–4 neovisni su samo o testu folda 5. U
ostalim vanjskim foldovima testni gitarist sudjeluje u ovom izboru. Posebno, gitarist 4 je
ovdje validacijski, a u vanjskom foldu $g=4$ testni gitarist. Za KL to ne mijenja ništa jer
se zadržavaju početni parametri. Kad bi vrhovi dobili $N=4096$, taj bi izbor bio napravljen i
na gitaristu 4. Pristranost bi tada išla u korist referentne metode, pa bi usporedba bila
konzervativna za NMF. Plan A6 to prihvaća jer se bira samo između četiriju postavki.

*Procjena troška prije pokretanja* (`--dry-run`, 2026-12-01; tri KL iteracije uz
$N=2048$, $L=512$, skalirano s $mn$, jedna dretva, uz istodobno drugo računanje na istom
računalu): uz svih 200 iteracija učenje traje 6,5, 13, 13 i 26 min, a aktivacije 15, 29, 29 i
58 min, ukupno najviše oko 3,2 h. Podaci za učenje zauzimaju 0,10–0,41 GiB. Zaustavljanje uz
`tol` $=10^{-4}$ u B5 nastupilo je nakon 27–46 iteracija, pa je stvarno trajanje kraće.

*Rezultati* (pokretanje `20261201T194758Z-stft_sensitivity-9f1087`, commit `51d01b3`, čisto radno stablo, jedna dretva
linearne algebre; zapis u [results/stft_sensitivity/](../../results/stft_sensitivity/README.md)).
Sve postavke i obje metode završile su bez neuspjeha. $F_1$ je srednja vrijednost po 58
validacijskih snimki uz $(\theta,\delta,d_{\min})$ odabran na njima; u zagradi je $F_1$
zbrojen preko snimki. Razlika je prema $N=2048$, $L=512$, po istoj snimci (srednja
vrijednost ± standardna pogreška; broj snimki s većim $F_1$).

| $N$ | $L$ | KL: $F_1$ | KL: razlika | vrhovi: $F_1$ | vrhovi: razlika | KL: učenje + aktivacije |
|---|---|---|---|---|---|---|
| 2048 | 512 | 0,740 (0,692) | — | 0,416 (0,383) | — | 0,6 + 2,2 min |
| 2048 | 256 | 0,748 (0,699) | +0,008 ± 0,002; 42/58 | 0,416 (0,383) | −0,000 ± 0,002; 26/58 | 1,1 + 3,8 min |
| 4096 | 512 | 0,707 (0,680) | −0,033 ± 0,009; 21/58 | 0,474 (0,444) | +0,058 ± 0,008; 51/58 | 1,0 + 4,1 min |
| 4096 | 256 | 0,691 (0,667) | −0,049 ± 0,011; 20/58 | 0,468 (0,439) | +0,053 ± 0,007; 52/58 | 2,1 + 8,0 min |

Za KL je odabran $\theta = 0{,}05$ uz $N=2048$ i $\theta = 0{,}1$ uz $N=4096$, $\delta$ između
$0{,}025$ i $0{,}05$ te $d_{\min} = 0{,}1$ s. Kod vrhova uz $N=4096$, $L=256$ izbor je ostao
na rubu mreže ($\delta$ dolje, $d_{\min}$ gore) i nakon tri proširenja. Vremena su izmjerena
dok je na računalu radio i drugi račun, pa služe samo za grubi omjer troška. Prvo pokretanje
(`20261201T190457Z-stft_sensitivity-ffa22d`, isti kod prije commita) dalo je jednake $F_1$ i
odabire za svaku snimku.

Tumačenje i ograničenja: dulji prozor pomaže vrhovima, u skladu s ograničenjem dubokih
tonova opisanim gore, a KL-u odmaže, vjerojatno zbog slabije vremenske rezolucije. Kraći korak
KL-u donosi malen, ali dosljedan dobitak uz dvostruko više okvira, dakle dvostruko vrijeme i
memoriju. Standardne pogreške mjere samo razlike među snimkama istog gitarista; ne obuhvaćaju
promjenu uzorka za učenje, sjemena ni validacijskog gitarista. Frobeniusov cilj nije uključen.

*Prijedlog za Z2* (odlučeno u [ADR-0007](adr/0007-propose-final-experiment-protocol.md), 2026-12-02:
točka 1 je prihvaćena; zaseban STFT za vrhove ne uvodi se, nego svi koriste isti spektrogram uz
navedeno ograničenje):

1. za KL i Frobenius zadržati početne parametre $N=2048$, $L=512$. Dobitak od 0,008 uz
   $L=256$ ne opravdava dvostruki trošak za 21 učenje predložaka po metodi. Početni parametri se
   ne mijenjaju, pa ADR nije potreban;
2. za metodu vrhova razmotriti $N=4096$, $L=512$, kako referentna metoda ne bi bila
   oslabljena izborom koji odgovara NMF-u. To traži da pokretač podrži zasebne parametre STFT-a
   po metodi i ADR. Druga mogućnost je isti spektrogram za sve metode uz navedeno ograničenje.

## 5. Provjera implementacije

Na početku implementacije postaviti Python 3.12. Ovisnosti zaključati uz kod koji ih prvi koristi.
Numeričku metodu omogućiti pozivati neovisno o bilježnici ili stvarnom skupu podataka.
Obuhvatiti provjeru ulaza, nenegativnost i konačne izlazne vrijednosti, malu poznatu
rekonstrukciju, odgovarajuće ponašanje funkcije cilja, zaustavljanje i rubne slučajeve
odabrane metode.

Koristiti opravdane tolerancije i neovisne izračune. Kada se biblioteka koristi kao referenca,
uskladiti funkcije cilja i postavke te uzeti u obzir nejedinstvenost. Testovi i CI koriste
male sintetičke podatke ili testne podatke koje je dopušteno dalje distribuirati te ne traže
preuzimanje cijelog skupa podataka ni plaćenu uslugu.

## 6. Eksperimenti i evaluacija

Prije glavnih pokretanja dogovoriti pitanja, rangove, sjemena generatora i inicijalizacije,
postavke zaustavljanja, referentnu metodu, metrike i raspoložive računalne resurse.
Evaluaciju u domeni odabrati nakon što je poznata primjena; jedna metrika klasteriranja ili
podjela za klasifikaciju ne odgovara svakom NMF problemu.

Za svako prikazano pokretanje navesti:

- Izvor i verziju ulaza ili kontrolni zbroj te predobradu i postavke.
- Reviziju koda i postojanje nezabilježenih izmjena; ako commit još ne postoji, navesti tu
  činjenicu i identificirati radnu snimku umjesto izmišljanja revizije.
- Python okruženje i ovisnosti, rang, funkciju cilja, algoritam i sve numeričke postavke.
- Sjeme generatora i inicijalizaciju, razlog zaustavljanja, broj iteracija i vrijednost
  funkcije cilja ili pogreške.
- Metrike domene i interpretaciju te svaki neuspjeh ili izostanak konvergencije; hardver,
  postavke dretvi i obuhvat mjerenja vremena pri usporedbama brzine.

Sirove i opsežne izlaze držati lokalno, uz identifikator pokretanja. Sačuvati dovoljno
metapodataka te male odabrane tablice i slike za svaku prikazanu tvrdnju. Ne prebrisati jedini
zapis pokretanja čiji su rezultati prikazani. Stabilnost kroz dogovorena sjemena i rangove,
interpretabilnost i ograničenja raspraviti odvojeno od kvalitete rekonstrukcije. Ako postoji
izdvojeni skup za evaluaciju, parametre predobrade odrediti na dijelu za učenje i razvoj,
a konačni evaluacijski skup ne koristiti za podešavanje.

Za Z2 je 2026-12-01 pripremljen [protokol završnog eksperimenta](adr/0007-propose-final-experiment-protocol.md),
a tim ga je prihvatio 2026-12-02. On navodi prikaz, normalizaciju, sjemena, tolerancije, mrežu,
statistiku i preduvjete C5. Sam zapis ne mijenja kod: odvojene postavke i normalizaciju uvodi #72.
Normalizacija snimke njezinom sredinom ne izjednačuje težinu snimki različitog trajanja:
zbroj normaliziranih amplituda jednak je broju elemenata matrice, $mn_b$.

### 6.1 Mjere uspjeha na razini nota (A5)

`gitara.evaluate.note_scores` uspoređuje procijenjene note $\mathcal E$ sa stvarnima
$\mathcal R$. Par $(r, e)$ je dopušten ako se početci razlikuju najviše za $\Delta = 50$ ms, a
visine najviše za 50 centi, tj. $100\,|p_e - p_r| \le 50$ u MIDI jedinicama. Kraj note se ne
uspoređuje: ton gitare zamire postupno, pa je kraj nesiguran i u anotacijama. Oktava nije
pogodak. Udaljenosti se prije usporedbe zaokružuju na 4 decimale, kao u `mir_eval`, kako
razlika od točno 50 ms ili 50 centi ne bi bila odbijena zbog pogreške zaokruživanja.

Svaka nota smije sudjelovati u najviše jednom paru, pa je $\mathrm{TP}$ veličina najvećeg
sparivanja u bipartitnom grafu dopuštenih parova; računa ga
`scipy.sparse.csgraph.maximum_bipartite_matching`. Pohlepno sparivanje s najbližom notom
nije dovoljno: može potrošiti stvarnu notu koja je jedina mogućnost za neku drugu procjenu, pa
daje manji $\mathrm{TP}$; po Bergeovu teoremu sparivanje je najveće točno kad nema
proširujućeg puta. Zatim je $P = \mathrm{TP}/|\mathcal E|$, $R = \mathrm{TP}/|\mathcal R|$ i
$F_1 = 2PR/(P+R)$.
Za $\mathcal E = \emptyset$ preciznost nije definirana (vraća se `nan` uz upozorenje), a
dogovorno je $F_1 = 0$; isto vrijedi za odziv kad je $\mathcal R = \emptyset$. Unison iste
visine na dvjema žicama (odjeljak 4.1) jedna procjena može pokriti samo jednom, pa ograničava
odziv za najviše 0,26 %. Test na 100 nasumičnih transkripcija daje iste $P$, $R$ i $F_1$ kao
`mir_eval.transcription.precision_recall_f1_overlap` uz `offset_ratio=None` (Raffel i sur.,
ISMIR 2014).

**Zbrajanje preko snimki (dogovoreno u PR-u #49, 2026-11-25).** `gitara.evaluate.pool_scores`
zbraja $\mathrm{TP}$, $|\mathcal R|$ i $|\mathcal E|$ preko snimki prije dijeljenja (mikro-prosjek), pa
svaka nota vrijedi jednako i snimka bez procjena ne čini mjeru nedefiniranom. Mikro-$F_1$ nije
prosjek $F_1$ po snimkama. Tim je potvrdio:

1. Glavna mjera: mikro-$F_1$ za svakog od šest testnih gitarista u unakrsnoj provjeri;
   izvještavaju se svih šest vrijednosti, njihov prosjek i raspon. Svaki fold vrijedi
   jednako, a usporedba metoda čita se po gitaristima.
2. Sporedna mjera, radi usporedbe s literaturom: srednji $F_1$ po snimkama, posebno za `comp` i
   `solo`.
3. Za analizu pogrešaka: $F_1$ i sparene note (`matches`) svake snimke.

Uz svaki broj u seminaru i na slajdovima piše koja je to mjera. Odluka se prenosi i u plan
eksperimenata Z2 (#24).

### 6.2 Razvojna usporedba predložaka (C3)

[Opis usporedbe i reprodukcije](../../results/templates_compare/README.md) razlikuje izvorno
pokretanje iz #62 od reprodukcije u zaključanom Pythonu 3.12. Usporedba na unutarnjim
podjelama (0, 1) i (2, 3) ne daje procjenu vanjskog testnog F1. Postavka odabrana na istim
validacijskim snimkama daje optimističan rezultat; zasebno se prikazuje unaprijed fiksna
postavka. Maskirani model ima pozadinu, a prosječni predlošci je nemaju, pa se uspoređuju
cijeli postupci. Harmonijsko obogaćenje koristi zbroj amplituda predloška, ne fizikalnu
energiju signala. Uz sažetak i sliku objavljuje se detaljni comparison.json koji omogućuje
provjeru brojeva po snimci i tonu. Izbor postupka za C5 ostaje otvoren u Z2.

## 7. Pisano i usmeno objašnjenje

Za učenje u jednom danu pripremljena je [skripta za obranu](../../output/pdf/obrana-jedan-dan.pdf)
([izvor](../research/obrana-jedan-dan.tex), 2026-11-30). Razrađuje postojeće oznake, gradijente,
KKT uvjete, multiplikativna pravila, KL dokaz nerasta i Frobeniusovu majorantu te povezuje
model s planiranom transkripcijom i evaluacijom. Ne mijenja algoritam ni odluke o
eksperimentima i ne potvrđuje ljudski pregled ili razumijevanje. Rezultati B5/B6 odvojeni su
od još nedostupnoga završnog notnog $F_1$ u pregledanoj lokalnoj kopiji.

Seminar povezuje problem, matricu, funkciju cilja, izvod, kod, eksperimente i zaključke.
Teorijske izvore citirati navođenjem odjeljka ili teorema gdje je moguće. Projektne slike
povezati s pokretanjem koje ih je proizvelo i razlikovati ih od preuzetih ilustracija.
Seminar i prezentacija pišu se na hrvatskom. Prezentacija koristi iste definicije i rezultate.
Sva tri člana vježbaju objašnjavanje cijelog postupka.

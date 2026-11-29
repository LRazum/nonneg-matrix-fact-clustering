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

`gitara.data.load_notes` vraća note iz anotacija `note_midi` kao intervale $[t_0, t_0+d]$ u
sekundama, izvorne necijele MIDI visine i žice 0–5, sortirano po početku. Zaokruživanje visina
na tonove iz `PITCHES` dio je klavirske role (A2). Postupanje s poznatim greškama (dvije snimke
s pomaknutim anotacijama, unisoni i duplikati na susjednim žicama) predlaže se u issueu #7 i
čeka potvrdu tima.

### 4.2 Spektrogram i klavirska rola (A2)

`gitara.spectrogram.stft_magnitude` računa amplitudni spektrogram
$A_{kt}=\bigl|\sum_{n=0}^{N-1} w[n]\,y[tH+n-N/2]\,e^{-2\pi i kn/N}\bigr|$, gdje je
$w[n]=\tfrac12-\tfrac12\cos(2\pi n/N)$ periodični Hannov prozor, a signal je s obje strane
dopunjen s $N/2$ nula. Okvir $t$ centriran je na uzorku $tH$, pa je
$t_j = jH/f_s$; to je zajedničko sučelje iz [podjele rada](PODJELA.md). Implementacija koristi
`numpy.fft.rfft`, a test je uspoređuje sa `scipy.signal.stft` (podudaranje do $10^{-9}$).

Početni parametri (konačan izbor u A6) su $f_s = 22\,050$ Hz, $N = 2048$ (92,9 ms),
$H = 512$ (23,2 ms, preklapanje 75 %) i $f_{\max} = 5{,}5$ kHz, pa je
$\Delta f = f_s/N \approx 10{,}77$ Hz i $m = 511$ binova. Ispod granice ostaje 66 harmonika
tona E2 (82,4 Hz), 6 harmonika tona A5 (880 Hz, najviši ton u anotacijama) i 4 harmonika tona E6
(1318,5 Hz, vrh raspona `PITCHES`). Polustepen ispod oko 181 Hz uži je od jednog bina (kod E2
iznosi 4,9 Hz), pa se susjedni duboki tonovi razlikuju po višim harmonicima, a ne po osnovnoj
frekvenciji. Dulji prozor poboljšao bi frekvencijsku, a pogoršao vremensku rezoluciju.

Amplituda se ne normalizira: sinus amplitude $a$ točno na frekvenciji bina daje $a\sum_n w[n]/2$.
Model $A\approx WH$ pretpostavlja da se amplitude nota zbrajaju. Za kompleksne spektre to vrijedi
točno, a za module vrijedi samo nejednakost trokuta $|X_1+X_2|\le|X_1|+|X_2|$; jednakost je
približna kad se spektri ne preklapaju. Kod tonova s zajedničkim harmonicima (npr. oktava) zbroj
modula može precijeniti stvarni spektar. Test to ilustrira na dvama udaljenim sinusima
(relativna razlika ispod $10^{-4}$ u unutrašnjim okvirima); u rubnim okvirima nagli početak i
kraj signala razlijevaju energiju po svim binovima.

`gitara.spectrogram.piano_roll` vraća logičku matricu $R\in\{0,1\}^{K\times n}$ s
$R_{kt}=1$ ako neka nota visine $\lfloor p+\tfrac12\rfloor=\texttt{PITCHES}[k]$ zadovoljava
$t_0\le t_j<t_0+d$. Note izvan raspona `PITCHES` (MIDI 40–88, $K = 49$) izostavljaju se uz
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
   Uz $\ell_1$-normirane stupce od $W$ glasnoća snimke prelazi u $H$, pa i prag aktivacije
   ovisi o njoj. Normalizacija smije koristiti samo vrijednosti iste snimke.
2. **Poravnanje anotacija s mikrofonom.** Anotacije potječu iz heksafonskog pickupa. Funkcija
   početaka je spektralni tok: zbroj po binovima porasta $\log(1+\gamma|X|)$ između susjednih
   okvira, uz $N=1024$ (46,4 ms), korak 128 (5,8 ms) i $\gamma=100$. Za svaku snimku traži se
   pomak do $\pm0{,}5$ s koji maksimizira kroskorelaciju toka s nizom anotiranih početaka (početci
   bliži od 30 ms spajaju se), a za svaku notu vrh toka unutar $\pm50$ ms. Pomak je vrijeme
   vrha toka minus anotirani početak. Sam detektor ima pristranost: na sintetičkom signalu s
   poznatim početcima vrh toka dolazi oko 15 ms prije početka (centrirani prozor od 46 ms
   „vidi” notu prije njezina središta). Zato se pristranost mjeri u istom pokretanju i
   oduzima. Pomak se ispravlja samo ako je usporediv s tolerancijom od 50 ms.
3. **Comp i solo:** broj nota u sekundi, polifonija (srednji broj istodobnih nota u okvirima
   u kojima nešto svira, udio tišine) i raspon tonova.
4. **Raspon tonova i savijanje žica:** najniža i najviša visina, broj nota po zaokruženom tonu
   iz `PITCHES` i udio nota koje od najbližeg polutona odstupaju više od 25 i 40 centi.
5. **Repertoar:** sviraju li svi gitaristi iste isječke.

Popis snimki s pomaknutim anotacijama sada je `gitara.data.SHIFTED_TRACKS`, na jednom mjestu
za sve pokretače. Prijedlog postupanja s poznatim greškama iz [opisa podataka](../../data/README.md)
već koriste B5 i B6; tim ga potvrđuje u PR-u za A4.

**Rezultati** pokretanja `20261129T123344Z-data_checks-f8f368` (commit `43f275f`, čisto
radno stablo, Python 3.12, Windows; sve snimke):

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
  $-3{,}7$ ms nakon oduzimanja pristranosti. Dvije poznate snimke imaju izmjereni pomak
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

**Prijedlozi** (čekaju odluku tima prije Z2, #24):

1. *Normalizacija:* spektrogram svake snimke podijeliti njegovom srednjom vrijednošću,
   $A \leftarrow A/\bar a$. Koristi samo tu snimku, ne koristi anotacije i jednako se
   primjenjuje na snimke za učenje i za test. Uklanja razliku od 31 puta u težini snimki u
   funkciji cilja i čini prag aktivacije prenosivim među gitaristima. Ograničenje: snimka s
   mnogo tišine ima manju srednju vrijednost, pa se više pojača. Ako se to pokaže važnim,
   alternativa je srednja vrijednost glasnijih okvira; usporedba ide u A6 samo na gitaristima
   za učenje.
2. *Poravnanje:* ne ispravljati. Preostali pomak od nekoliko milisekundi mnogo je manji od
   tolerancije od 50 ms; dvije poznate snimke ostaju izostavljene.
3. *`PITCHES`:* smanjiti na 40–81 ($K=42$), jer tonovi 82–88 nemaju nijednu notu ni u jednom
   foldu i u učenju s maskom ionako ostaju nul-stupci. Rezultat se time ne mijenja, ali rang i
   slike postaju jasniji. Promjena dira B5, B6, C2 i C3, pa se uvodi zasebnim PR-om nakon odluke.
4. *Savijanje žica:* ne mijenjati zaokruživanje. Za 1,3 % nota bliskih granici od 50 centi
   klavirska rola i vrednovanje mogu se ne slagati sa sviranim tonom; to se navodi kao
   ograničenje.
5. *Repertoar:* navesti kao ograničenje u C6 i u seminaru.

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

**Zbrajanje preko snimki (prijedlog, čeka potvrdu tima).** `gitara.evaluate.pool_scores` zbraja
$\mathrm{TP}$, $|\mathcal R|$ i $|\mathcal E|$ preko snimki prije dijeljenja (mikro-prosjek), pa
svaka nota vrijedi jednako i snimka bez procjena ne čini mjeru nedefiniranom. Mikro-$F_1$ nije
prosjek $F_1$ po snimkama. Predlažemo:

1. Glavna mjera: mikro-$F_1$ za svakog od šest testnih gitarista u unakrsnoj provjeri;
   izvještavaju se svih šest vrijednosti, njihov prosjek i raspon. Svaki fold vrijedi
   jednako, a usporedba metoda čita se po gitaristima.
2. Sporedna mjera, radi usporedbe s literaturom: srednji $F_1$ po snimkama, posebno za `comp` i
   `solo`.
3. Za analizu pogrešaka: $F_1$ i sparene note (`matches`) svake snimke.

## 7. Pisano i usmeno objašnjenje

Seminar povezuje problem, matricu, funkciju cilja, izvod, kod, eksperimente i zaključke.
Teorijske izvore citirati navođenjem odjeljka ili teorema gdje je moguće. Projektne slike
povezati s pokretanjem koje ih je proizvelo i razlikovati ih od preuzetih ilustracija.
Seminar i prezentacija pišu se na hrvatskom. Prezentacija koristi iste definicije i rezultate.
Sva tri člana vježbaju objašnjavanje cijelog postupka.

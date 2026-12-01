# Nenegativna matrična faktorizacija: prepisivanje gitare u note

Seminar iz kolegija **Matrične i tenzorske metode u analizi podataka**
Prirodoslovno-matematički fakultet Sveučilišta u Zagrebu, Matematički odsjek, 2026./2027.

**Autori:** Sara Grgurić, Mislav Plavac i Lovro Razum

> Može li nenegativna matrična faktorizacija (NMF) iz snimke akustične gitare prepoznati koje
> se note sviraju i kada, i to za gitarista kojeg model nije vidio tijekom učenja?

Seminar detaljno obrađuje matematiku NMF-a: model, funkciju cilja, uvjete optimalnosti,
multiplikativna pravila i dokaz nerasta. Metodu smo implementirali u Pythonu i primijenili na
skup podataka [GuitarSet](https://doi.org/10.5281/zenodo.3371780). Glavni izvor je
N. Gillis, *The Why and How of Nonnegative Matrix Factorization* (2014).

**Seminar i prezentacija** nalaze se u mapi [materijali/](materijali/README.md).

---

## Sadržaj

1. [Problem](#problem)
2. [Model i algoritam](#model-i-algoritam)
3. [Od snimke do nota](#od-snimke-do-nota)
4. [Podaci i vrednovanje](#podaci-i-vrednovanje)
5. [Rezultati](#rezultati)
6. [Pokretanje i reprodukcija](#pokretanje-i-reprodukcija)
7. [Struktura repozitorija](#struktura-repozitorija)
8. [Tim i organizacija rada](#tim-i-organizacija-rada)
9. [Literatura](#literatura)

---

## Problem

Snimku prikazujemo amplitudnim spektrogramom $A\in\mathbb{R}_{\ge0}^{m\times n}$. Retci su
frekvencijski binovi, a stupci kratki vremenski okviri. Spektar akorda približno je zbroj
spektara pojedinih tonova, pa je aditivni nenegativni model prirodan:

$$
A \approx WH,\qquad W\in\mathbb{R}_{\ge0}^{m\times r},\quad H\in\mathbb{R}_{\ge0}^{r\times n}.
$$

Stupac $k$ matrice $W$ je **spektralni predložak** tona $k$, a redak $k$ matrice $H$ njegova
**aktivacija** kroz vrijeme. Rang $r$ jednak je broju tonova gitare u modelu (MIDI 40–88, od
E2 do E6, dakle 49 tonova) i jednoj pozadinskoj komponenti. Iz aktivacija se zatim
izdvajaju note s početkom, krajem i visinom.

## Model i algoritam

**Funkcija cilja.** Minimiziramo generaliziranu Kullback–Leiblerovu divergenciju

$$
D(A\,\|\,WH)=\sum_{i,j}\Bigl(a_{ij}\log\frac{a_{ij}}{(WH)_{ij}}-a_{ij}+(WH)_{ij}\Bigr).
$$

Minimizacija $D$ ekvivalentna je maksimizaciji Poissonove izglednosti. Divergencija je
homogena stupnja 1: $D(cA\,\|\,cV)=c\,D(A\,\|\,V)$. Kvadrat Frobeniusove norme
$\tfrac12\|A-WH\|_F^2$, koji koristimo kao referentnu metodu, homogen je stupnja 2. Glasni
dijelovi spektra zato kod KL-a manje nadjačavaju tihe, poput viših harmonika.

**Multiplikativna pravila** (Lee i Seung, 2001.) uz $\oslash$ kao dijeljenje po elementima:

$$
H\leftarrow H\odot\frac{W^T(A\oslash WH)}{W^T\mathbf 1},\qquad
W\leftarrow W\odot\frac{(A\oslash WH)H^T}{\mathbf 1H^T}.
$$

Pravila čuvaju nenegativnost i nule. Mogu se protumačiti kao gradijentni korak sa
skaliranom duljinom koraka. Pomoću pomoćne funkcije dokazuje se da vrijednost funkcije cilja
ne raste.

**Što jest, a što nije dokazano.** Nerast vrijednosti cilja ne povlači konvergenciju prema
stacionarnoj točki, a još manje prema globalnom minimumu (Gillis, odj. 3.1.2; Berry i sur.,
odj. 3.1). Zajednički problem po $(W,H)$ nije konveksan i nema jedinstveno rješenje:
$(WD)(D^{-1}H)=WH$ za svaku pozitivnu dijagonalnu matricu $D$, a stupce možemo i permutirati.
Uz fiksni $W$ problem po $H$ jest konveksan. Zato prepisivanje nove snimke s naučenim
predlošcima ima jasnu matematičku osnovu. Udaljenost od stacionarnosti mjerimo ostatkom
KKT uvjeta $\|\min(H,\nabla_H D)\|_F$.

Cijeli izvod nalazi se u seminaru, a sažetak oznaka, numeričkih zaštita i kriterija
zaustavljanja u [metodologiji](docs/plan/METHODOLOGY.md), odjeljak 2.

## Od snimke do nota

```mermaid
flowchart LR
    S["Snimka<br/>WAV, 44,1 kHz"] --> F["STFT<br/>N = 2048, L = 512<br/>do 5,5 kHz"]
    F --> A["Spektrogram A<br/>511 × n"]
    A --> W["Predlošci W<br/>KL-NMF s maskom<br/>iz anotacija"]
    A --> H["Aktivacije H<br/>uz fiksni W"]
    W --> H
    H --> N["Note<br/>prag θ, ponovni napad δ,<br/>najkraće trajanje d_min"]
    N --> E["F₁ na razini nota<br/>50 ms, 50 centi"]
```

1. **Spektrogram** (`gitara.spectrogram`). Signal se preuzorkuje na 22 050 Hz. Koristi se
   Hannov prozor duljine $N=2048$ (92,9 ms) i korak $L=512$ (23,2 ms), a zadržavaju se binovi
   do 5,5 kHz, njih 511.
2. **Učenje predložaka** (`gitara.templates`, `gitara.nmf`). Na snimkama gitarista za učenje
   anotacije određuju masku: ton smije biti aktivan samo u okvirima u kojima stvarno svira.
   Tada multiplikativna pravila uče jedan predložak po tonu. Maska ujedno uklanja
   nejedinstvenost zbog permutacije.
3. **Aktivacije** (`gitara.transcribe`). Za novu snimku $W$ je fiksan, a $H$ se računa istim
   pravilom, kao rješenje konveksnog problema.
4. **Note.** Aktivacije se normiraju najvećom vrijednošću u snimci. Okviri iznad praga $\theta$
   čine note, nagli porast iznad $\delta$ dijeli notu na dvije, a note kraće od $d_{\min}$
   odbacuju se.
5. **Vrednovanje** (`gitara.evaluate`). Preciznost, odziv i $F_1$ na razini nota, uz
   toleranciju početka 50 ms i visine 50 centi, kao u `mir_eval`.

## Podaci i vrednovanje

**GuitarSet 1.1.0** (Xi i sur., ISMIR 2018; licenca CC BY 4.0) sadrži 360 snimki šestero
gitarista, oko 3 sata zvuka. Svaki gitarist svira iste isječke u pet stilova, uz pratnju
(*comp*) i solo dionicu (*solo*). Sirovi podaci nisu u repozitoriju. Naredba za preuzimanje
provjerava MD5 svake datoteke prema [manifestu](data/manifest.csv), a izvor, licenca i
poznate greške opisani su u [opisu podataka](data/README.md).

**Protokol.** Unakrsna provjera s izostavljenim gitaristom (šest foldova). Predlošci se uče na
pet gitarista, a testira se na šestom. Hiperparametri $(\theta,\delta,d_{\min})$ biraju se
ugniježđenom provjerom samo na gitaristima za učenje (`experiments/cv.py`).

**Referentne metode.** Isti postupak s Frobeniusovom normom i metoda spektralnih vrhova bez
učenja.

## Rezultati

Svaka slika i brojka u nastavku potječe iz pokretanja čiji je zapis objavljen u
[results/](results/). Zapis sadrži identifikator pokretanja, commit, konfiguraciju, sjemena,
MD5 manifesta podataka i okruženje. Glavni eksperiment na svih šest foldova (C5) još nije
proveden. Prikazani rezultati odnose se na ponašanje algoritma i na pripremu podataka.

### Provjera podataka

Mjerenja na svih 360 snimki ([results/data_checks/](results/data_checks/README.md)):

- glasnoća snimki razlikuje se do 31 puta, pa predlažemo normalizaciju razine po snimci;
- anotacije su s mikrofonom poravnate na oko 3 ms, a tolerancija vrednovanja je 50 ms;
- dvije snimke s poznatim pomakom anotacija izostavljaju se iz učenja i vrednovanja.

### Konvergencija na stvarnim spektrogramima

U 54 izvođenja nije zabilježen porast funkcije cilja ni numerički neuspjeh. Izvođenja
pokrivaju dvije funkcije cilja, tri sjemena, tri vrijednosti numeričke zaštite $\varepsilon$
i tri postavke. Pri učenju s maskom KL dostiže relativni pad $10^{-4}$ nakon 27–29 iteracija,
a Frobenius nakon 68–73. Ta dva relativna pada mjere različite funkcije cilja, pa ista
granica ne znači jednaku točnost.

![Funkcija cilja i relativni pad pri učenju s maskom](results/convergence/masked.png)

*Učenje predložaka s maskom na 20 snimki gitarista za učenje: tri sjemena, tri vrijednosti ε
(krivulje se poklapaju). Pokretanje `20261126T081632Z-convergence-f0a504`,
[opis](results/convergence/README.md).*

### Nejedinstvenost faktorizacije

Bez maske različita sjemena daju različite faktore iste snimke. Komponente se slažu tek nakon
sparivanja permutacijom (Hungarian), i to sa srednjom kosinusnom sličnošću 0,83–0,90; bez
sparivanja ona je 0,05–0,15. Ni nakon 2000 iteracija sjemena ne završavaju u istoj točki.
To je eksperimentalna ilustracija nejedinstvenosti iz teorije.

![Sličnost komponenti različitih sjemena nakon sparivanja](results/stability/stability.png)

*NMF bez nadzora jedne snimke, $r=49$, 10 sjemena. Pokretanje
`20261127T142405Z-stability-0153e3`, [opis](results/stability/README.md).*

Maska iz anotacija fiksira značenje svake komponente. Predlošci istog tona tada su gotovo
jednaki kroz sjemena: najmanji medijan sličnosti je 0,9995 za KL. Kroz foldove medijan
iznosi oko 0,97, a odstupaju rijetko svirani tonovi.

![Sličnost predložaka istog tona kroz sjemena i foldove](results/template_stability/template_stability.png)

*Predlošci naučeni s maskom, 6 foldova, 3 sjemena. Pokretanje
`20261127T144648Z-template_stability-7a9d17`, [opis](results/template_stability/README.md).*

### Stanje projekta

| Dio | Stanje |
|---|---|
| Matematika (model, KL, pravila, dokaz nerasta, KKT, nejedinstvenost) | razrađena u seminaru |
| Jezgra NMF-a, spektrogram, transkripcija, vrednovanje, pokretač unakrsne provjere | implementirano i testirano |
| Provjera podataka, konvergencija, stabilnost | provedeno, rezultati gore |
| Metoda spektralnih vrhova i izbor parametara STFT-a | u pregledu ([PR #68](https://github.com/LRazum/nonneg-matrix-fact-clustering/pull/68)) |
| Plan glavnog eksperimenta | prijedlog u pregledu ([PR #65](https://github.com/LRazum/nonneg-matrix-fact-clustering/pull/65)) |
| Glavni eksperiment (šest foldova, KL, Frobenius, vrhovi) i analiza pogrešaka | slijedi |

## Pokretanje i reprodukcija

Potrebni su Python 3.12 i [uv](https://docs.astral.sh/uv/). Sve naredbe pokreću se iz
korijena repozitorija.

```bash
uv sync --locked                          # okruženje prema zaključanim verzijama
uv run python -m unittest discover -s tests   # testovi na sintetičkim podacima, bez GuitarSeta
uv run python -m gitara.data download     # GuitarSet (~0,7 GB) u data/raw/, uz provjeru MD5
```

Eksperimenti (svako pokretanje stvara zapis u `results/runs/<id>/`):

```bash
uv run python -m experiments.data_checks          # provjera podataka (A4)
uv run python -m experiments.convergence          # konvergencija KL i Frobeniusa (B5)
uv run python -m experiments.stability            # nejedinstvenost bez nadzora (B6)
uv run python -m experiments.template_stability   # stabilnost predložaka s maskom (B6)
uv run python -m experiments.cv --dry-run         # opseg unakrsne provjere
```

Za usporedive vremenske rezultate pokretanja smo izvodili s jednom dretvom linearne algebre
(`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`). Testovi provjeravaju
nenegativnost i konačnost izlaza, nerast funkcije cilja, gradijente (usporedbom s konačnim
razlikama), pravila kao skalirane gradijentne korake, ponašanje na nulama, STFT (usporedbom
sa SciPyjem) i vrednovanje (usporedbom s `mir_eval`).

## Struktura repozitorija

```text
src/gitara/          paket: podaci, spektrogram, NMF, predlošci, transkripcija, vrednovanje
  data.py              učitavanje GuitarSeta i anotacija, preuzimanje uz provjeru MD5
  spectrogram.py       STFT, frekvencije tonova, klavirska rola
  nmf.py               KL i Frobenius: funkcije cilja, multiplikativna pravila, gradijenti, KKT
  templates.py         učenje predložaka s maskom i prosjek spektara
  transcribe.py        aktivacije uz fiksni W i izdvajanje nota
  evaluate.py          preciznost, odziv i F1 na razini nota
  provenance.py        zapis podrijetla svakog pokretanja
experiments/         ponovljiva pokretanja (python -m experiments.<naziv>)
tests/               jedinični i numerički testovi
results/             objavljeni zapisi pokretanja, slike i tablice
data/                opis i manifest GuitarSeta (sirovi podaci izvan Gita)
materijali/          seminar i prezentacija u PDF formatu
docs/                metodologija, odluke (ADR), plan rada i literatura
```

## Tim i organizacija rada

Rad je podijeljen na tri niti. Svaka obuhvaća matematiku, kod, eksperimente i dio seminara:

| Nit | Član | Sadržaj |
|---|---|---|
| A: od snimke do matrice i od nota do $F_1$ | Sara Grgurić | signal i STFT, KL divergencija i njezina statistička interpretacija, podaci, vrednovanje, spektralni vrhovi |
| B: od matrice do faktora | Lovro Razum | uvjeti optimalnosti, multiplikativna pravila i dokaz nerasta, implementacija NMF-a, konvergencija i stabilnost |
| C: od faktora do nota | Mislav Plavac | struktura problema i nejedinstvenost, učenje predložaka, transkripcija, unakrsna provjera i glavni eksperiment |

Pregled ide u krug: A pregledava B, B pregledava C, a C pregledava A. Svaka promjena ide kroz
pull request koji odobrava drugi član tima. Svaki član treba razumjeti cijeli projekt, a ne
samo svoju nit. Važne odluke zabilježene su u [zapisima odluka](docs/plan/adr/), a plan i
pojedinosti u [kazalu dokumentacije](docs/INDEX.md).

Pri izradi koda i dokumentacije koristili smo AI alate kao pomoćna sredstva. Autori su članovi
tima i odgovaraju za svaki redak i svaku tvrdnju. Pravila rada za ljude i alate nalaze se u
[AGENTS.md](AGENTS.md) i [protokolu promjena](docs/CHANGE_PROTOCOL.md).

## Literatura

1. N. Gillis, *The Why and How of Nonnegative Matrix Factorization*, arXiv:1401.5226v2, 2014.
   Glavni izvor.
2. D. D. Lee i H. S. Seung, *Learning the parts of objects by non-negative matrix
   factorization*, Nature 401, 1999.
3. D. D. Lee i H. S. Seung, *Algorithms for Non-negative Matrix Factorization*, NIPS 13, 2001.
4. M. W. Berry, M. Browne, A. N. Langville, V. P. Pauca i R. J. Plemmons, *Algorithms and
   Applications for Approximate Nonnegative Matrix Factorization*, 2006.
5. W. Xu, X. Liu i Y. Gong, *Document Clustering Based On Non-negative Matrix Factorization*,
   SIGIR 2003.
6. D. Kuang, B. Drake i H. Park, *Fast Clustering and Topic Modeling Based on Rank-2
   Nonnegative Matrix Factorization*, 2015.
7. Q. Xi, R. M. Bittner, J. Pauwels, X. Ye i J. P. Bello, *GuitarSet: A Dataset for Guitar
   Transcription*, ISMIR 2018. Podaci: [doi:10.5281/zenodo.3371780](https://doi.org/10.5281/zenodo.3371780).

Uloga svakog izvora i mjesta na koja se pozivamo navedeni su u
[pregledu literature](docs/research/LITERATURE.md).

---

<details>
<summary><b>Za članove tima: lokalne provjere i tijek rada</b></summary>

Pravila rada su u [AGENTS.md](AGENTS.md). Zadaci su GitHub issuei iz
[podjele rada](docs/plan/PODJELA.md). Svaki zadatak dobiva svoju granu (npr. `lovro/<tema>`) i PR koji
zatvara issue s `Closes #N`. [Protokol promjena](docs/CHANGE_PROTOCOL.md) navodi koju
dokumentaciju treba uskladiti uz pojedinu vrstu promjene.

```bash
uv sync --locked
python3 tools/check_before_stop.py   # dokumentacija, testovi alata i projektne provjere
```

Zasebne naredbe, CI i lokalni hookovi opisani su u [tijeku rada](docs/plan/PIPELINE.md), a
nalazi i dnevna provjera u [uputama za pregled](docs/plan/AI_REVIEW.md).

</details>

# C3: razvojna usporedba predložaka

Maskirani NMF i prosječni spektri uspoređuju se na unutarnjim podjelama (0, 1) i (2, 3),
za KL i Frobenius, uz sjemena maskiranog učenja 0, 1 i 2. U oba slučaja učenje koristi
238 snimki četiri gitarista (dvije poznate pomaknute anotacije su izostavljene), a
validacija 60 snimki jednog gitarista. Ukupno je 16 učenja i 960 rješavanja aktivacija.

Ovo je razvojna usporedba dvaju cijelih postupaka: maskirani model uključuje pozadinu,
a prosječni predlošci dobiveni su samo iz okvira s jednom notom i nemaju pozadinski
stupac. Razlika F1 zato nije izoliran učinak načina učenja W.

## Izvorno i ponovljeno pokretanje

- Izvorno: `20261201T122148Z-templates_compare-6f2f28`, commit `b70b2fe`, čisto stablo.
  [Sažetak](summary.json) i izvorna slika ostaju sačuvani. Pokrenuto je u Pythonu 3.13.18
  i NumPyju 2.5.3, izvan projektnog zaključanog okruženja.
- Reprodukcija: `20261201T180744Z-templates_compare-a4634b`, commit `9324916`, čisto
  stablo pri početku, Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1, jedna dretva
  OPENBLAS/OMP/MKL. U trenutku pripreme ove dopune još računa; završetak i usporedba
  brojki bit će zabilježeni prije konačnog izvještaja.

Numerički izvori između commitova b70b2fe i 9324916 jednaki su; provjeren je git diff
za pokretač, CV i module NMF-a, predložaka, transkripcije, spektrograma i vrednovanja.
Manifest ima MD5 `201aab8145f7e5937da4ad1b4c1e77a3`, a ključ sadržaja ulaza
`a3b5fcb5585f` jednak je izvornom pokretanju. Stari sažetak ne zamjenjuje se prešutno.

## Pokretanje i objava

```bash
uv sync --locked
uv run python -m gitara.data download
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run python -m experiments.templates_compare
uv run python -m experiments.templates_compare --publish results/runs/<id> --out results/templates_compare/reproduced
```

Zadani ulaz jest data/raw/, jednak naredbi za preuzimanje. Objava kopira comparison.json,
sliku navedenu u zapisu i summary.json. comparison.json sadrži F1 svake snimke za
odabranu i fiksnu postavku, odabrane hiperparametre i rubove mreže, uparene razlike i
harmonijsku mjeru po tonu. Veliki templates.npz ostaje lokalni artefakt pokretanja.
Objava odbija nezavršeno/nečisto pokretanje ili nedostajuće dokaze. Lokalni zapisi
pokretanja ostaju netaknuti; objavljeni argumenti putanja zamjenjuju se prenosivim oznakama.

## Tumačenje i ograničenja

Odabrani F1 dobiven je izborom postavke na istih 60 snimki na kojima se potom prikazuje,
pa je optimističan. Fiksna postavka je theta=0,1, delta=0,2, dmin=0,03 s. Nijedna mjera
ovdje nije procjena vanjskog testnog F1. Podaci se učitavaju jednom za obje podjele;
gitarist izostavljen iz jedne podjele može sudjelovati u učenju druge. Izbor postupka
za glavni eksperiment ostaje odluka Z2.

Harmonijsko obogaćenje omjer je udjela zbroja amplituda predloška u prozorima harmonika
i udjela binova u tim prozorima. To nije fizikalna energija signala. Pomaknuti češalj
za šest polutonova opisna je kontrola, bez formalnog testa značajnosti.

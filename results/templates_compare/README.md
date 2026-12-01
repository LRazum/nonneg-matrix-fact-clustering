# C3: razvojna usporedba predložaka

Podaci su GuitarSet 1.1.0; izvor, autori, licenca CC BY 4.0 i priprema navedeni su u
[opisu podataka](../../data/README.md).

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
  OPENBLAS/OMP/MKL. Završilo je uspješno: svih 16 učenja i 960 rješavanja aktivacija.
  Vrijeme od početka zapisa nakon učitavanja do završetka iznosi 85,4 min;
  uključuje učenje, aktivacije, izbor hiperparametara i crtanje, ne uključuje učitavanje.
  To je mjerenje na jednom računalu u redovnoj uporabi, ne izolirani benchmark.

Numerički izvori između commitova b70b2fe i 9324916 jednaki su; provjeren je git diff
za pokretač, CV i module NMF-a, predložaka, transkripcije, spektrograma i vrednovanja.
Manifest ima MD5 `201aab8145f7e5937da4ad1b4c1e77a3`, a ključ sadržaja ulaza
`a3b5fcb5585f` jednak je izvornom pokretanju. Stari sažetak ne zamjenjuje se prešutno.

## Pokretanje i objava

```bash
uv sync --locked
uv run python -m gitara.data download
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run python -u -m experiments.templates_compare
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

## Ishod reprodukcije i provjera brojki

Objavljeni su [novi sažetak](reproduced/summary.json),
[rezultati po snimci i tonu](reproduced/comparison.json) i
[neovisna provjera](reproduced/reproduction_check.json).
Izvorna evidencija iz Pythona 3.13 ostaje u ovoj mapi; novi rezultat je u podmapi reproduced/.

Provjereno je svih **24** agregiranih razlika F1 (dvije podjele, dva cilja, tri sjemena,
odabrana i fiksna postavka). Najveća apsolutna razlika prema izvornom sažetku iznosi
**0**; apsolutna tolerancija provjere je 1e-12.
Ishod provjere svih razlika F1 i harmonijskih sažetaka unutar te tolerancije:
**prolazi**.
Uspješna reprodukcija ne mijenja razvojna ograničenja niti potvrđuje konačni vanjski F1.

Slika harmonika iz reprodukcije vizualno prikazuje iste krivulje kao izvorna; PNG prikazi
dviju slika ipak se razlikuju po pikselima zbog drugog sustavnog fonta i rasporeda oznaka.
Izvorna datoteka predložaka (templates.npz) nije sačuvana, pa predlošci nisu uspoređeni element po element;
podudaranje se temelji na F1 nizovima i harmonijskim sažecima.

Srednje razlike i udjeli pozitivnih razlika ponovno su izračunati iz uparenih nizova od
60 vrijednosti po snimkama i slažu se sa svim zapisanim agregatima unutar 1e-12.
Svi nizovi imaju očekivanu duljinu, a svi F1 su konačni i unutar [0, 1]. Redoslijed ID-eva
snimki u neovisnoj provjeri rekonstruiran je iz manifesta i sortiranog učitavača;
nije naknadno dodan u izvorni zapis pokretanja niti su promijenjeni izvorni nizovi.

Tablica za unaprijed odabrano sjeme 0 (razlika maskirani minus prosječni postupak):

| Cilj | Podjela | Odabrano | Fiksno | Pozitivne, odabrano | Pozitivne, fiksno |
|---|---|---|---|---|---|
| kl | (0, 1) | +0.009725611 | +0.025825571 | 50.0 % | 88.3 % |
| frobenius | (0, 1) | +0.019954841 | -0.021692052 | 68.3 % | 35.0 % |
| kl | (2, 3) | +0.010321106 | +0.021999600 | 60.0 % | 85.0 % |
| frobenius | (2, 3) | +0.029444006 | -0.009646776 | 65.0 % | 40.0 % |

Detalji svih triju sjemena su objavljeni; tablica ne predstavlja izbor najboljeg sjemena.
Pokretač ne bilježi broj iteracija i razlog zaustavljanja svake pojedine transkripcije,
pa status ok nije tvrdnja o stacionarnosti ili dosegnutom optimumu. Te postavke i
stvarne razloge zaustavljanja treba zasebno sačuvati u završnom C5 protokolu.

### Neovisni preračun iz objavljenih datoteka

Pokrenuti iz korijena repozitorija; koristi samo standardnu Python biblioteku:

```bash
python3 - <<'PY'
import json
from pathlib import Path
base = Path("results/templates_compare")
old = json.loads((base / "summary.json").read_text())["results"]["summary"]["masked_minus_average"]
new = json.loads((base / "reproduced/summary.json").read_text())["results"]["summary"]["masked_minus_average"]
raw = json.loads((base / "reproduced/comparison.json").read_text())
deltas = [abs(old[k][seed][score] - new[k][seed][score])
          for k in old for seed in old[k] for score in ("selected", "fixed")]
assert len(deltas) == 24
for fold in raw["folds"]:
    for body in fold["objectives"].values():
        average = body["runs"]["average"]
        for name, row in body["runs"].items():
            if name == "average":
                continue
            for label, field in (("selected", "f1_selected"), ("fixed", "f1_fixed")):
                d = [a-b for a, b in zip(row[field], average[field], strict=True)]
                stored = body["masked_minus_average"][name][label]
                assert len(d) == fold["n_inner"]
                assert abs(sum(d)/len(d) - stored["mean"]) < 1e-12
                assert abs(sum(x > 0 for x in d)/len(d) - stored["first_larger"]) < 1e-12
print("Provjerene 24 razlike F1 i svi agregati po snimci; najveća razlika:", max(deltas))
PY
```

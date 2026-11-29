# A4: provjera podataka prije modela

Mjerenja na svih 360 snimki GuitarSeta, bez ikakve izmjene podataka: razina zvuka, poravnanje
anotacija s mikrofonom, comp i solo, raspon tonova i savijanje žica te repertoar. Opis metode i
odluke su u [metodologiji](../../docs/plan/METHODOLOGY.md), odjeljak 4.3.

Datoteke se rade naredbama:

```bash
uv run python -m experiments.data_checks
uv run python -m experiments.data_checks --publish results/runs/<id>
```

Prva naredba piše zapis pokretanja u `results/runs/<id>/` (izvan Gita), a druga kopira završeno
pokretanje commitanog koda u ovu mapu, bez lokalnih apsolutnih putanja:

- `results/data_checks/summary.json`: zapis pokretanja (konfiguracija, okruženje, MD5 manifesta podataka) i sažetak
  svih mjerenja;
- `results/data_checks/tracks.csv`: jedan redak po snimci.

**Stanje:** objavljeno pokretanje `20261129T123344Z-data_checks-f8f368` (commit `43f275f`,
čisto radno stablo, Python 3.12). Sažetak i prijedlozi su u metodologiji, odjeljak 4.3.

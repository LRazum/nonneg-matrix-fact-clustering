# A4: provjera podataka prije modela

Mjerenja na svih 360 snimki GuitarSeta 1.1.0 (Q. Xi, R. M. Bittner, J. Pauwels, X. Ye i J. P. Bello,
*GuitarSet: A Dataset for Guitar Transcription*, ISMIR 2018; podaci: Zenodo,
[doi:10.5281/zenodo.3371780](https://doi.org/10.5281/zenodo.3371780), licenca CC BY 4.0), bez
ikakve izmjene podataka: razina zvuka, poravnanje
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

**Stanje:** objavljeno pokretanje `20261129T193424Z-data_checks-9835d4` (commit `7dd918f`,
čisto radno stablo, Python 3.12). Sažetak, pravila odluke i prijedlozi su u metodologiji,
odjeljak 4.3.

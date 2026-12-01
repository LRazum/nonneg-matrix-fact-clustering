# A6: osjetljivost na parametre STFT-a

Datoteka `results/stft_sensitivity/summary.json` potječe iz pokretanja `20261201T194758Z-stft_sensitivity-9f1087`
(commit `51d01b3`, čisto radno stablo, jedna dretva linearne algebre). Napravljena je
naredbama:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run python -m experiments.stft_sensitivity --root <mapa GuitarSeta>
uv run python -m experiments.stft_sensitivity --publish results/runs/20261201T194758Z-stft_sensitivity-9f1087
```

`results/stft_sensitivity/summary.json` je zapis pokretanja bez lokalnih putanja: konfiguracija (snimke za učenje i
validaciju, mreža hiperparametara, postavke `CVConfig`), okruženje, MD5 manifesta podataka i,
za svaku postavku $(N, L)$ i metodu, odabrane $(\theta,\delta,d_{\min})$, srednji i zbrojeni
$F_1$, $F_1$ po snimci i vremena. Testni gitarist 5 nije učitan.

Odabrani $F_1$ je najbolji $F_1$ na validacijskom gitaristu 4, pa služi samo za usporedbu
postavki, a ne kao rezultat testa. Tablica, tumačenje, ograničenja i prijedlog za Z2 nalaze se u
[metodologiji](../../docs/plan/METHODOLOGY.md), odjeljak 4.4.

# B6: stabilnost predložaka na cijelim foldovima (iz C5)

Kosinusna sličnost istog tona između naučenih predložaka $W$ glavnog eksperimenta C5: KL i
Frobenius, 6 vanjskih foldova (svaki uči na 5 gitarista, 298–300 snimki), sjemena 0, 1 i 2,
ukupno 36 matrica. Maska fiksira koji stupac pripada kojem tonu, pa nema sparivanja ni
permutacije. Ništa nije ponovno naučeno: sve matrice su pročitane iz predmemorije C5.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run python -m experiments.full_validation stability --root data/raw
```

Pokretanje `20261202T153154Z-full-stability-947689`, commit `65b528d`, čisto radno stablo.
Predlošci potječu iz pokretanja C5 navedenih u [results/c5](../c5/README.md); iste matrice su
u mapi templates tog direktorija.

- `results/b6/stability.json`: za svaki cilj srednja i najmanja sličnost po tonu kroz sjemena
  (za svaki fold) i kroz foldove (za svako sjeme).
- `results/b6/stability.png`: srednja sličnost kroz sjemena (medijan po foldovima) i kroz
  foldove (sjeme 0), po MIDI visini.
- `results/b6/run.json`: zapis pokretanja bez lokalnih putanja.

## Rezultati

**Kroz sjemena** (isti fold): srednja sličnost je 1,000 za sve tonove; najmanja sličnost
bilo kojeg para sjemena je 0,999 (KL) i 0,997 (Frobenius). Učenje s maskom ovdje praktički ne
ovisi o slučajnoj inicijalizaciji. Za usporedbu: bez maske srednja sparena sličnost iznosi
0,80–0,90 (`20261127T142405Z-stability-0153e3`).

**Kroz foldove** (isto sjeme): medijan srednje sličnosti po tonu je 0,998 (KL) i 0,996
(Frobenius). Najniže su vrijednosti kod najviših sviranih tonova i najnižih tonova; brojke su
jednake za sva tri sjemena do na 0,003:

| MIDI | KL srednja / najmanja | Frobenius srednja / najmanja | Note u GuitarSetu (gitaristi 0–5) |
|---|---|---|---|
| 80 | 0,934 / 0,724 | 0,887 / 0,585 | 12 (4, 7, 0, 1, 0, 0) |
| 79 | 0,949 / 0,810 | 0,922 / 0,720 | 11 (6, 0, 0, 1, 1, 3) |
| 78 | 0,967 / 0,877 | 0,954 / 0,809 | 29 (17, 6, 0, 5, 0, 1) |
| 75 | 0,983 / 0,943 | 0,968 / 0,876 | 196 (39, 57, 0, 51, 14, 35) |
| 41 | 0,988 / 0,957 | 0,968 / 0,893 | 516 (73, 108, 176, 43, 83, 33) |

Medijan broja nota po tonu u rasponu 40–80 je 1462 (358 snimki, MIDI visina zaokružena na
cijeli broj). Kod tonova 78–80 većinu nota svira jedan ili dva gitarista, pa izostavljanje
tog gitarista ostavlja predložak naučen iz nekoliko nota. Tonovi 81–88 nemaju vrijednost:
ton 81 ima jednu notu (gitarist 0), a 82–88 nijednu, pa u barem jednom foldu nisu aktivni i
njihov stupac ostaje nula (ADR-0007: ostaju na svojim indeksima).

Frobenius je na izbor gitarista osjetljiviji od KL-a kod svih navedenih tonova. Veza s
njegovim nižim $F_1$ u C5 ovim pokretanjem nije provjerena.

## Ograničenja

Sličnost predložaka nije mjera kvalitete transkripcije. Svi foldovi dijele 4 od 5 gitarista
za učenje, pa visoka sličnost kroz foldove djelomično slijedi iz preklapanja skupova za
učenje. Sva su učenja stala na relativnom padu $10^{-4}$, što ne znači blizinu stacionarne
točke (B6, `20261127T143014Z-stability-bc26ec`).

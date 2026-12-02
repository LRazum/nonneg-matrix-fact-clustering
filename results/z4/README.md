# Z4: neovisna reprodukcija C5

Izvor: `experiments/z4_compare.py`. Reprodukcija je pokrenuta u čistom klonu, uz praznu predmemoriju i zaključane ovisnosti, i uspoređena sa zapisima u results/c5. Sve se uči ispočetka; ništa se ne čita iz izvorne predmemorije. Zapisi reprodukcije (okruženje, git revizija, rezultati po snimci) su u mapi runs uz ovu datoteku, bez lokalnih putanja.

| Sjeme | Reprodukcija | Izvorno | Metoda | Isti parametri | Snimke s različitim brojem nota | Najveća razlika mikro-$F_1$ | $W$: najveća razlika, bitovno isti foldovi |
|---|---|---|---|---|---|---|---|
| 0 | `20261202T162259Z-full-z3-c1df23` | `20261202T113443Z-full-z3-4fd913` | kl | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |
| 0 | `20261202T162259Z-full-z3-c1df23` | `20261202T113443Z-full-z3-4fd913` | frobenius | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |
| 0 | `20261202T162259Z-full-z3-c1df23` | `20261202T113443Z-full-z3-4fd913` | peaks | da | 0 | 0.00e+00 | — |
| 1 | `20261202T162330Z-full-z3-353f09` | `20261202T122720Z-full-z3-c46bb4` | kl | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |
| 1 | `20261202T162330Z-full-z3-353f09` | `20261202T122720Z-full-z3-c46bb4` | frobenius | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |
| 2 | `20261202T162330Z-full-z3-8b4932` | `20261202T124921Z-full-z3-506dcc` | kl | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |
| 2 | `20261202T162330Z-full-z3-8b4932` | `20261202T124921Z-full-z3-506dcc` | frobenius | da | 0 | 0.00e+00 | 0.00e+00, 6/6 |

Okruženje reprodukcije (commit, necommitirane promjene, Python, NumPy): `222c775`, ne, 3.12.3, 2.5.4.

Ograničenje: reprodukcija je izvedena na istom računalu i s istim BLAS-om kao izvorni C5, pa bitovna jednakost ne dokazuje istu jednakost na drugom procesoru ili BLAS-u.

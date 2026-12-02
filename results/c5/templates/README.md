# Naučeni predlošci W iz C5

Matrice $W$ ($511\times50$: 49 tonova i pozadina) iz vanjskih foldova C5 za B6 (#28), po jedna
za svaki cilj (KL, Frobenius), vanjski fold $g$ (izostavljeni gitarist) i sjeme. Format je
format izvoza iz export_templates iz PR-a #74. templates.npz sadrži matrice
s nazivima `<cilj>_fold<g>_seed<s>`. manifest.json za svaku matricu bilježi postavke učenja,
otisak predmemorije, dijagnostiku zaustavljanja i SHA-256.

| Mapa | Pokretanje | Matrice |
|---|---|---|
| seed0 | `20261202T113443Z-full-z3-4fd913` | 12 |
| seed1 | `20261202T122720Z-full-z3-c46bb4` | 12 |
| seed2 | `20261202T124921Z-full-z3-506dcc` | 12 |

Matrice su izvezene iz lokalne predmemorije pokretanja; ništa nije ponovno učeno. Podaci su
izvedeni iz GuitarSeta 1.1.0 (CC BY 4.0, data/README.md).

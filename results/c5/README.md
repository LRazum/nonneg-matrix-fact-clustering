# C5: rezultati unakrsne provjere s izostavljenim gitaristom

Izvor: `experiments/c5_analysis.py` nad zapisima pokretanja navedenima uz svaku tablicu. Glavna mjera je mikro-$F_1$ po testnom gitaristu (ADR-0007). Statistika je opisna; sjemena se prikazuju zasebno i ne biraju se.

## Sjeme 0 — pokretanje `20261202T113443Z-full-z3-4fd913`

| Metoda | g=0 | g=1 | g=2 | g=3 | g=4 | g=5 | prosjek | raspon | st. dev. |
|---|---|---|---|---|---|---|---|---|---|
| kl | 0,704 | 0,743 | 0,656 | 0,758 | 0,693 | 0,768 | 0,720 | 0,656–0,768 | 0,043 |
| frobenius | 0,583 | 0,691 | 0,570 | 0,671 | 0,612 | 0,679 | 0,634 | 0,570–0,691 | 0,053 |
| peaks | 0,368 | 0,433 | 0,356 | 0,436 | 0,382 | 0,411 | 0,397 | 0,356–0,436 | 0,034 |

Sporedno, srednji $F_1$ po snimci:

| Metoda | comp | solo |
|---|---|---|
| kl | 0,693 | 0,835 |
| frobenius | 0,597 | 0,760 |
| peaks | 0,364 | 0,505 |

Uparene razlike mikro-$F_1$ po gitaristu:

| Usporedba | prosjek | raspon | +/−/0 | p (predznak) | p (Holm) | bootstrap 95 % (gitaristi) | snimke +/− |
|---|---|---|---|---|---|---|---|
| kl-frobenius | 0,086 | 0,051–0,121 | 6/0/0 | 0,03125 | 0,0625 | [0,069, 0,104] | 333/25 od 358 |
| kl-peaks | 0,323 | 0,301–0,357 | 6/0/0 | 0,03125 | 0,0625 | [0,309, 0,338] | 358/0 od 358 |

Neriješeni rubovi mreže: nema.

## Sjeme 1 — pokretanje `20261202T122720Z-full-z3-c46bb4`

| Metoda | g=0 | g=1 | g=2 | g=3 | g=4 | g=5 | prosjek | raspon | st. dev. |
|---|---|---|---|---|---|---|---|---|---|
| kl | 0,704 | 0,743 | 0,656 | 0,758 | 0,693 | 0,768 | 0,720 | 0,656–0,768 | 0,043 |
| frobenius | 0,585 | 0,692 | 0,570 | 0,672 | 0,613 | 0,681 | 0,635 | 0,570–0,692 | 0,053 |

Sporedno, srednji $F_1$ po snimci:

| Metoda | comp | solo |
|---|---|---|
| kl | 0,694 | 0,835 |
| frobenius | 0,599 | 0,760 |

Uparene razlike mikro-$F_1$ po gitaristu:

| Usporedba | prosjek | raspon | +/−/0 | p (predznak) | p (Holm) | bootstrap 95 % (gitaristi) | snimke +/− |
|---|---|---|---|---|---|---|---|
| kl-frobenius | 0,085 | 0,051–0,118 | 6/0/0 | 0,03125 | — | [0,069, 0,102] | 332/26 od 358 |

Neriješeni rubovi mreže: nema.

## Sjeme 2 — pokretanje `20261202T124921Z-full-z3-506dcc`

| Metoda | g=0 | g=1 | g=2 | g=3 | g=4 | g=5 | prosjek | raspon | st. dev. |
|---|---|---|---|---|---|---|---|---|---|
| kl | 0,704 | 0,743 | 0,657 | 0,758 | 0,693 | 0,768 | 0,720 | 0,657–0,768 | 0,043 |
| frobenius | 0,585 | 0,692 | 0,570 | 0,671 | 0,613 | 0,680 | 0,635 | 0,570–0,692 | 0,053 |

Sporedno, srednji $F_1$ po snimci:

| Metoda | comp | solo |
|---|---|---|
| kl | 0,694 | 0,835 |
| frobenius | 0,598 | 0,760 |

Uparene razlike mikro-$F_1$ po gitaristu:

| Usporedba | prosjek | raspon | +/−/0 | p (predznak) | p (Holm) | bootstrap 95 % (gitaristi) | snimke +/− |
|---|---|---|---|---|---|---|---|
| kl-frobenius | 0,085 | 0,051–0,119 | 6/0/0 | 0,03125 | — | [0,069, 0,102] | 331/27 od 358 |

Neriješeni rubovi mreže: nema.

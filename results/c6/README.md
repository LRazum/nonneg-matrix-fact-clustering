# C6: analiza pogrešaka

Izvor: `experiments/c6_errors.py` nad bilješkama C5 (zapis pokretanja `20261202T171005Z-c6_errors-494ae5`). Definicije razreda su u docstringu skripte.

## Sjeme 0 — bilješke iz pokretanja `20261202T113443Z-full-z3-4fd913`

### kl: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 4640 (37,4 %) | 785 (23,9 %) |
| isti ton, vremenski pomak ili udvostručenje | 246 (2,0 %) | 139 (4,2 %) |
| oktava | 3953 (31,8 %) | 1258 (38,4 %) |
| susjedni poluton | 758 (6,1 %) | 324 (9,9 %) |
| drugi ton uz preklapanje | 2772 (22,3 %) | 710 (21,6 %) |
| izolirana (bez reference u blizini) | 48 (0,4 %) | 64 (2,0 %) |
| ukupno | 12417 | 3280 |

### kl: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 1836 / 6158 | 70,2 % | 1932 / 13065 | 85,2 % |
| 2 | 2769 / 9268 | 70,1 % | 596 / 3308 | 82,0 % |
| 3 | 3816 / 11382 | 66,5 % | 80 / 415 | 80,7 % |
| 4+ | 7340 / 18493 | 60,3 % | 8 / 73 | 89,0 % |

### kl: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 1644 / 4278 | 61,6 % | 83 / 294 | 71,8 % |
| 1 | 2729 / 7812 | 65,1 % | 215 / 1207 | 82,2 % |
| 2 | 3301 / 10477 | 68,5 % | 528 / 3509 | 85,0 % |
| 3 | 3392 / 10009 | 66,1 % | 838 / 5263 | 84,1 % |
| 4 | 3253 / 8690 | 62,6 % | 609 / 4090 | 85,1 % |
| 5 | 1442 / 4035 | 64,3 % | 343 / 2498 | 86,3 % |

### kl: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 2203 / 5670 | 61,1 % | 133 / 473 | 71,9 % |
| 48-55 | 4102 / 12527 | 67,3 % | 366 / 2236 | 83,6 % |
| 56-63 | 5979 / 17330 | 65,5 % | 1024 / 6644 | 84,6 % |
| 64-71 | 3207 / 8869 | 63,8 % | 869 / 6065 | 85,7 % |
| 72-88 | 270 / 905 | 70,2 % | 224 / 1443 | 84,5 % |

### frobenius: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 3418 (34,0 %) | 568 (13,5 %) |
| isti ton, vremenski pomak ili udvostručenje | 181 (1,8 %) | 54 (1,3 %) |
| oktava | 3973 (39,5 %) | 1910 (45,6 %) |
| susjedni poluton | 844 (8,4 %) | 318 (7,6 %) |
| drugi ton uz preklapanje | 1640 (16,3 %) | 1305 (31,1 %) |
| izolirana (bez reference u blizini) | 9 (0,1 %) | 37 (0,9 %) |
| ukupno | 10065 | 4192 |

### frobenius: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 2687 / 6158 | 56,4 % | 3081 / 13065 | 76,4 % |
| 2 | 4070 / 9268 | 56,1 % | 908 / 3308 | 72,6 % |
| 3 | 5410 / 11382 | 52,5 % | 142 / 415 | 65,8 % |
| 4+ | 10417 / 18493 | 43,7 % | 16 / 73 | 78,1 % |

### frobenius: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 2519 / 4278 | 41,1 % | 134 / 294 | 54,4 % |
| 1 | 3800 / 7812 | 51,4 % | 362 / 1207 | 70,0 % |
| 2 | 4784 / 10477 | 54,3 % | 833 / 3509 | 76,3 % |
| 3 | 4818 / 10009 | 51,9 % | 1318 / 5263 | 75,0 % |
| 4 | 4494 / 8690 | 48,3 % | 949 / 4090 | 76,8 % |
| 5 | 2169 / 4035 | 46,2 % | 551 / 2498 | 77,9 % |

### frobenius: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 3311 / 5670 | 41,6 % | 235 / 473 | 50,3 % |
| 48-55 | 5888 / 12527 | 53,0 % | 583 / 2236 | 73,9 % |
| 56-63 | 8464 / 17330 | 51,2 % | 1653 / 6644 | 75,1 % |
| 64-71 | 4482 / 8869 | 49,5 % | 1321 / 6065 | 78,2 % |
| 72-88 | 439 / 905 | 51,5 % | 355 / 1443 | 75,4 % |

### peaks: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 2898 (6,4 %) | 524 (3,0 %) |
| isti ton, vremenski pomak ili udvostručenje | 472 (1,0 %) | 323 (1,8 %) |
| oktava | 9193 (20,2 %) | 4912 (28,0 %) |
| susjedni poluton | 20129 (44,3 %) | 8184 (46,6 %) |
| drugi ton uz preklapanje | 12649 (27,8 %) | 3547 (20,2 %) |
| izolirana (bez reference u blizini) | 100 (0,2 %) | 68 (0,4 %) |
| ukupno | 45441 | 17558 |

### peaks: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 3048 / 6158 | 50,5 % | 4037 / 13065 | 69,1 % |
| 2 | 4620 / 9268 | 50,2 % | 1254 / 3308 | 62,1 % |
| 3 | 6187 / 11382 | 45,6 % | 216 / 415 | 48,0 % |
| 4+ | 11736 / 18493 | 36,5 % | 32 / 73 | 56,2 % |

### peaks: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 2732 / 4278 | 36,1 % | 151 / 294 | 48,6 % |
| 1 | 4420 / 7812 | 43,4 % | 448 / 1207 | 62,9 % |
| 2 | 4666 / 10477 | 55,5 % | 805 / 3509 | 77,1 % |
| 3 | 5326 / 10009 | 46,8 % | 1569 / 5263 | 70,2 % |
| 4 | 5606 / 8690 | 35,5 % | 1396 / 4090 | 65,9 % |
| 5 | 2841 / 4035 | 29,6 % | 1170 / 2498 | 53,2 % |

### peaks: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 3505 / 5670 | 38,2 % | 247 / 473 | 47,8 % |
| 48-55 | 6319 / 12527 | 49,6 % | 698 / 2236 | 68,8 % |
| 56-63 | 9326 / 17330 | 46,2 % | 1875 / 6644 | 71,8 % |
| 64-71 | 5678 / 8869 | 36,0 % | 2017 / 6065 | 66,7 % |
| 72-88 | 763 / 905 | 15,7 % | 702 / 1443 | 51,4 % |


## Sjeme 1 — bilješke iz pokretanja `20261202T122720Z-full-z3-c46bb4`

### kl: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 4638 (37,3 %) | 785 (23,9 %) |
| isti ton, vremenski pomak ili udvostručenje | 243 (2,0 %) | 139 (4,2 %) |
| oktava | 3966 (31,9 %) | 1258 (38,3 %) |
| susjedni poluton | 760 (6,1 %) | 324 (9,9 %) |
| drugi ton uz preklapanje | 2776 (22,3 %) | 714 (21,7 %) |
| izolirana (bez reference u blizini) | 48 (0,4 %) | 64 (1,9 %) |
| ukupno | 12431 | 3284 |

### kl: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 1835 / 6158 | 70,2 % | 1932 / 13065 | 85,2 % |
| 2 | 2767 / 9268 | 70,1 % | 596 / 3308 | 82,0 % |
| 3 | 3814 / 11382 | 66,5 % | 80 / 415 | 80,7 % |
| 4+ | 7335 / 18493 | 60,3 % | 8 / 73 | 89,0 % |

### kl: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 1642 / 4278 | 61,6 % | 83 / 294 | 71,8 % |
| 1 | 2727 / 7812 | 65,1 % | 215 / 1207 | 82,2 % |
| 2 | 3301 / 10477 | 68,5 % | 528 / 3509 | 85,0 % |
| 3 | 3388 / 10009 | 66,2 % | 838 / 5263 | 84,1 % |
| 4 | 3251 / 8690 | 62,6 % | 609 / 4090 | 85,1 % |
| 5 | 1442 / 4035 | 64,3 % | 343 / 2498 | 86,3 % |

### kl: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 2201 / 5670 | 61,2 % | 133 / 473 | 71,9 % |
| 48-55 | 4099 / 12527 | 67,3 % | 366 / 2236 | 83,6 % |
| 56-63 | 5976 / 17330 | 65,5 % | 1024 / 6644 | 84,6 % |
| 64-71 | 3205 / 8869 | 63,9 % | 869 / 6065 | 85,7 % |
| 72-88 | 270 / 905 | 70,2 % | 224 / 1443 | 84,5 % |

### frobenius: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 3424 (33,6 %) | 553 (13,1 %) |
| isti ton, vremenski pomak ili udvostručenje | 187 (1,8 %) | 55 (1,3 %) |
| oktava | 4032 (39,6 %) | 1932 (45,7 %) |
| susjedni poluton | 863 (8,5 %) | 324 (7,7 %) |
| drugi ton uz preklapanje | 1678 (16,5 %) | 1325 (31,4 %) |
| izolirana (bez reference u blizini) | 9 (0,1 %) | 37 (0,9 %) |
| ukupno | 10193 | 4226 |

### frobenius: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 2674 / 6158 | 56,6 % | 3058 / 13065 | 76,6 % |
| 2 | 4041 / 9268 | 56,4 % | 903 / 3308 | 72,7 % |
| 3 | 5377 / 11382 | 52,8 % | 141 / 415 | 66,0 % |
| 4+ | 10344 / 18493 | 44,1 % | 16 / 73 | 78,1 % |

### frobenius: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 2516 / 4278 | 41,2 % | 135 / 294 | 54,1 % |
| 1 | 3772 / 7812 | 51,7 % | 356 / 1207 | 70,5 % |
| 2 | 4752 / 10477 | 54,6 % | 829 / 3509 | 76,4 % |
| 3 | 4782 / 10009 | 52,2 % | 1305 / 5263 | 75,2 % |
| 4 | 4463 / 8690 | 48,6 % | 943 / 4090 | 76,9 % |
| 5 | 2151 / 4035 | 46,7 % | 550 / 2498 | 78,0 % |

### frobenius: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 3301 / 5670 | 41,8 % | 235 / 473 | 50,3 % |
| 48-55 | 5845 / 12527 | 53,3 % | 577 / 2236 | 74,2 % |
| 56-63 | 8406 / 17330 | 51,5 % | 1634 / 6644 | 75,4 % |
| 64-71 | 4448 / 8869 | 49,8 % | 1318 / 6065 | 78,3 % |
| 72-88 | 436 / 905 | 51,8 % | 354 / 1443 | 75,5 % |


## Sjeme 2 — bilješke iz pokretanja `20261202T124921Z-full-z3-506dcc`

### kl: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 4623 (37,2 %) | 783 (23,9 %) |
| isti ton, vremenski pomak ili udvostručenje | 246 (2,0 %) | 139 (4,2 %) |
| oktava | 3963 (31,9 %) | 1257 (38,3 %) |
| susjedni poluton | 759 (6,1 %) | 324 (9,9 %) |
| drugi ton uz preklapanje | 2774 (22,3 %) | 711 (21,7 %) |
| izolirana (bez reference u blizini) | 48 (0,4 %) | 64 (2,0 %) |
| ukupno | 12413 | 3278 |

### kl: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 1835 / 6158 | 70,2 % | 1930 / 13065 | 85,2 % |
| 2 | 2767 / 9268 | 70,1 % | 596 / 3308 | 82,0 % |
| 3 | 3816 / 11382 | 66,5 % | 80 / 415 | 80,7 % |
| 4+ | 7338 / 18493 | 60,3 % | 8 / 73 | 89,0 % |

### kl: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 1639 / 4278 | 61,7 % | 83 / 294 | 71,8 % |
| 1 | 2729 / 7812 | 65,1 % | 215 / 1207 | 82,2 % |
| 2 | 3299 / 10477 | 68,5 % | 528 / 3509 | 85,0 % |
| 3 | 3393 / 10009 | 66,1 % | 837 / 5263 | 84,1 % |
| 4 | 3254 / 8690 | 62,6 % | 608 / 4090 | 85,1 % |
| 5 | 1442 / 4035 | 64,3 % | 343 / 2498 | 86,3 % |

### kl: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 2197 / 5670 | 61,3 % | 133 / 473 | 71,9 % |
| 48-55 | 4102 / 12527 | 67,3 % | 366 / 2236 | 83,6 % |
| 56-63 | 5981 / 17330 | 65,5 % | 1023 / 6644 | 84,6 % |
| 64-71 | 3206 / 8869 | 63,9 % | 868 / 6065 | 85,7 % |
| 72-88 | 270 / 905 | 70,2 % | 224 / 1443 | 84,5 % |

### frobenius: lažno pozitivne note

| razred | comp | solo |
|---|---|---|
| ponovljeni ton (novi početak u noti koja traje) | 3390 (33,5 %) | 567 (13,4 %) |
| isti ton, vremenski pomak ili udvostručenje | 184 (1,8 %) | 55 (1,3 %) |
| oktava | 4003 (39,6 %) | 1922 (45,5 %) |
| susjedni poluton | 856 (8,5 %) | 321 (7,6 %) |
| drugi ton uz preklapanje | 1666 (16,5 %) | 1318 (31,2 %) |
| izolirana (bez reference u blizini) | 10 (0,1 %) | 37 (0,9 %) |
| ukupno | 10109 | 4220 |

### frobenius: lažno negativne note po broju istodobnih nota

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 1 | 2680 / 6158 | 56,5 % | 3068 / 13065 | 76,5 % |
| 2 | 4051 / 9268 | 56,3 % | 903 / 3308 | 72,7 % |
| 3 | 5386 / 11382 | 52,7 % | 143 / 415 | 65,5 % |
| 4+ | 10366 / 18493 | 43,9 % | 16 / 73 | 78,1 % |

### frobenius: lažno negativne note po žici (0 = niska E, 5 = visoka E)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 0 | 2531 / 4278 | 40,8 % | 135 / 294 | 54,1 % |
| 1 | 3768 / 7812 | 51,8 % | 357 / 1207 | 70,4 % |
| 2 | 4756 / 10477 | 54,6 % | 832 / 3509 | 76,3 % |
| 3 | 4794 / 10009 | 52,1 % | 1312 / 5263 | 75,1 % |
| 4 | 4473 / 8690 | 48,5 % | 944 / 4090 | 76,9 % |
| 5 | 2161 / 4035 | 46,4 % | 550 / 2498 | 78,0 % |

### frobenius: lažno negativne note po visini tona (MIDI)

| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |
|---|---|---|---|---|
| 40-47 | 3314 / 5670 | 41,6 % | 235 / 473 | 50,3 % |
| 48-55 | 5848 / 12527 | 53,3 % | 579 / 2236 | 74,1 % |
| 56-63 | 8418 / 17330 | 51,4 % | 1643 / 6644 | 75,3 % |
| 64-71 | 4465 / 8869 | 49,7 % | 1319 / 6065 | 78,3 % |
| 72-88 | 438 / 905 | 51,6 % | 354 / 1443 | 75,5 % |


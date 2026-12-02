# Zapisi pokretanja C5

Kopije zapisa iz lokalne mape pokretanja, bez datoteke s dijagnostikom cijele predmemorije
(16 MB; ostaje lokalno). Svaka mapa ima ime po identifikatoru pokretanja i sadrži:

- run.json: naredbu, okruženje (Python, paketi, dretve), git reviziju i je li radno stablo bilo
  čisto, MD5 manifesta podataka, postavke i trajanje;
- cv_results.json: odabrane hiperparametre i rezultate po snimci (TP, broj referentnih i
  procijenjenih nota, P, R, F1) za svaku metodu i vanjski fold;
- uncommitted.diff: necommitirane promjene u trenutku pokretanja;
- parallel_jobs.json: trajanje svakog paralelnog posla;
- selection.json: popis i oblik svih 358 snimki.

Sjeme 0 (20261202T113443Z-full-z3-4fd913) pokrenuto je na reviziji b97fe85 s necommitiranim
promjenama. Kod iz tih promjena numerički je jednak commitu bdbb75e; razlikuju se samo zastavice
--seed i --methods (zadane vrijednosti jednake onima korištenima) i redoslijed raspoređivanja
paralelnih poslova.

Sjeme 2 (20261202T124921Z-full-z3-506dcc, KL i Frobenius) također je pokrenuto na b97fe85 s
necommitiranim promjenama; kod u experiments, src i tests iz tih promjena identičan je commitu
bdbb75e (dodatne su samo datoteke analize, commitane u 6ea5161).

Procijenjene note svake testne snimke su u mapi notes (seed0.json.gz, seed2.json.gz), izvezene naredbom
`python -m experiments.c5_notes`; pri izvozu se TP i brojevi nota ponovno računaju i
uspoređuju s cv_results.json.

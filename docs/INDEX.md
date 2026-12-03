# Kazalo dokumentacije

Pravila: [AGENTS.md](../AGENTS.md). Uvod u projekt: [README.md](../README.md). Seminar i
prezentacija: [materijali/](../materijali/README.md),
[seminar](../materijali/seminar.pdf) i [prezentacija](../materijali/prezentacija.pdf).

## Tijek rada

- [Kazalo dokumentacije](INDEX.md): ova datoteka.
- [Protokol promjena](CHANGE_PROTOCOL.md): zadaci, pregled, usklađivanje dokumentacije i predaja rada.
- [Tijek rada i provjera](plan/PIPELINE.md): struktura repozitorija, lokalne naredbe, CI i završne provjere.
- [Pregled i nalazi](plan/AI_REVIEW.md): nalazi, pregled promjena, dnevna provjera i zajednički kontekst.

## Projekt i istraživanje

- [Projekt](plan/PROJECT.md): opseg, predaja, zajedničko razumijevanje i otvorene odluke.
- [Zadaci](plan/TASKS.md): etape, ovisnosti, stanje i dokazi dovršenosti.
- [Metodologija](plan/METHODOLOGY.md): matematička razrada, provjera implementacije i eksperimenti.
- [Literatura](research/LITERATURE.md): priloženi radovi i predloženi redoslijed učenja.
- [Podjela rada](plan/PODJELA.md): tri niti, pregled u krug, zajednička sučelja, faze i GitHub issuei.
  - [Prijedlog za Z0](plan/Z0_PRIJEDLOG.md): povijesni prijedlog prije sastanka. Trenutačni dogovor je u podjeli rada i ADR-0006.
  - [Plan A: Sara](plan/podjela/a-sara.md): od snimke do matrice i od nota do $F_1$.
  - [Plan B: Lovro](plan/podjela/b-lovro.md): od matrice do faktora.
  - [Plan C: Mislav](plan/podjela/c-mislav.md): od faktora do nota.
- [Prijedlog tema](plan/prijedlog-tema/prijedlog-tema-nmf.pdf) ([izvor](plan/prijedlog-tema/prijedlog-tema-nmf.tex)): četiri moguće teme i način rada po nitima; tim je odabrao temu 2 (ADR-0003).
- [Skripta za temu 2](research/skripta-gitara/skripta-gitara.pdf) ([izvor](research/skripta-gitara/skripta-gitara.tex)): radni nacrt matematike za prepisivanje gitare pomoću NMF-a, intuitivno pa formalno; nije pregledana.
- [Obrana u jednom danu](../output/pdf/obrana-jedan-dan.pdf) ([izvor](research/obrana-jedan-dan.tex)):
  skripta za aktivno učenje prema lokalnom stanju 2026-11-30, s rasporedom, izvodima,
  primjenom, rezultatima B5/B6, govorom i pitanjima s odgovorima. Razdvaja provedeno od
  planiranoga; nema zabilježenoga ljudskog pregleda. Izrada iz korijena: dvaput pokrenuti
  `pdflatex -interaction=nonstopmode -halt-on-error -output-directory=output/pdf docs/research/obrana-jedan-dan.tex`
  (prethodno stvoriti izlaznu mapu).
- [Obrana s naglaskom na niti B](../output/pdf/obrana-nit-b.pdf) ([izvor](research/obrana-nit-b.tex)):
  skripta za obranu prema stanju 2026-12-01. Niti A i C obrađuje intuitivno, a nit B
  detaljno: gradijente, KKT, izvod pravila, dokaz nerasta, kod te rezultate B5/B6, uz
  pitanja i govor za slajdove. Završni notni $F_1$ još nije objavljen; skripta nema
  zabilježenoga ljudskog pregleda. Izrada iz korijena: dvaput pokrenuti
  `pdflatex -interaction=nonstopmode -halt-on-error -output-directory=output/pdf docs/research/obrana-nit-b.tex`.

- [Razvojna usporedba predložaka C3](../results/templates_compare/README.md): izvorno pokretanje, reprodukcija u Pythonu 3.12 i detaljni dokazi.

## Odluke

- [Format zapisa odluka](plan/adr/README.md).
- [ADR-0001](plan/adr/0001-seminar-scope-and-shared-understanding.md): opseg i razumijevanje cijelog projekta.
- [ADR-0002](plan/adr/0002-workflow-and-reproducibility.md): suradnja, tijek rada i ponovljivost rezultata.
- [ADR-0003](plan/adr/0003-choose-guitar-transcription-with-kl-nmf.md): tema 2, prepisivanje gitare pomoću KL-NMF-a.
- [ADR-0004](plan/adr/0004-divide-work-into-end-to-end-threads.md): tri niti od matematike do rezultata i pregled u krug.
- [ADR-0005](plan/adr/0005-write-seminar-and-slides-on-overleaf.md): seminar i prezentacija na Overleafu, odvojeno od GitHuba.
- [ADR-0006](plan/adr/0006-start-with-python-312-and-simple-interfaces.md): Python 3.12, postupno dodavanje ovisnosti i sučelja među nitima.

- [ADR-0007](plan/adr/0007-propose-final-experiment-protocol.md): protokol završnog eksperimenta Z2, prihvaćen 2026-12-02; C5 počinje nakon spajanja preduvjeta.

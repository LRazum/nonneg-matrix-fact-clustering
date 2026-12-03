# Tijek rada

Struktura repozitorija, automatske provjere i put od istraživačkog pitanja do reproducibilnih
rezultata seminara. Postavljanje tijeka rada odvojeno je od numeričkog rada koji će tim
odabrati kasnije.

## Struktura repozitorija

Ovo stablo ručno održavajte usklađenim; stablo u bloku koda nije zamjena za provjerene poveznice.

```text
AGENTS.md                           jedinstveni izvor pravila repozitorija
CLAUDE.md                           @AGENTS.md
README.md                           svrha, tim, trenutačno stanje i naredbe
.gitignore
docs/
  INDEX.md                          indeks dokumentacije
  CHANGE_PROTOCOL.md                zadaci, pregled i povezana ažuriranja dokumentacije
  plan/
    PROJECT.md                      opseg, materijali za predaju i otvorene odluke
    TASKS.md                        mali zadaci i njihove ovisnosti
    METHODOLOGY.md                  matematički i eksperimentalni plan
    PIPELINE.md                     ova datoteka
    AI_REVIEW.md                    nalazi, dnevna provjera i postupak pregleda
    PODJELA.md                      tri niti, pregled u krug, sučelja, faze i issuei
    podjela/                        osobni planovi: a-sara.md, b-lovro.md, c-mislav.md
    adr/                            zapisi odluka
    prijedlog-tema/                 izvještaj s prijedlogom tema i načina rada
  research/
    LITERATURE.md                   bibliografski podaci, uloge izvora i bilješke uz čitanje
    skripta-gitara/                 radni nacrt skripte za odabranu temu 2 (LaTeX i PDF)
    obrana-jedan-dan.tex            skripta za aktivno učenje i obranu prema lokalnom stanju
    obrana-nit-b.tex                skripta za obranu s naglaskom na niti B
output/pdf/                         izrađeni PDF skripte za obranu (naredba u kazalu)
tools/
  check_docs.py
  test_check_docs.py
  daily_check.py
  test_daily_check.py
  check_before_stop.py               zajedničke završne provjere
  test_check_before_stop.py
  check_project.py                   planirano: dogovorene numeričke provjere
.github/
  CODEOWNERS                         automatski zahtjev za pregled prema rotaciji niti
  ISSUE_TEMPLATE/                    predlošci „Zadatak” i „Nalaz”
  pull_request_template.md
  workflows/
    ci.yml
    daily-check.yml
.claude/
  settings.json                      Claude Stop hook; isključeni AI potpisi u commitovima/PR-ovima
  hooks/check_before_stop.py         omotač oko zajedničke završne provjere
.codex/
  hooks.json                         konfiguracija Codex Stop hooka; povjerenje je lokalno
pyproject.toml                       projekt u Pythonu 3.12
uv.lock                              zaključane ovisnosti
src/gitara/                          paket za višekratno upotrebljiv kod
tests/                               projektni testovi
experiments/                         reproducibilne ulazne točke eksperimenata (`python -m experiments.<naziv>`)
  full_validation.py                 razvojno mjerenje cijelog folda, Z3 i stabilnost B6; matrice mapirane iz datoteka
  parallel_cv.py                     paralelno punjenje predmemorije unakrsne provjere (`z3 --jobs N`)
  c5_analysis.py                     tablice C5, uparene razlike, test predznaka i bootstrap (ADR-0007)
  c5_notes.py                        procijenjene note svake testne snimke C5 za analizu pogrešaka (C6)
  z4_compare.py                      Z4: usporedba neovisne reprodukcije s objavljenim C5
data/                                README i manifest GuitarSeta; sirove datoteke su izvan Gita
results/                             odabrane slike i sažeci pokretanja; results/runs/ je izvan Gita
materijali/                          završni PDF-ovi seminara i prezentacije (izvor na Overleafu)
  seminar.pdf                       pisani seminar
  prezentacija.pdf                  slajdovi za usmeno izlaganje
```

Planirane mape uvode se kada za njih postoji stvaran sadržaj. Tekst seminara i
prezentacije nastaje na Overleafu; završni PDF-ovi spremaju se u `materijali/`.
Provjerite integraciju s aplikacijom prije tvrdnje da je Codex završni hook aktivan.

Razvojne provjere cijelih foldova pokreću se s jednom BLAS/OMP/MKL dretvom naredbama
`python -m experiments.full_validation budget`, `python -m experiments.full_validation z3`
i `python -m experiments.full_validation stability`. Zadani ulaz je data/raw/; `--root`
može pokazati na postojeće lokalno preuzimanje. Mapirane matrice i numerička predmemorija
idu u `results/runs/_full_validation_cache/`, a svaki pokušaj ima vlastiti zapis pokretanja.
`stability` zadano samo čita već naučene predloške cijelih foldova i javlja pogrešku za
nedostajući predložak; novo učenje uključuje se izričito zastavicom `--learn-missing`.
`z3 --jobs N` (npr. `--folds 0 1 2 3 4 5 --jobs 8`) najprije s N procesa izračuna sve
predloške $W$, aktivacije $H$ i rezultate foldova koje unakrsna provjera treba. Svaki se
unos računa jednom, istim kodom i pod istim ključem predmemorije, a zatim ga uobičajeni
sekvencijalni prolaz samo čita. Paralelizam mijenja redoslijed računanja, ali ne i brojeve.
Svaki radni proces koristi jednu BLAS dretvu, a vremena poslova spremaju se u
datoteku parallel_jobs.json u mapi zapisa pokretanja. Za to je potreban `fork` (Linux ili macOS). Za C5 se `z3` pokreće sa
`--folds 0 1 2 3 4 5`, najprije sa sjemenom 0 za sve metode, a zatim `--seed 1` i `--seed 2`
uz `--methods kl frobenius` (ADR-0007). `python -m experiments.c5_analysis` iz zapisa tih
pokretanja izrađuje tablice i usporedbe u `results/c5/`; svako se sjeme prikazuje zasebno.
Izvođenja su razvojna; prihvaćanje Z2, završni C5 i ljudski prolazi imaju zasebne uvjete.

## Provjere dostupne pri postavljanju

`.github/workflows/ci.yml` pokreće se na PR-ovima, pri pushu na `main` i ručnim pokretanjem.
Jedan posao provjerava dokumentaciju i alate iz `tools/`. Posao „Numeričke provjere” postavlja
projektno okruženje i pokreće `tools/check_project.py`. Projektni testovi provjeravaju uvoz
paketa, svojstva NMF-a i njegovih gradijenata na sintetičkim podacima i zapis podrijetla u privremenom git
repozitoriju.

Pokrenite lokalno iz korijena repozitorija:

```bash
uv sync --locked
python3 tools/check_docs.py
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/check_project.py
python3 tools/check_before_stop.py
python3 tools/daily_check.py --dry-run
```

Probno pokretanje dnevne provjere čita GitHub kada je pristup dostupan i prikazuje predloženu
radnju bez objavljivanja. Nedostatak autentifikacije ili nedostupan API prijavljuje se, a ne
bilježi kao uredan rezultat. Točan opseg dnevne provjere opisan je u `docs/plan/AI_REVIEW.md`.

Verzije GitHub Actions radnji zaključane su punim SHA oznakama commitova, uz oznake verzija u
komentarima. CI dobiva samo potrebne ovlasti; preuzimanje repozitorija ne zadržava pristupne
podatke. Dnevni tijek rada treba ovlast pisanja prijava (issues) kako bi održavao svoj izvještaj.
Lokalno dodavanje tog tijeka rada ne uključuje zakazana pokretanja dok ne stigne na zadanu
granu repozitorija i dok GitHub Actions ne dopusti izvođenje.

## Numeričko okruženje u Pythonu 3.12

CI koristi `uv` 0.13.6. `uv sync --locked` postavlja projekt u Pythonu 3.12 i instalira
paket `gitara` u projektno okruženje. Jezgra NMF-a u B2 koristi NumPy.
Dodaj ovisnost uz kod koji je prvi koristi i spremi odgovarajuće izmjene u `pyproject.toml`
i `uv.lock`. Velika preuzimanja i duga izvođenja pokreću se zasebno.

Modul `gitara.data` (A1) koristi SciPy za čitanje WAV datoteka i preuzorkovanje. GuitarSet
(oko 0,7 GB) preuzima se zasebno, naredbom `uv run python -m gitara.data download`, u mapu
data/raw/ izvan Gita. Naredba provjerava MD5 arhiva i svaku raspakiranu datoteku uspoređuje s
manifestom `data/manifest.csv`. Projektni testovi ne trebaju te podatke: rade s malim
datotekama koje sami zapišu u privremenu mapu. Izvor, licenca i poznate greške skupa opisani su
u [opisu podataka](../../data/README.md).

`tools/check_project.py` prvo provjerava je li okruženje usklađeno s zaključanim ovisnostima.
Zatim u tom okruženju provjerava sintaksu u `src`, `tests` i `experiments` pomoću `compileall`
i pokreće `unittest`.
Isti pokretač koriste lokalna završna provjera i CI.

Za pokretanja s više procesa postavite `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS` i
`MKL_NUM_THREADS` na 1 prije pokretanja. `gitara.provenance` njihove vrijednosti sprema u
zapis pokretanja.

## Razvojna usporedba predložaka C3

`uv run python -m experiments.templates_compare` koristi iste podatke u data/raw/ kao
naredba za preuzimanje. [Opis usporedbe i reprodukcije](../../results/templates_compare/README.md)
navodi izvorno i novo pokretanje, ograničenja i naredbu objave. Objava uključuje detaljni
comparison.json uz sliku i sažetak; bez tog artefakta ne može se provjeriti F1 po snimci.

## Izvoz predložaka C5 za B6

Nakon završnog C5 za sjemena 0, 1 i 2, `uv run python -m experiments.export_templates --run results/runs/<id C5>`
čita naučene $W$ iz predmemorije C4 i ne uči ništa novo. Za KL i Frobenius, šest vanjskih foldova
i tri sjemena zapisuje `results/runs/<id>/templates.npz` s 36 matrica (`<cilj>_fold<g>_seed<s>`, $g$ je izostavljeni
gitarist) i `results/runs/<id>/manifest.json` s ključem podataka, postavkama učenja, otiskom postavki, zapisanom
dijagnostikom i SHA-256 svake matrice. Nedostajuća ili nevaljana matrica (nekonačna, negativna,
drukčijeg oblika) prekida izvoz uz popis svih problema; ništa se ne nadomješta. Zapisi ostaju lokalni
u `results/runs/<id>/`. Služi B6 (#28), kosinusnoj sličnosti kroz sjemena i foldove, bez drugog učenja.
Izvoz traži da je C5 pokrenut s istim postavkama učenja kao u zapisu (tolerancije 200/1e-4 prema ADR-0007).

## Završni hookovi

`tools/check_before_stop.py` lokalni je CLI. Način `--hook` daje JSON za Stop hook, a Claude
omotač poziva tu zajedničku implementaciju. `.codex/hooks.json` poziva istu provjeru preko
korijena Git repozitorija, pa klonovi i radna stabla ne ovise o Lovrinoj apsolutnoj putanji.
Codex zahtijeva i pouzdanu projektnu konfiguraciju i pregled te potvrdu povjerenja za točnu
definiciju hooka kojom ne upravlja sustav; nova ili promijenjena definicija preskače se dok
nije potvrđena kao pouzdana. Provjerite konfiguraciju i stvaran poziv prije tvrdnje o
aktivaciji u izvođenju. To su zahtjevi proizvoda opisani u
[službenim uputama za hookove](https://learn.chatgpt.com/docs/hooks), provjerenima 2026-10-15,
i odvojeni su od pravila repozitorija o ljudskom pregledu PR-a.

Konfiguracijske datoteke za oba alata postoje. Ručno pokretanje konfigurirane naredbe potvrđuje
da naredba radi, ali ne i da ju je neka aplikacija učitala. Pregledajte Codex hook naredbom
/hooks u CLI-ju, potvrdite povjerenje za namjeravanu definiciju i provjerite stvaran poziv na
svakom računalu. Nemojte zaobilaziti povjerenje ni mijenjati osobne/globalne postavke povjerenja
u sklopu ovog postavljanja repozitorija.

## Aktivacija na GitHubu

Sama prisutnost datoteka ne stvara commit, push, PR, prijavu, oznaku ni postavku repozitorija.
Lovro je naknadno, 2026-10-15, odobrio commit, push, PR i spajanje početnog tijeka rada;
jednokratna iznimka od pregleda zabilježena je u ADR-u 0002. Kad datoteke stignu na zadanu
granu, provjerite jesu li Actions/Issues uključeni, stvorite oznake nalaza opisane u
`docs/plan/AI_REVIEW.md` te pregledajte jedno CI izvođenje i probni pregled dnevne provjere
bez pisanja prije oslanjanja na dnevni izvještaj. Postavite dostupnu zaštitu grane za pravilo
ljudskog pregleda. Ne pretpostavljajte da se ograničenja GitHub paketa referentnog projekta
odnose i na ovaj repozitorij.

Stanje 2026-11-05, nakon Lovrine izričite upute da se postavi tijek rada na GitHubu:

- **Oznake:** stvorene su oznake niti (`nit:A`, `nit:B`, `nit:C`, `nit:zajedničko`) i oznake
  područja (`matematika`, `kod`, `podaci`, `eksperimenti`, `seminar`, `prezentacija`,
  `tijek-rada`, `pregled`, `prolaz`). Dodane su i preostale oznake nalaza: `source:human-review`,
  `source:tool`, `source:ci` i `severity:low`.
- **Milestonei i issuei:** stvoreni su milestonei Faza 0 do Faza 4 i issue za svaki zadatak
  iz [podjele rada](PODJELA.md).
- **Zaštita grane `main`:** promjene samo kroz PR, uz jedno odobrenje i uspješan CI posao
  „Dokumentacija i alati tijeka rada”. Administratori je mogu zaobići, pa pravilo pregleda i
  dalje prati dnevna provjera.
- **Automatski zahtjev za pregled:** `.github/CODEOWNERS` traži pregled prema rotaciji niti.
  To je zadani zahtjev, a ne obvezno odobrenje vlasnika koda.
- **Ploča GitHub Projects** nije stvorena jer token nema dopuštenje `project`.

## Tijek istraživanja i eksperimenata

1. **Razumjeti:** pročitajte glavni Gillisov rad, razradite matematičko objašnjenje i
   zabilježite pretpostavke, dimenzije i mjesta u izvoru. Prema potrebi usporedite tvrdnje o
   algoritmima s izvornim radovima.
2. **Odlučiti:** dogovorite nov konkretan problem i skup podataka, interpretaciju ulazne
   matrice, funkciju cilja, algoritam i evaluaciju. Bitne izbore zabilježite u ADR-ovima i
   `docs/plan/METHODOLOGY.md` prije izrade eksperimenata koji o njima ovise.
3. **Implementirati i provjeriti:** povežite izvod s Python implementacijom. Koristite male
   analitički razumljive primjere, invarijante i, gdje je primjereno, obrazloženu usporedbu s
   referentnom implementacijom. Testovi moraju uzeti u obzir matematičku nejedinstvenost metode.
4. **Pokrenuti:** izvodite eksperimente iz zabilježenih konfiguracija i zaključanog okruženja.
   Razlikujte neuspješna od uspješnih izvođenja; sačuvajte dovoljno podataka o podrijetlu da
   se može reproducirati ili objasniti svaki rezultat upotrijebljen u materijalima za predaju.
5. **Protumačiti:** odvojeno procijenite rekonstrukciju i stvarno pitanje primjene.
   Zabilježite osjetljivost, ograničenja i nerazjašnjena opažanja. Mala pogreška rekonstrukcije
   sama ne potvrđuje korisnost komponenti ili klastera.
6. **Napisati i predstaviti:** stvarajte slike/tablice iz označenih izvođenja, citirajte ta
   izvođenja u radnim bilješkama i uskladite tvrdnje u seminaru i slajdovima. Svaki član tima
   prolazi cijelo obrazloženje i može objasniti zaključke prije predaje.

## Najmanji skup podataka o podrijetlu za prijavljeno izvođenje

Zapis vodi `gitara.provenance`. Svako pokretanje dobiva novu mapu unutar results/runs/ (izvan
Gita) s datotekom run.json i, ako radno stablo nije čisto, datotekom `uncommitted.diff`. Diff
obuhvaća i neverzionirane datoteke koje Git ne ignorira. Mapa nastaje na početku pokretanja,
pa prekinuto pokretanje ostaje zapisano sa statusom `running`. Modul sam bilježi identifikator,
vrijeme, status, naredbu, commit i diff, okruženje, sjemena i MD5 manifesta. Izvor podataka,
pretprocesiranje, funkciju cilja, rang i ostale postavke pozivatelj navodi u konfiguraciji, a
metrike i razlog zaustavljanja u rezultatima. Zapis mora sačuvati:

- Jedinstven identifikator izvođenja, vremensku oznaku, status i korištenu naredbu/konfiguraciju.
- Commit koda i podatak o necommitiranim promjenama u radnom stablu. Sačuvajte pripadajuće
  razlike ili stanje ako rezultati ovise o necommitiranom kodu; sam hash commita tada nije
  dovoljan.
- Python okruženje i ovisnosti te bitne pojedinosti izvođenja kada se prikazuje vrijeme rada.
- Izvor podataka, verziju ili kontrolni zbroj, datum nabave/pristupa, licenciju i konfiguraciju
  pretprocesiranja; označite generirane matrice ili podjele upotrijebljene pri izvođenju.
- Funkciju cilja, rang, algoritam rješavanja, inicijalizaciju, sjeme ili sjemena generatora
  slučajnih brojeva, tolerancije, ograničenja iteracija i stvarni razlog zaustavljanja. Samo
  sjeme nije potpun zapis za reproducibilnost.
- Metrike, nastale artefakte, upozorenja i pogreške. Sačuvajte neovisna ponovljena izvođenja
  pri istraživanju utjecaja inicijalizacije ili drugih izvora varijabilnosti.

Identifikatori objavljenih rezultata stabilni su: ispravak stvara novo izvođenje i povezuje ga
s prethodnim. Ne prepisujte dokaze na kojima se temelji postojeća slika. Veliki artefakti ili
artefakti s ograničenim pristupom mogu biti izvan Gita, ali repozitorij mora sačuvati njihove
identifikatore i upute za dohvat. Nikad ne izmišljajte nedostajuće podatke o podrijetlu.

## Podaci i artefakti

Provjerite licenciju, privatnost i uvjete redistribucije prije commitiranja podataka.
Preuzete sirove podatke i velike izvedene artefakte zadano držite izvan Gita; umjesto njih
zabilježite postupak nabave i ponovnog stvaranja. Mali testni podaci dopušteni za
redistribuciju i odabrane slike mogu se commitirati uz obrazloženje i pregled. Ne kopirajte
radove iz osobnih lokalnih mapa u repozitorij samo da bi apsolutna poveznica radila. Indeks
literature bilježi prenosive bibliografske podatke.

Postavljanje ne uključuje postavljanje aplikacije u produkciju, uslugu na poslužitelju ni
vanjsku predaju. Predaja i javna objava zahtijevaju izričitu korisnikovu uputu za konkretnu
radnju.

## Prijedlog završnog eksperimenta

[ADR-0007](adr/0007-propose-final-experiment-protocol.md) sadrži protokol Z2, prihvaćen
2026-12-02, i popis preduvjeta prije C5. Odvojene postavke učenja i transkripcije te
normalizacija snimki na ovoj grani još nisu uvedene u C4 (uvodi ih #72); zapis nije nova
izvršiva konfiguracija.

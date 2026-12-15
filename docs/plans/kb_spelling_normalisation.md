# kb: spelling normalisation and synonymy — plan (2026-12-15)

Goal: a query in today's spelling, or in another period's spelling, finds the
passage whatever spelling the source used. This applies to Danish, German,
Middle Low German, Latin and Swedish. Starting point: the set C misses that
remain after `--xl` (`8870874`) are all lexical, not semantic: «copperghelt»,
«Dähnischen Cronen-Fuß», «Smaa-Myndt», «ℳ gheweghen», «wågen mark». Embeddings
were weighed and deferred, see README §«Cross-language search».

## Four layers — each problem goes to exactly one

| Layer | What it handles | Where | Applies |
|---|---|---|---|
| **N1 orthographic fold** | spellings of ONE word of one language: C/K, ck/k, ntz/nz, ß/ss, th/t, v/u, æ/e, double letters | `variants.yml` (regex, symmetric) | text + query; needs `kb.py build` |
| **N2 symbols and abbreviations** | ℳ = mark, ß = Schilling, Rthlr / Rdlr / Rbthlr, ʒ, ⅌ | `kb.py` normaliser (symbols); `terms.yml` (abbreviations as forms) | symbols at index time, abbreviations at query time |
| **N3 compounds** | «Smaa-Myndt» / «småmønt», «Cronen-Fuß» / «Kronenfuß», «golt gulden» / «Goldgulden» | `compound_splits`, extended from query words to every `terms.yml` form | query time |
| **S synonymy** | different words or languages: Kupfergeld / kobberpenge / copperghelt | `terms.yml` + `--xl` | query time |

Rule for the boundary: if the two spellings would be the SAME word to a reader
of that language and period, it is N1; otherwise S. N1 rules are global: the
normaliser does not know a passage's language, and the query never does. So
every N1 rule is checked against collisions in ALL languages (Latin «cum»,
Danish «sted» and German «Stadt» live in one vocabulary).

Not foldable, and left alone: Fraktur OCR «ſ» read as «f» («fein» / «sein»,
«fich» / «sich», both forms are real words, 3 046 / 8 626 passages), and
OCR damage that differs from word to word.

## Steps

1. **Inventory of the lists we already have.** CLAUDE.md §2 tier-3 table
   (Müntz/Münz, biß/bis, Marck/Mark, Cöllnische/Kölnische, Thaler/Taler,
   Courant/Kurant, Groß/Gross), `variants.yml` (28 rules), the
   `nominal_synonyms.py` and `mint_registry.py` folds, docs/GLOSSARY.md. One
   table: variant pair → language → already covered (by which rule) or not.

2. **A rule probe, `kb.py variants probe '<pattern>' '<replace>'`.** Read-only
   on the index vocabulary (`fts5vocab`, no rebuild): how many vocabulary terms
   the rule changes, how many pairs it MERGES (both forms present), the merged
   pairs sorted by passage count, and for each a context line from either side.
   A merge of two different words is a collision. The rule is accepted only
   when the top collisions are read and found harmless. This replaces «add the
   rule, rebuild, hope».

3. **Set D: spelling.** About 20 cases, at least 3 per language (da, de, nds,
   la, sv), each a passage already quoted in `refs_pool.yml`, queried in a
   DIFFERENT spelling of the same language (modern for an old print, or the
   reverse). Written before any new rule, like B and C. The current figures are
   recorded as the baseline.

4. **Candidate N1 rules, per language.** Each one goes through the probe
   before a rebuild. Hypotheses, not decisions:

   | Language | Candidates |
   |---|---|
   | de | c→k before a/o/u/r/l (Cron, Cöln, Courant: in part already); tz→z (Müntz, partly); ff→f («auff»); ey/ay→ei; y→i («seyn»); dt→t (done); gk/gck→k («Margk»); final -th |
   | nds | c→k word-initial (copper, Crone); gh→g («gheweghen», «penninghe»); doubled vowels oe/ee/aa as length marks; y→i («pennyng»); w/u/v («wulle»); cz/tz |
   | da | c→k (Christian/Kristian, Croneborg); q/qv→kv («qvarteer»); double consonants ff/dt («sølff», partly); w→v («wærdie»); ij→y; ou/ø |
   | la | ae→e (done, global); ti/ci before a vowel (tercio/tertio); u/v and i/j; michi/mihi, nichil/nihil (ch/h); single/double consonants (litera/littera) |
   | sv | w→v («wågen»), hw→v, fv/ff→v («silfver»), å/aa (done), ä/æ (done via ae→e) |

   Order: the rules with most merges and fewest collisions first.

5. **N2 symbols.** ℳ, ₰ (penning), ß as a word of its own (it already folds to
   «ss», 8 358 passages: check that the Schilling symbol and the letter do not
   collide), ʒ; then the abbreviation forms (Rthlr., Rdlr., Rbd., Mk., Sk., ß l.)
   into `terms.yml` concepts. Symbols need a rebuild; abbreviations do not.

6. **N3 compounds for `terms.yml` forms.** In `_fts_expr`, each single-word
   form gets the same `compound_splits` alternatives as a query word
   («smaamoent» → «smaa moent»); and a two-word form also matches its closed
   compound when that is indexed («golt gulden» ↔ «goldgulden»). Query-time
   only. Tested on the C misses.

7. **One rebuild, then measure.** All accepted N1 + N2 rules at once, `kb.py
   build`, then A / B / C / D, plain and `--xl`. Keep a rule only if no set
   loses a case it had. A rule that loses one is undone, its probe output
   recorded in `variants.yml` as a note, so it is not tried again.

8. **Record.** `variants.yml` notes (pair, language, merges, the collision
   checked), README §«Normalisation» and the measurement table, tests in
   `tests/test_kb_search.py` for every new fold and for one collision that must
   stay apart, and this plan's log below.

## Risks

- A global N1 rule merges words of other languages. The probe and set D are
  the guard; a doubtful rule stays out.
- Every N1 rule costs one rebuild (~2 min), so they are batched (step 7).
- Set C stops being blind once the term list is repaired from its misses, so
  report C before and after separately, and judge by D and B.

## Log

- 2026-12-15 — plan written.
- 2026-12-15 — step 1 done: `scripts/kb/spelling_pairs.yml` (95 pairs: CLAUDE.md
  §2 table, variants.yml notes, nominal / mint tables, and candidates per
  language), checked by `kb.py variants pairs [--open] [--lang X]`. 35 already
  fold. The open ones, grouped by the rule that would close them (each still a
  hypothesis for the step 2 probe):
  - **c→k**: Ducaten/Dukaten, copper/kopper, copperghelt (Cron- already folds);
    Christian/Kristian is a name, both forms are kept apart unless the probe says otherwise.
  - **gh→g** (nds): gheweghen, penninghe, schillinghe, ghelt.
  - **y→i, ey→ei**: seyn, bey, Sylber, pennyng, Wardeyn.
  - **w→v** (da, sv): wærdie, wågen, hwit. **qv→kv** (da): qvarteer, Qvintin.
  - **ff→f / ff→v**: auff, sølff, silff; **fv→v** (sv): silfver.
  - **iø, jø→ø** (da): Kiøbenhavn, Kjøbenhavn.
  - **h after a vowel** (de): Dähnischen.
  - **Latin**: ci/ti before a vowel (tercio, gracia), ch/h (michi, nichil),
    i/j (denarij), u/v (ciuitas), single/double consonant (litera), Holsacie/Holsatiae.
  - **not one rule**: biß/bis (ß folds to ss), Dennemarck/Dänemark, Margk,
    Ordenung, Vollnziehung, Lubesche/Lubeke, gielde/gælde, Croneborg/Kronborg,
    Smaa-Myndt/småmønt (a compound: step 6).
  - **Found while counting — a normaliser bug**: «ℳ» becomes «M» by NFKD, so the
    mark sign is indexed as the letter m (44 319 passages hold the token «m»).
    «₰» is not in the corpus at all; «ß» alone already folds to «ss» (8 358).
- 2026-12-15 — step 2 done: `kb.py variants probe '<regex>' '<replace>' [--context]
  [--min-doc N] [--top K]` applies a candidate rule to the index vocabulary
  (2.77 M terms, ~2 s, no rebuild) and lists the merge groups, frequent ones
  first, marking the pairs of spelling_pairs.yml. First run, c→k before a/o/u/r
  at a word start: 3 387 merges; wanted ones (Cancelliet, Copenhagen, copman,
  Capitel) and collisions of different words (Latin «com-» / Danish «kom»,
  English «can» / Danish «kan», the name Campen / «Kampen»). So a rule is
  judged on its listed merges against its collisions, and a narrower form
  (longer words only, or a stem list) may be needed.
- 2026-12-15 — step 3 done: `scripts/kb/eval_set_d.yml`, 23 cases (da 7, de 5,
  nds 4, la 4, sv 3), each a `refs_pool` passage queried in the same language
  but another spelling; written before any new rule (the Lund 1406 letter was
  dropped: its text is not in the index). Baseline, plain search: whole corpus
  rank 1 3, top 10 13, top 50 17; same kind top 10 14; within the work rank 1
  16, top 10 22 (only case 5, «sølvmønt … fjorten lod», outside the top 50 in
  its work). With `--xl` the same set does WORSE: within the work top 10 22 → 20,
  whole corpus top 10 13 → 10 — the expansion of every common word (mark, lod,
  halv, mønt) dilutes a same-language query. So `--xl` stays for cross-language
  searches only; spelling is the normaliser's job.
  Fixed on the way: `terms._same_word` took Swedish «guld» (gold) for an
  ending-less «Guldin» (now 5+ letters); `--xl` took 11 s on a 17-word query
  (form normalisation recomputed per n-gram: cached; the «all but one» step is
  limited to 3–8 concepts; the corpus manifest is read with the C YAML loader,
  which takes 3 s off every search).
- 2026-12-15 — step 4 done: every candidate probed on the index vocabulary
  (terms in ≥2 passages). Decisions — ACCEPT goes into the step-7 rebuild, the
  regex runs on normalised text (æ→ae, ø→oe, å→aa already applied):

  | Rule | Merges | Seen in the top merges | Decision |
  |---|---|---|---|
  | `^c(?=[aour])` → k | 3 387 | com/kom, can/kan, con/kon, cu/ku: short words of different languages | REJECT as is |
  | `^c(?=[aour]\w{4,})` → k (5+ letters) | 2 511 | Cancelliet, Copenhagen, copman, Capitel, Conrad, Commissarier, Crafft, Costen; one name pair: Campen (Geert van) / Kampen | ACCEPT |
  | `^duc` → duk | 23 | Ducaten, ducat, ducater; duce/duke (Latin/English, rare) | ACCEPT |
  | `gh` → g | 9 994 | daghe, moghen, gheven, weghen, koningh, hertoghe, penninghe (MLG, old Danish); no collision in the top 20 | ACCEPT |
  | `ey` → ei | 3 585 | bey, seyn, eyn, drey, zwey, gemeynen (German) | ACCEPT |
  | `ay` → ai | 451 | Kayser, Mayntz, crayss; May/Mai | ACCEPT |
  | `qv` → kv | 280 | qvittering, qveg, beqvem, qvinde, qvartal | ACCEPT |
  | `ff\b` → f | 1 214 | aff, breff, auff, hoff, straff, Valkendorff, Gottorff; of/off (English, few) | ACCEPT |
  | `fv` → v | 922 | hafve, gifve, blifve, ofver, brefve | ACCEPT |
  | `(?<=k)[ij](?=oe)` → '' | 475 | Kjøbenhavn, Kiøbenhavn, kjøbsted, kjøbmand, skjøde | ACCEPT |
  | `ci(?=[aeiou])` → ti | 2 546 | gracia, tercio, eciam, presencium, racione (Latin); Dacie/«datie» | ACCEPT |
  | `^(mi\|ni)ch(?=i)` → \1h | 8 | michi, nichil, nichilominus (wider form hit German nicht/mich) | ACCEPT |
  | `ij\b` → ii | 485 | iij, viij (Latin numerals); Dutch wij/bij against Danish forms | ACCEPT |
  | `^hw` → hv | 115 | hwer, hwor, hwilken, hwad → Danish hver, hvor, hvilken, hvad | ACCEPT |
  | `^hw` → v | 115 | hwor/vor, hwar/var: different Danish words | REJECT |
  | `^w` → v | 3 175 | were/vere, war/var, wen/ven, wol/vol: German w is not v | REJECT |
  | `ss\b` → s | 1 575 | das/dass, des/dess, miss/mis | REJECT (biß/bis stays open) |

  Not touched: y→i (Danish y is a vowel of its own), ie→e (German die), a
  Swedish w→v (only inside `^w`, rejected). Still open from spelling_pairs:
  wågen/vågen, wærdie/værdi, Sylber, silfver (fv: now ACCEPT), Dähnischen,
  ciuitas, Dennemarck, Ordenung, Vollnziehung, gielde/gælde.
- 2026-12-15 — step 5 done (takes effect at the step-7 rebuild; NORMALIZER_VERSION 7).
  Signs counted in the passage texts: «ℳ» 705 and «₰» 509, nearly all in our own
  dossiers (sources print them rarely or the OCR loses them); «£» 12 357 is OCR
  noise (Fogtman, Koppmann's Kämmereirechnungen — there it seems to stand for ß,
  a hypothesis, not folded); «ʒ», «℔», «℥» under 60 each, left. Done:
  - normaliser: «ℳ» → mark, «₰» → pfennig, a «ß» standing alone → schilling
    (a ß inside a word stays a letter: Fuß, Großer);
  - variants.yml, abbreviations with one reading in the corpus: Rdlr / Rdl / Rdr /
    Rthlr / Rtl / Rixd / Dlr → rigsdaler; Rbd / Rbdlr / Rbthlr → rigsbankdaler;
    Mk / Mrk → mark; Sk / Skl → skilling; Pf / Pfg → pfennig; ßl → skilling lybsk.
    Left out: «Rd» (also «Raad»), «Pfd» (Pfund);
  - a gap found on the way: «Reichsbankthaler» never met «Rigsbankdaler»
    (the taler→daler rule needs an «s» before it): rule `banktaler` → `bankdaler`.
  `kb.py variants pairs` now compares search tokens (was split strings, so «Mk.»
  ≠ «mark» for its full stop): 47 pairs fold, 56 open.
- 2026-12-15 — step 6 done: `terms.form_expr` — with `--xl` a one-word form also
  matches its split parts as a phrase («småmønt» → «smaa moent» = «Smaa-Myndt»),
  a two-word form also the closed compound when the index holds it («golt
  gulden» → «goldgylden»). The corpus count of `term add` / `term check` uses the
  same expression, so a compound form is no longer filed as `absent` because
  the corpus writes it in two words. Check: «Einfuhrverbot fremde Scheidemünze»
  `--work schou-1795` now reaches the 1671 Forbud through «småmønt». Forms filed
  `absent` before this get recounted by `term check` after the step-7 rebuild.
- 2026-12-15 — step 7 done: the 13 step-4 rules written into `variants.yml`,
  one rebuild, all sets measured before (index and code at `2c07305`, rebuilt
  into a scratch db) and after. Whole corpus rank 1 / top 10 / top 50 · same
  kind top 10 · within the work rank 1 / top 10:

  | Set | before | after |
  |---|---|---|
  | A plain | 4/16/17 · 17 · 16/22 | 4/18/19 · 19 · 17/22 |
  | A `--xl` | 3/16/17 · 17 · 13/20 | 2/18/19 · 18 · 15/22 |
  | B plain | 3/9/12 · 15 · 12/15 | 2/9/14 · 15 · 11/15 |
  | B `--xl` | 4/12/13 · 13 · 11/15 | 4/11/14 · 13 · 11/15 |
  | C plain | 0/0/0 · 0 · 1/3 | 0/0/0 · 0 · 2/4 |
  | C `--xl` | 4/7/9 · 9 · 9/14 | 3/9/13 · 11 · 12/17 |
  | D plain | 3/13/17 · 14 · 16/22 | 7/13/17 · 15 · 16/22 |
  | D `--xl` | 7/11/13 · 12 · 12/20 | 7/12/14 · 12 · 13/19 |

  Cases that went down were traced passage by passage (every passage now
  ranked above the gold, and which of its words matches only under the new
  rules): all of them are correct folds that bring MORE relevant passages in —
  «Rdlr.», «Dlr.» now count as rigsdaler (B1 sølvkrone 11 → 25 whole corpus),
  «Ducaten» as dukat (B6 `--xl` same kind 1 → 25), «Mk.» as mark (D10 2 → 6).
  No wrong merge was found, so no rule was removed. Campen / Kampen: in the
  corpus «Campen» is nearly always the town Kampen (Hanserecesse, Secher
  «Campen, Svollen och Deventer»), so the merge is right; Geert van Campen in
  Wilcke 1919 is the one name it touches.
  `term check` after the rebuild: 12 forms filed `absent` are found now (karater,
  gheandert, Kupffergeld, påskdag, Münzsteigerung, stegring, locutio*, fint
  silver, finsilver, gyldengylden, ummeschrift, Römisch Reich) and were put back
  by hand with their languages (the passages' language is the work's, not the
  word's, so it cannot be read from the index).
- 2026-12-15 — step 8, fresh check (curator's request): 15 source passages in
  none of the sets (nds, la, da, de; ß/₰, Rthlr., mrk./rdlr., Ducaten, gracia,
  michi, nichil, gheweghen, Kiøbenhafn, qvarteerne, Myntmester, eyn), each
  queried as a person would type it in modern spelling; rank before (`2c07305`)
  → after, whole corpus / within the work, plain:

  | # | Source passage (work, page, file:line) | Query | plain | `--xl` |
  |---|---|---|---|---|
  | S1 | «mark gheweghen verde halve mark Lubesch» (Hanserecesse I 7, p. 499, koppmann_1893…bd7.extract.txt:23700) | penning schroden mark gewegen verdehalve mark lubesch | 5→2 / 1→1 | 29→3 / 3→2 |
  | S2 | «michi tocius Cowsitatus Hollandie» (Lübeck UB 1, p. 130, luebeck_ub_1843_teil1.extract.txt:5172) | rex Alemanie mihi totius comitatus Hollandie dominium commiserit | 1→1 / 1→1 | 1→1 / 1→1 |
  | S3 | «WALDEMARUS , dei gracia dux Jucie» (Dipl. Flensb. 1, p. 14, sejdelin_1865…bd1.extract.txt:643) | Waldemarus dei gratia dux Jutie omnibus presens scriptum cernentibus | 25→2 / 2→1 | 25→2 / 2→1 |
  | S4 | «ad nos spectat , nichilominus» (Dipl. Flensb. 1, p. 217, …bd1.extract.txt:9536) | ducatus Slesvicensis hereditario iure nihilominus subditos domine Elizabet | 1→1 / 1→1 | 1→1 / 1→1 |
  | S5 | «Frederik dend anden krønet udi Kiøbenhafn» (Secher 1, p. 55, secher/bd1/pages/0087.txt:11) | kong Frederik den anden kronet i København af Danmarks riges råd | — / 9→8 | — / 9→8 |
  | S6 | «officererne i qvarteerne skal gotgiøris» (Secher 6, p. 444, secher/bd6/pages/0469.txt:35) | hvor mange heste officererne i kvartererne skal godtgøres | 37→38 / 2→2 | 37→38 / 2→2 |
  | S7 | «100 mrk. hvider 20 rdlr. … voris myntmester sin største flid» (Secher 4, p. 505, secher/bd4/pages/0518.txt:11–12) | af 100 mark hvider 20 rigsdaler vores møntmester sin største flid | 3→2 / 1→1 | 4→9 / 1→1 |
  | S8 | «Münz- Schreiber ſoll ein gleichmaͤßiges Gehalt von 180. Rthlr.» (Hirsch 5, p. 13, hirsch_1759…theil5.extract.txt:5434) | Münzschreiber gleichmäßiges Gehalt 180 Reichstaler Wardein | 1→1 / 1→1 | 1→1 / 1→1 |
  | S9 | «Gulden ſechs vmb eyn Kolsmarg Silbers» (Hirsch 1, p. 65, hirsch_1756…theil1.extract.txt:20440) | Münzmeister sollen der vorgeschriebenen Gulden sechs um eine Kölner Mark Silbers geben | 7→7 / 4→4 | 6→15 / 1→2 |
  | S10 | «Ungerſche, Beheimiſche Ducaten … wiſſer penninge» (Hirsch 1, p. 50, …theil1.extract.txt:18169) | ungarische böhmische Dukaten jeglichen für zwanzig weißer Pfennige | — / —→127 | —→186 / 33→19 |
  | S11 | «Item 12 ß 3 ₰ mynde fore win» (Piorr 2021, p. 252, piorr_2021….extract.txt:12668) | Rechnungsführer Königin Bier Wein Rathauskeller 12 Schilling 3 Pfennig | 1→1 / 1→1 | 1→1 / 1→1 |
  | S12 | «3098 rinske g. 18 ß 3 ₰ lub.» (Piorr 2021, p. 395, …extract.txt:20615) | 3098 rinske gylden 18 skilling 3 penning lybsk | 1→2 / 1→1 | 2→1 / 1→1 |
  | S13 | «sende en Myntmester did, som skulde slaae noget Mynt» (Norske Rigsregistranter 1, p. 420, b01/pages/0430.txt:4) | sende en møntmester did som skulle slå noget mønt der i riget | 163→163 / 2→2 | — / 5→11 |
  | S14 | «gebe er auch keinen Schlegeschatz» (NSA 1881–86, p. 68, …extract.txt:27843) | Herren keine Besoldung Schlagschatz Probationstage | 1→1 / 1→1 | 1→1 / 1→1 |
  | S15 | «ingh^n guldsmed skall brende nogh^r hande mynth» (Rigslovgivning 1397–1513, p. 84, andersen_1989….extract.txt:3712) | ingen guldsmed skal brænde nogen hånde mønt som her i riget myntet er | 1→1 / 1→1 | 48→25 / 1→1 |

  Better in 6 (S1, S3, S7 plain, S10, S12 `--xl`, S15 `--xl`), worse in 4 by a
  few places (S6, S7 `--xl`, S9 `--xl`, S13 `--xl`), the rest unchanged — 8 of 15
  are rank 1 already with a plain search. Every passage newly reaching a top 10
  was checked for the word that brought it in: all were real equivalents
  (gheweghen, michi, tocius, gracia, Jucie, nichilominus, Kjøbenhavn, Rdlr, Mk,
  Rthlr, Ducaten, ß, righet); no false merge.
  Still weak, and why (none is a rule the probe accepted):
  - S5 «Kiøbenhafn» ≠ «København» (-fn / -vn) and «krønet» ≠ «kronet»;
  - S6 «gotgiøris»: the kj/ki rule is k-only, «giø» (gjøre) is not folded;
  - S10 Early New High German forms (Ungersche, Beheimische, iglichen,
    zwentzig, wisser) — lexical, beyond spelling rules;
  - S13 «slaae» / «Rig.et» (OCR full stop inside the word);
  - «ℳ» occurs in no source passage of the corpus (only in our dossiers), so the
    sign fix could not be tested on a source.
  Candidates for a next round (each to be probed first): `(?<=g)[ij](?=oe)`,
  `fn\b` → `vn`.
- 2026-12-15 — two more rules after the fresh check (S5), probed first:
  `(?<=[aeiouy])f+n(?=(?:s|e|et|ets|ene|er)?\b)` → `vn` (Kiøbenhafn, Christianshafn,
  nafn, gifne, forskrefne, stefne, lefnet = -vn; one stray merge: German Hafner /
  Danish havner) and `\bkroen(?=(?:et|ede|ing|inge|ingen|s)\b)` → `kron` (krønet,
  krøning; the bare stem would merge German krönen with Kronen). Rebuilt and
  re-measured: S5 not found → rank 1 (whole corpus and within the work, plain and
  `--xl`); sets A–D and the other 14 fresh passages unchanged in every column.
- 2026-12-15 — the 15 fresh passages kept as set E (`scripts/kb/eval_set_e.yml`,
  `measure.py --set e`): each case carries its verbatim source line as `quote`,
  the file as `path`. Baseline (index with all rules so far, normaliser 7):
  plain — whole corpus rank 1 7, top 10 12, top 50 13; same kind top 10 12;
  within the work rank 1 11, top 10 14/15. `--xl` — 7 / 10 / 13; 12; 10 / 13.
  e05 is fitted (the -fn / krøn- rules were made for it). Every new rule is
  measured on A–E from now on.

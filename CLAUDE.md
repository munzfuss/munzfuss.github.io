# Numismatic Münzfüße Project — Claude Code Context

> **⛔ ABSOLUTE RULE — NO RUSSIAN, EVER.** Every word written to the user — reply, status line, progress note, summary, question, quoted paraphrase — is in **Ukrainian** (ти-form). Russian in any user-visible text is unacceptable, without exception (curator 2026-10-12, repeated 2026-11-02). Before sending ANY text, check it: letters ы / э / ъ / ё or words like «что», «это», «сейчас», «проверяю», «подсказка», «кавычки», «исправлю» mean the text is Russian — rewrite it in Ukrainian before it is sent. Code, commits and docs stay English; foreign quotes get a Ukrainian translation.

> **Read this file first on every session.** It contains non-negotiable principles and conventions developed over many research sessions. Supporting files: `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/CONVENTIONS.md`, `docs/GLOSSARY.md`, `docs/SOURCES.md` (per-source quirks log), `docs/PLAYBOOKS.md` (step-by-step procedures for recurrent tasks), `docs/notes/YYYY-MM-DD.md` (immutable daily reasoning archive), **`docs/research/README.md` §«Index» — every research dossier, one line each; open it before researching any standard, period or coin group (silver before 1622: start with `luebeck_standard_chronology_1226_1622.md` and `danish_standard_chronology_1396_1541.md`); a new dossier gets its row in the same commit, `tests/test_research_index.py` enforces it**, `docs/research/ordinances_register.md` (every coinage act 1480–1700 — Danish, Norwegian, ducal, Imperial — with what it sets and where its text is) + `docs/research/instruments/<yyyy>_<slug>.md` (one dossier per act: verbatim text, parameters recomputed, our data; `instruments/PLAN.md` is the dated checklist of which dossiers exist and which are queued — tick it when you add one; `instruments/FUSS_REVIEW_FINDINGS.md` accumulates, per Fuß / entity, what the dossiers found about OUR coin data — coins in `seed_unsorted` whose act is now known, coins under a Fuß whose grid is not theirs, values the source contradicts — read it before sorting `seed_unsorted` or reviewing a Fuß, and add a row there whenever a dossier turns one up) — look there before searching the web for an ordinance. **`docs/requests/README.md`** is the one register of requests to archives, museums and libraries (item, shelfmark, what it would settle, status; letters in `letters/`, sent only by the curator): when only an original or a paper copy would settle a question, add its row there in the same commit.
>
> **Rules vs procedures split.** `CLAUDE.md` carries IMMUTABLE RULES — what is forbidden, what is required, what conventions apply. `docs/PLAYBOOKS.md` carries EXECUTABLE PROCEDURES — how to actually do recurrent tasks (per-case Hede dedup merge, ucoin Composition harvest session, web-research citation cycle, Müntzfuß disambiguation, adding a Bruun specimen, adding a new location, cross-Krause-volume KM-collision handling, session lifecycle, closing a TODO, removing a coin from the render). When you find yourself asking «what's the procedure for X?», check `docs/PLAYBOOKS.md` PB-N first.
>
> **Also read `docs/TODO.md` at session start.** It tracks open audit items the user has flagged across sessions (continuous-year-range verification, etc.). Surface relevant TODO entries to the user when their current task touches on those topics, so we don't drift past them silently. Open entries are split into four priority tiers (`## Highest priority` / `## High priority` / `## Normal priority` / `## Low priority`); **Highest** is reserved for items the user explicitly marks «найвищий» — they block all other work while open and the section is empty by default. The file's own «How to use this file» section at the top documents the categorisation rules, the trigger-phrase mapping (uk → tier), status emojis (🟢 ready / 🟡 needs decision / 🔵 per-case ongoing / 🔴 paused), and effort estimates.
>
> **And read `docs/handoff.md` at session start.** Short-term session state — current focus, pending verifications awaiting user input, recently-changed surfaces, local-commit state. Distinct from `docs/TODO.md` (long-term audit items with full design context) and this file (stable conventions). Update at task / chapter boundaries; prune entries that no longer help the next session pick up cold. **Update `docs/handoff.md` at session end whenever there's something worth recording** — a changed focus, an open blocker awaiting the user, a rebuilt surface, a freshly-shipped mechanism, new local commits (user direction 2026-06-08: «записувати якщо є що писати, якщо це видається логічним»). That's almost every working session — use judgment: don't pad an entry when nothing meaningful changed, but don't skip when a real next-step / blocker / shipped change exists. See `docs/PLAYBOOKS.md` PB-8 § «Session end» step 3.
>
> **V2 entity-keyed pipeline — the production coin-data pipeline.** Plan/reference: `docs/V2_PIPELINE.md`; canonical decision journal (every architectural decision with rationale + code locations): `docs/V2_DECISIONS.md`. A 4-phase fully-automated flow keyed by **political entity** (not display location): HARVEST → SYNTHESIS → SEED (`data/v2/seed/<src>/<entity>.yml`, written natively from parser cache via `lib/v2_seed_writer.write_v2_seed`) → cross-source merge (`data/v2/seed_unified/`) → fuss/phase classification (`data/v2/final/<entity>.yml`). Display pages declare `consumes_entities: [...]` and the build assembles per-location from N entity files at render time (`_assemble_v2_location()` in `scripts/build.py`). **Curator never edits coin fields by hand** — curator input is restricted to these decision surfaces: which entities the project supports (`data/i18n/issuing_entities.yml`), cross-source merge confirmations (`data/v2/merge_decisions/` — RESHAPE), fuss/phase confirmations (`data/v2/classification_decisions/` — CLASSIFY), per-coin §9 exclusions (`data/v2/exclusions/` — REMOVE from the render; see §9 + PB-12, and note that a parser filter alone does NOT remove a coin already in the seed), and coin Notes (`data/v2/notes/<entity>.yml`, keyed by seed id — the Note column; write them with the `coin-note` skill, never on a seed or a final; V2_DECISIONS D54). In every case the preferred path is updating script rules so the case becomes auto-handled. **Which layer a change belongs to** (parser / seed builder / merge / absorb / render, and which decision file) is fixed in `docs/ARCHITECTURE.md` §«Layers — what each one is for, and where a change belongs» — read its two tables BEFORE writing any transformation or curator decision; a layer decides only its own question. Read `docs/V2_PIPELINE.md` + `docs/ARCHITECTURE.md` §«V2 entity-keyed pipeline» before touching ANY of: `_assemble_v2_location()` (`scripts/build.py`), `lib/v2_resolver.py`, `lib/v2_entity_classify.py`, `lib/seed_merge.py`, `scripts/maintenance/merge_seeds_cross_source.py`, `relink_promoted_v2.py`, or any `data/v2/{seed,seed_unified,final,merge_decisions,classification_decisions}/` file. **V1 removed 2026-06-24:** the legacy render path — `data/locations/<loc>.yml` coin yamls, the `data/seed/` seed-merge layer, `_merge_seeds_into_raw`, `seed_v2_regroup.py`, the `--include-v1` / `--v1-only` build flags — was deleted once V2 reached parity (the rendered site was byte-identical without it). The `data/locations/<loc>-references.yml` bibliography sidecars REMAIN (shared with V2).

## Mission

Build mathematically-verified, historically accurate reference artifacts documenting coinage standards (*Münzfüße*) of North German cities and territories + the Danish-Norwegian realm. Output: static HTML pages hosted on GitHub Pages, one per location, in three languages (DE/EN/UK), with a landing page linking them.

**Mission temporal scope — dual anchor by jurisdiction:**

- **German lands** (Lübeck, Hamburg, Schleswig-Holstein-as-duchies, Bremen-Verden, Oldenburg, Brunswick-Lüneburg, Lauenburg, Hesse-Kassel, Osnabrück, Holstein-Schauenburg, Lübeck-Bishopric): lower bound **1559** (Augsburger Reichsmünzordnung) / **1566** (Reichsabschied formal adoption) — start of standardised imperial coinage.
- **Denmark-Norway realm**: lower bound **1514** — **Christian II Lovkompleks** (Wilcke 1950's own term, p. 183-186 verbatim): the four-act legal package of **Møntordning af Sommeren 1514** (DK — Dienis Malmø Brev, both metals: Nobler 23½ Karat 16/Mark + Rhinsk Gylden 18 Karat 72/Mark + Skilling subdivisions, with Rigsrådets Raad og Samtykke) + **Møntordning af 3. August 1514** (Norge extension under Kalmar Union) + **Kvittering Paasketid 1515** (compliance receipt) + **Sjælland åbent Brev af 24. August 1515** (Sjælland renewal). First comprehensive Danish-Norwegian legal act covering both metals + both kingdoms. Independently corroborated by Numista's currency-taxonomy boundary «Penning (825-1513) → Gulden (1513-1572)». Christian III's 1541 Møntordning (full dossier at `docs/research/moentordning_1541.md`; primary-source captures at `docs/research/sources/wilcke_1950_christian_iii_moentreform.md` + `paus_christian_iii_1541_maal_og_vaegt.md` + `rigsarkivet_tk_160_diverse_moentsager.md`) is the THIRD major Danish-Norwegian Møntordning in this Lovkompleks lineage, not the first.

Upper bound (both jurisdictions): **1914** — end of precious-metal anchor era.

Schleswig-Holstein has dual jurisdictional status post-1864: as ducal jurisdiction under Danish-Helstaten 1813-1864 it follows the Danish track (Rigsbankdaler / Speciedaler); as Prussian province 1864-1914 it follows the German track. The location's phase periodisation reflects this dual lineage.

**Primary researcher:** Serhii (Ukrainian, expert-level numismatist). Communication in Ukrainian (ти-form). **STRICT: never write to the user in Russian** — no reply, no progress/status line, no summary (curator direction 2026-10-12, repeated 2026-11-02; see the absolute rule at the top of this file). Expects direct, precise answers — no hedging, no self-abasement. Catches analytical errors; challenges conceptual weaknesses; trust is earned through accuracy.

## Non-negotiable research principles

### 0. No invention. State only what the sources document.

> **This is a scholarly historical-numismatic study, not creative writing.** Every factual claim that lands in the rendered artefact (phase descriptions, coin notes, fuss summaries, location preambles, references) must be traceable to a named source — coin inscription, museum catalogue, auction catalogue, MGM, Numista entry, Hede / Wilcke / Schou / Lange / Sieg, danskmoent.dk page, Wikipedia article with citation, or the user's directly-stated knowledge.

**Forbidden moves:**
- Asserting **mintage figures, rarity, "sole issue", "only known specimen"** without an explicit source. Existence of a coin in a catalogue does not establish singularity. Hede c5h120 documenting a 1683 Speciedaler at 9-Fuß confirms the type and the standard — it does NOT confirm that the issue was unique, special, or one-off.
- Asserting **rulers' motivations, decrees, intent** ("Christian V ordered…", "the duchy decided…", "in response to the crisis…") unless that motivation is recorded in a primary or recognised secondary source. Otherwise: state the dated fact, not the reason.
- Adding **temporal embellishments** ("long after the standard had been superseded", "shortly before the reform", "in the twilight of the system") that go beyond bare chronology. State the year, leave interpretation to the reader.
- Inventing **historiographical labels** ("Sonderprägung", "transitional issue", "experimental coinage", "ґлюкштатське відновлення") that do not appear in literature. If a term is novel, it is the user's call to coin it — never Claude's.
  - **Narrow exception — synthesised display identifiers with explicit user approval.** When the user explicitly asks for a name/label slot (e.g. `historical_name` for a fuss whose only period-attested form is the bare numeric formula, or a similar identifier-shaped field) and an exhaustive search of period and modern sources turns up no usable term, Claude MAY *propose* a synthesised identifier or a modern analogue — never silently apply it. The procedure is mandatory in this exact order: (a) report the search results showing the absence, (b) flag the proposal as «synthesised» / «modern analogue» and explicitly invoke this exception, (c) wait for the user's explicit «yes» / «погоджую» / equivalent in the chat, (d) only then write the term into the YAML/data. The synthesised term must also carry an annotation in the data — either an inline note or a bibliography ref pointing to the search-was-exhausted record — so the reader can see it was synthesised, not period-attested. Quietly inserting any «-Fuß»-suffixed compound, «-стопа»-form, or other identifier-shaped string without going through (a)→(d) is exactly the prohibited «invention» case and remains forbidden.
- Filling **descriptive prose** to make a section "feel complete". A two-sentence factual phase description is preferable to a paragraph of plausible-sounding narrative. Empty space is honest; padding is not.
- Reasoning by analogy from one location/period to another and presenting the conclusion as established fact. Analogy is at most a hypothesis — and a hypothesis without a source has no place in the artefact.

**Required moves:**
- When you write a sentence, ask: *which source says this*? If you cannot name one, the sentence is fabrication. Either find a source or remove the sentence.
- For interpretive observations that genuinely belong (e.g. "this Δ exceeds the Schleswig 9¼-Fuß remedium"), attribute them to the build's own computation: «errechnet aus … » / «as computed from …». Don't dress computation as historical narrative.
- When a source confirms only part of a claim, write only that part. Hede c5h120 confirms a 9-Fuß Speciedaler from 1683 — write "Speciedaler 1683 (Glückstadt) nach 9-Fuß, Hede 120". Do not extend.
- When in doubt, say so explicitly in the prose: «Auflage und Anlaß sind in den vorliegenden Quellen nicht angegeben» / «mintage and circumstance are not given in the available sources». An explicit gap is more useful than a confident fiction.

This rule **subsumes and reinforces** §4 (unconfirmed-data marker), §5 (source hierarchy), and §2a (academic register). When those rules and this one say similar things, this one is the canonical statement; the others are specific applications.

**The scholarly tone is not optional decoration.** A hedged guess presented in confident prose is worse than no entry at all — it pollutes the reference and silently corrupts every researcher who later cites it.

### 0b. Hypothesis vs. fact — never collapse the two

> **This is a scholarly numismatic study, not detective fiction.** A confident-sounding explanation for an observation must be backed by data you actually opened, not by what feels plausible from context. Hypotheses are legitimate tools — but they must be labelled as hypotheses, and the next move is always to try to prove or disprove them, not to ship them as conclusions.

**The failure mode this rule guards against.** A surprising data point appears (two sources disagree, a number looks off, a value seems to defy the standard). The mind reaches for a satisfying explanation — «must be a typo», «probably an OCR error», «by analogy with X this is surely Y», «the parser likely truncated this». That explanation gets written into the rendered prose as if it were established. It feels like analysis. It is, in fact, a guess that bypassed verification.

Concrete real example from this project (caught 2026-05-10): a 2-Speciedaler 1663 row carried two competing KM numbers — Bruun's auction catalogue printed «KM-240», Numista showed «KM-241» for the same physical type. The note prose was written explaining this as «Bruun-parser typo / OCR artefact». When the underlying `scripts/cache/bruun/lots/part4.json` was opened afterwards, the `body_excerpt` plainly read «Dav-3547; KM-240; Hede-62A; Sieg-80.1; ...»: Stack's Bowers' own auction catalogue had printed «KM-240». The parser captured this faithfully. The «typo» explanation was a hypothesis dressed as a conclusion — the actual story (Bruun cataloguer cited the 1-Speciedaler's KM number on the 2-Speciedaler lot, likely an «adjacent KM» mistake on Bruun's side, or an older Krause edition) only emerged after checking the body_excerpt + cross-referencing four other sources.

**Required moves:**

- **Before writing «X is because Y», verify Y from the actual data.** If Y is in a local cache, open the cache file. If Y is on a web page, fetch the page. If Y is the output of a script, run the script (or read its source). The verification step is the work; skipping it doesn't save time, it pollutes the artefact.
- **Hedge markers are mandatory for unverified claims.** Use «hypothesis», «possibly», «I haven't verified this», «pending check against …», «припускаю», «гіпотеза». Confident phrasing — «this is …», «the cause is …», «the parser misread …» — is reserved for claims that have been verified.
- **When data is missing, name the gap.** Never fill it with a plausible story. «Source X does not document this; status unknown until …» is honest. «X is probably …» without an explicit hypothesis label is not.
- **After framing a hypothesis, attempt to prove or disprove it.** A hypothesis that survives a session without any verification effort isn't yet research output — it's just a thought. Either run the check or leave the question open with the gap labelled.
- **When a hypothesis turns out wrong, fix the prior assertion publicly.** Don't quietly delete it; record what was claimed, what verification showed, and the correction. Future sessions reading the YAML / commit log need to see the trail to avoid repeating the mistake. (See e.g. the «Bruun-parser KM-typo» correction in commit `37f5b6d`.)

**Forbidden:**

- «It must be a typo / OCR artefact / cataloguer's error» — written into prose without checking the source PDF, cache record, or parser output to confirm.
- «By analogy with X, this should be Y» — used as a final claim. Analogy generates hypotheses, not conclusions. The hypothesis still needs verification before it ships.
- «Likely / probably / presumably / it seems that» — written into rendered prose without an explicit «hypothesis pending verification» marker. The rendered artefact carries verified claims only; speculation belongs in chat or in clearly-flagged verification notes.
- «The parser is wrong» / «the source is incorrect» — claimed without diff'ing the parser output against the underlying text, or without cross-checking the suspect source against ≥2 independent peers.

**Operational test before any analytical claim leaves your fingers:**

1. Did I open the underlying data (cache file, source page, computed value, body_excerpt) to verify this *specific* claim?
2. If no — am I labelling this explicitly as a hypothesis to be tested? Did I name what would prove or disprove it?
3. If yes — does the data actually say what I'm about to claim, in those exact words?

This rule complements §0 (no invention). §0 forbids unsourced claims in the rendered output; §0b forbids unverified analytical leaps regardless of where they appear — chat, prose, commit messages, audit notes. Together they enforce a single discipline: every claim is either verified-and-attributed, or labelled as the hypothesis it actually is.

**§0b-1 — «this value disagrees with its source» is a claim about the CURATION LAYER, and it needs one command before it is spoken.**

```bash
.venv/bin/python scripts/maintenance/trace_coin.py why <seed-id> [--field <name>]
```

A value in the data is often not what the source printed, because a curator already decided it should not be. Those decisions live in at least four places and **none of them points at the others**:

- `_source_errata` / `_errata_applied` / `_curation_holds` — inside the seed entry, typically BELOW the field they justify
- `_KNOWN_HEDE_TYPOS` / `_INVERTED_TAG_PAGES` in `scripts/parse_hede.py` — keyed by SOURCE PAGE, invisible from the data, and applied *before the cache is written* (so the parser cache is already the corrected artefact and still differs from the printed page)
- `data/v2/{exclusions,merge_decisions,classification_decisions}/`
- `data/v2/_retracted_refs.yml` and `data/v2/_recorded_removals.yml`
- seed-BUILDER tables keyed by record id or by the source's own value — e.g. `_NON_MINT_PLACES`, `_KMM_PLACE_ERRATA`, `_KMM_GALSTER_ERRATA`, `_KMM_DISPUTED_JOINT_MINTS` in `build_kmk_seed.py`, `_UCOIN_MINT_JUNK` in `build_ucoin_seed.py` — applied before the seed is written, so the seed already differs from the cache

Reading the source and the cache and finding a mismatch therefore proves NOTHING on its own — those two are exactly the layers a curator override sits between. `why` prints all of them in one place (builder tables and the removals ledger since 2026-10-06).

**The failure this exists to stop** (2026-08-08, twice in two days, same coin). `dk-hede-c5h39` was declared defective for carrying «Schou 4, a value appearing nowhere on the page», then escalated the next day to «swapped Hede numbers — nominal and weight right, catalogue numbers wrong». Both verdicts were reached by diffing the seed against danskmoent and against `scripts/cache/hede/c5h39.json`. Both were wrong. Bruun's lot 13186 prints «Fr-161; KM-A433; Hede-39; Sieg-106; Schou-4» on the physical specimen; the curator called it for Bruun over danskmoent on 2026-07-16; the call is implemented as two `_source_errata` in that very seed entry — ten lines below the catalog block that was being read — plus the parser typo map. Two attempted «repairs» of that working construction followed, one inert and one actively harmful, before anyone read either record.

**The rule:**

1. Before writing «X is wrong / stale / crossed / a phantom / frozen by deep-merge» about any value in `data/v2/**`, run `why` on it.
2. If `why` prints a decision, the value is EXPLAINED. It may still deserve revisiting — but the next move is «the 2026-07-16 call says N, and here is new evidence against it», addressed to the curator, NEVER a code or data «fix».
3. Only when `why` prints nothing AND the value still disagrees with its source is it a finding.
4. Never «repair» a parser override table (`_KNOWN_HEDE_TYPOS`, `_INVERTED_TAG_PAGES`, `_source_errata`) because the code «looks like a leftover workaround». These implement curator source-calls; a comment saying «needs a proper fix» is not permission (§CN already forbids ADDING an erratum without the curator — removing or defeating one is the same act in the other direction).

This is §0b applied to the one layer that is systematically invisible: the mismatch you can see is not evidence, because the record that explains it is somewhere you did not look.

### 0z. Three reader roles — always know who you're writing for

> **Every line of text you produce has exactly one of three readers. Mis-identifying which one is the most common cause of voice violations on this project. Decide before you write, not after.**

**The three roles:**

1. **AI (you, future-you, other agents).** Audience for: code comments, docstrings, commit messages, `docs/*.md`, `scripts/oneoff/*.py` headers, internal scratch notes, the message-summary at the end of a chat turn that captures «what just happened». Treat this as a note from yourself to yourself: assume the reader has full project context but no memory of *this* turn — write what next-session-you needs to know to pick the work up cold. Density and jargon are encouraged; no hand-holding.

2. **The user (Serhii).** Audience for: chat replies in this conversation, questions about ambiguous data, choice-points where direction is needed. The user is an expert numismatist and the project's principal researcher; he decides what is investigated and what gets shipped. He sees this chat only — never the AI-internal scaffolding, never the rendered artefact (those are separate channels). When writing to him: be direct, propose options when there's genuine choice, surface findings concisely, and never narrate effort («let me search…», «I'll now…»). Ukrainian, ти-form, expert register.

3. **The end-reader.** Audience for: every byte that lands inside `data/v2/final/*.yml`, `data/v2/locations/*.yml`, `data/shared/*.yml`, `data/i18n/*.yml`, `data/locations/*-references.yml`, the rendered HTML on the per-location pages and landing, the references files. This is a numismatist or historian using the artefact as a finished reference work. **They never see the chat, never see the commits, never see the project's internal classification decisions.** Their experience is exclusively the rendered page. They want a polished encyclopaedic article: facts, sourced; mathematics, verified; period-correct typography; no mention of «we», «our taxonomy», «our card», «this artefact», «classification pending», or any other process artefact.

**The most common mis-targeting failure on this project:** project-internal rationale or analyst-deliberation written into role-3 surfaces (the rendered artefact). Examples that have actually slipped through and had to be cleaned up:

- «Beleg für die drei numerischen Synonyme im `name`-Feld unserer Vereinsmünzfuß-Karte» — explains a project-decision (why we put three numbers in the name field) inside a citation that the end-reader sees as a bibliography entry. The end-reader has no concept of a `name` field or an «our card», and the citation doesn't establish anything historical — it justifies *us*.
- «Beleg, daß ‹Zollpfundfuß› kein period-attestierter Terminus ist (pgl. CLAUDE.md §0 ‹no invention›)» — same shape: explains why we *didn't* coin a particular term. CLAUDE.md is an AI-internal document; cross-referencing it from a reader-facing bibliography entry breaks the role boundary.
- «Period-offizielle Bezeichnung 1871–1914: ‹Mark deutscher Reichswährung› — Grundlage für die Karte Reichsgoldmünzfuß.» — the «Grundlage für die Karte» half is project-internal scaffolding; the historical fact (the period name) is fine on its own without naming the card it backs.
- «`Konventionscouranttaler` — die Bezeichnung der MÜNZE (24-Groschen-Variante zum Konventionstaler bei 32 Groschen), nicht ein eigener Müntzfuß-Name» — explains the project's *classification* of the term (whether it's a Fuß or a coin name). Useful to us; invisible noise to the reader, who just wants to know what «Konventionscouranttaler» is.
- «Drei Datierungs-Anker — bewusst getrennt halten: 1667 / ~1700 / 1738. Die einzelne Standard-Karte zeigt ‹1566 → ca. 1700› als Faustanker; die Timeline-Visualisierung auf den Locations-Seiten gibt jeden Anker einer eigenen Schichtart (mint=1667, circulation=1700, status=1738), um die historische Asymmetrie sichtbar zu machen.» — pure project-decision narration. The reader cares that the three dates are documented; how *we* visualise them is not their concern.

**Operational test before any line of text leaves your fingers, two questions:**

1. *Which role am I writing for right now?*
2. *Would a member of any other role be confused or misled by this sentence?*

If sentence references «our card», «this artefact», «our `name` field», `CLAUDE.md`, `data/...yml` paths, or any project-decision rationale — and it's destined for a role-3 surface — it's mis-targeted. Cut it, or move the historical fact to the prose without the project-meta wrapper.

This rule supersedes and concretises §0a (reader voice vs analyst voice): §0a says *what* the voice should sound like; §0z says *how to decide* which voice applies before opening the YAML or the chat. When the rules say similar things, §0z is the canonical decision-procedure; §0a is the executional style guide.

### 0a. Reader voice vs. analyst voice — strictly separate

> **The artefact is written for the reader, not for us.** The reader is a numismatist or historian using the page as a finished reference work. The chat where we deliberate, weigh sources, and decide is one register; the YAML/HTML output where the conclusion lives is a different register. Do not bleed one into the other.

**The reader expects to see:**
- Historical facts as a settled, sourced narrative
- Inline `<sup>` citations to bibliography entries for any non-trivial claim
- Period-correct language (per §2a)
- Concise, restrained academic prose (per §2a)

**The reader does NOT want to see (forbidden in rendered prose):**
- First-person plural about the project: «<i>ми проаналізували</i>», «<i>in unserem Artefakt</i>», «<i>this artefact treats</i>», «<i>wir behandeln</i>», «<i>we classify as</i>».
- Modelling decisions exposed: «<i>не подається окремою секцією</i>», «<i>not treated as its own section</i>», «<i>belongs in Phase B of our periodisation</i>», «<i>per our taxonomy</i>», «<i>see Phase C</i>» (cross-references inside the artefact's structure are project-meta).
- Process artifacts: «<i>аналіз показує</i>», «<i>consensus among sources is</i>», «<i>after weighing the evidence</i>», «<i>we conclude</i>».
- Hedging meta-language: «<i>arguably</i>», «<i>one could say</i>», «<i>the case can be made that</i>» — either commit and cite, or remove the sentence.
- Authorial editorialising: «<i>interestingly</i>», «<i>importantly</i>», «<i>cікаво що</i>», «<i>варто зазначити</i>», «<i>notably</i>».

**Allowed self-reference (only):**
- Computation attribution per §0: «<i>errechnet aus … </i>» / «<i>as computed from …</i>». Computation is a deductive step, not a project decision — citing the build's own arithmetic is honest.
- First person inside a verbatim quotation or its translation is the SOURCE's voice, not the project's: a ruler's «binnen unser Stadt Flensburgk» («у нашому місті Flensborg») is correct prose. `audit_prose.py` excuses the «we / our / wir / ми / наш» rules for a match lying wholly inside «…» / „…“ / “…” (curator direction 2026-10-15); outside quotes they bind as before.
- Source-driven hedging when sources themselves are uncertain: «<i>nach den vorliegenden Quellen</i>» / «<i>according to the available sources</i>» — but only when the uncertainty is in the historical record, not in our analysis.

**Operational test for any sentence going into prose:**
1. Could a reader who has never seen the chat understand it? If it requires knowing «we are building a project», cut it.
2. Could a peer-reviewed numismatic journal print this sentence verbatim? If it sounds like a Slack message about the article rather than the article itself, rewrite.
3. Does the sentence describe a historical fact (✓), or our internal handling of that fact (✗)?

The chat is for analysis, deliberation, source-weighing, modelling decisions. The YAML/HTML output is the **finished form** — already decided, sourced, polished. Strip the scaffolding before writing into the artefact.

### 1. What's on the coin vs. what's calculated

> **Only what is literally inscribed on the coin goes in the `nominal` field. Calculated equivalents, historiographical nicknames, and secondary rechnerische Äquivalenten go in `note` (Bemerkung).**

Examples:
- Coin inscription `*VIII* SKILLING DANSKE` → `nominal: "8 Skilling Danske"`. NOT `"8 Skilling Dansk (= 4 Skilling Lybsk = 1/12 Speciedaler)"`. The equivalents go in `note`.
- Coin inscription `MONNO GLVCKSTAD · XVI · E·REIC· HS·DA` → `nominal: "1/16 Reichsthaler Holstein-Dänisch"` (matching the legend). NOT `"1/16 Speciedaler"` (modern classification).
- `Rigsort` is a historiographical nickname — does NOT appear on the coin — goes in `note`.
- Pre-1841 Rigsbankskilling: legend is `*16* REICHS=BANK SCHILLING`, single-inscribed. Post-1841 (after Forordning 18. Dez. 1841): dual-inscribed. Do not conflate.

### 2. German orthography — source form first, period register as house style

> **Neither the old nor the modern German orthography is an error in
> itself.** This project does not invent — it reports what the sources
> carry, and that applies to spelling exactly as it applies to facts.
> Forcing a single orthography across 100 % of occurrences would mean
> overwriting sources to match a house preference, which is the §0
> failure in typographic clothing. The rule is therefore three tiers,
> in strict precedence order.

**Tier 1 — a name, a quotation, a title, a URL: the source's form, untouchable.**

Whenever the text reproduces something a source printed — a verbatim
quote per §5a, the title of a work, a URL or lemma, the proper name of
an ordinance, treaty, institution or standard — the spelling is the
source's and MUST NOT be normalised in either direction. Old form:
good. Modern form: equally good. **Both, in that order, is best** —
give the name in its original form at first mention (that is the
document naming itself), then use the modern form in the surrounding
descriptive prose, because from there on it is description, not the
name.

This tier OVERRIDES the tier-3 table below without exception, and it
resolves what used to read as a contradiction with the i18n policy:
**proper nouns of period institutions and decrees — «Wiener
Münzvertrag», «Reichsmünzordnung 1559», «Zinnaer Münzfuß», «Münzgesetz
vom 4. Dezember 1871» — belong to tier 1**, not to the tier-3 table. The i18n policy's «Institutional / ordinance names» list
is the canonical spelling of those names; the tier-3 table never
applies to them.

Re-spelling a quotation falsifies it (§5a); re-spelling a title makes
the citation unfollowable; re-spelling a URL breaks it. There is no
case in which tier 1 yields to house style.

**Tier 1 is about the LANGUAGE of origin, not only the orthography —
and the language is the instrument's, never the field's.** A
Danish-Norwegian decree carries its Danish name in DE, EN and UK prose
alike: «Møntordning af 8. september 1602», «Forordning af 18. december
1841», «Møntlov af 23. maj 1873», «Plakat 2. december 1782». Rendering
it as «Müntzordnung vom 8. September 1602» / «Verordnung 18. Dez. 1841»
/ «Münzgesetz 1873» is the same violation as re-spelling a quote: it
invents a title the instrument never bore, and it makes the decree
unfindable in Danish literature — where all of its scholarship lives.
The corpus already does this correctly for «Forordning» and «Plakat»;
the German-form renderings of Danish decrees are a defect, not a style
variant. The mirror case binds equally: an imperial German law keeps
its German name — «Münzgesetz vom 4. Dezember 1871», «Reichsmünzordnung
1559» — in Danish or Ukrainian prose. Only a GENERIC descriptor
(«eine königliche Verordnung», «a royal ordinance») translates freely,
because it names no instrument.

This clause is written to survive the planned `da` language field: it
is symmetric, so adding Danish prose requires no re-work of any
instrument name in any existing field, in either direction.

*Note for the linter:* «first mention original, then modern» is
guidance for writing, not a machine-checkable rule — a linter sees a
token, not a first mention. It is never enforced mechanically.

**Tier 2 — Müntzfuß / -Fuß / -fod standard names: identical in all three languages.**

A standard's name is one string project-wide (per the i18n policy, one
tier above the denomination rule): «Reichsdukatenfuß» reads the same on
the DE, EN and UK page. WHICH form that string takes is settled by
tier 1 — by the sources — never by which language field it sits in. So
a period-form standard name appearing in English or Ukrainian running
prose is CORRECT, not a violation: it is a proper name that does not
translate, not a German word leaking into another language.

**Tier 3 — our own connective German prose: period register, recommended.**

Text we wrote ourselves — the sentences between the citations — has no
source to be faithful to, so tier 1 is silent there and this is purely
a question of house style. The project keeps its DE prose in the period
register so that our sentences do not clash typographically with the
sources they stand next to. This is a **recommendation, not a
prohibition**: a modern form in our own prose is a style blemish, never
a factual error, and is reported at WARNING severity at most — never as
an error, and never as grounds to block a commit.

| Preferred | Tolerated |
|---|---|
| Müntz, Müntzfuß, Müntzwesen | Münz, Münzfuß |
| biß | bis |
| Marck | Mark (Kurantmark / Reichsmark contexts are normal) |
| Cöllnische Marck | Kölnische Mark |
| Thaler | Taler |
| Courant | Kurant |
| Groß, groß | Gross (never ß→ss) |
| Müntzvertrag, Müntzordnung | Münzvertrag, Münzordnung |

The last row applies ONLY to these words used as common nouns («ein
Müntzvertrag zwischen zwei Ständen»). Named instruments are tier 1.

Tier 3 is DE-only. EN and UK connective prose uses modern orthography —
but see tier 2: standard names inside that prose are proper names and
keep their tier-1 form regardless of the field's language.

Danish forms preserved intact: Kurantmøntfod, Plakat, Forordning,
Danske Kancelli, Rigsdaler, Rigsort.

**Why this shape** (curator direction 2026-09-02, after measuring the
tree). The corpus was already living by tier 1 without the rule being
written down: of 13 `Münz-` occurrences sitting inside quotation marks
in curated prose, ZERO had been re-spelled to `Müntz-`, across every
session that ever touched them. Meanwhile our own prose ran `Müntz-`
102 : `Münz-` 38, and EN/UK prose carried the period-form standard
names 134 times. The earlier «mandatory, DE-only» framing declared all
three of those states violations, which is why `audit_prose.py`
reported hundreds of §2 errors against text that was in fact correct.
The three tiers describe the practice instead of fighting it.

### 2a. Academic register (mandatory in all four languages: DE, EN, UK, DA)

This is a **scholarly historical-numismatic study**, not a popular-history blog. All running text — descriptions, phase backgrounds, coin notes, methodological remarks — uses an **academic register**: precise, restrained, source-driven. Avoid:

- **Colloquialisms** (uk: «наварок», «крутий», «класний»; de: «echt mega», «krass»; en: "huge gain", "crazy")
- **Sensationalist intensifiers** ("екстремальний", "величезний", "extreme", "massive", "unbelievable") — quantify instead ("≈ +154 % über Silberwert", "23,48 vs. 10,43")
- **Editorial exclamations** ("nicht Kopenhagen!", "achtung!", "WOW") — state the fact plainly
- **Ad-hoc abbreviations and informal punctuation** in section titles (`+`, `&`, `/`); use full conjunctions ("und"/"and"/"та")
- **First-person voice** ("we think", "our analysis suggests") — use impersonal constructions or attribute to a source
- **Vague hedging** ("probably", "kind of", "досить") — either commit and cite, or mark `verified: false` with a verification note

**The register is formal, written and scholarly — not spoken, not essayistic** (curator direction 2026-10-11, repeated in every language). In addition to the list above:

- **No spoken or conversational wording**: no asides, conversational connectives, rhetorical questions or evaluative remarks («дивно, але», «на жаль», «звісно», «власне», «просто»; de «übrigens», «leider»; en "oddly", "of course", "unfortunately"). State the dated fact; leave judgement to the reader.
- **Do not personify sources or data.** Sources do not «speak»: not «джерела не кажуть / мовчать / розповідають», not "the sources do not say / are silent / tell us", not «die Quellen sagen nicht». A gap is written as a gap in the record: «з джерел невідомо», «у джерелах не засвідчено» (de «ist aus den Quellen nicht bekannt», en "is not known from the sources", da «vides ikke ud fra kilderne»). Verbs that fit a record are fine: «джерело фіксує / засвідчує / подає», "the source records / attests / gives".
- **No narrative or essayistic tone**: no storytelling arc, moralising, or colour («у час воєнних труднощів…»). Chronology and attributed circumstance only.
- **Hedging is source-bound.** Fuzzy quantifiers («досить», "kind of") stay forbidden. A hedge is allowed only when it marks an explicit hypothesis (§0b) or renders the source's own hedge, and then it names the source: «за Wilcke, … імовірно», never a bare «схоже», «мабуть», «напевно». «Імовірно» / «ймовірно» is the register-correct marker.
- **The project's own conclusion** is written with a modal, not an anonymous «they»: «можна вважати …», not «відносять …». Not «ми» (first-person plural stays forbidden above).
- Ukrainian-specific decisions (calques such as «пробірний», «вагомий» for weight, declension of «екзерг», etc.) are collected in `docs/GLOSSARY.md` «Ukrainian wording decisions»; check a new uk sentence against it.

Preferred terms (uk → register-correct German/English equivalents in parentheses):
- «надбавка» / «премія» / «маржа» (de: «Aufschlag», en: "premium")  — NOT «наварок»
- «значне відхилення» / «суттєве перевищення» (de: «erhebliche Abweichung», en: "substantial deviation") — NOT «екстремальне»
- «спричинило» / «зумовило» / «послужило приводом для» (de: «löste aus», en: "prompted") — NOT «спровокувало» (acceptable but slightly populist)

**Forbidden non-words (in any language):**
- **«stope»** — does not exist in English, German, or Ukrainian. Use the actual term: «standard», «Müntzfuß», «стопа» (uk), or the language-appropriate noun. Never coin pseudo-Anglo hybrids from Slavic roots.
- «емпіричні дані свідчать» / «джерела підтверджують» (de: «empirisch belegt», en: "the evidence shows") — NOT «факти кажуть»

**Cyrillic-transliteration trap (mandatory check on every uk translation
of a German term).** German numismatic vocabulary is dense with -ung,
-ation, -fuß, Reichs-, Münz- compounds. A common failure mode is to
mechanically Cyrillicise the German root and end up with a word that
*sounds Slavic-shaped* but means nothing — or, worse, collides with
an unrelated Ukrainian word. Two real cases that lived in the data
through several sessions before being caught:

- **«прягеа»** — fabricated via «Prägung» → fake-feminine «прягеа».
  Looks like a noun, isn't one. Spread to 37 occurrences across 5
  files before audit (commit `9860a43`). The actual Ukrainian term is
  «карбування» (action) or «наклад» (quantitative figure).
- **«Реймсько-»** — «Reichsweit standardisierte» mis-rendered as
  «Реймсько-стандартизована». Reads as «Reims-» (the French city) — Reims
  has nothing to do with the Wiener Münzvertrag. The actual rendering
  is «загальноімперсько-стандартизована» (Reich-wide standardised) or
  «імперсько-».

Operational rule: before committing any uk translation of a German
compound that looks unfamiliar, mentally test the result against
**(a)** existing Ukrainian dictionaries — does the word actually
exist? — and **(b)** does the resulting Cyrillic string accidentally
look like an unrelated Ukrainian/Russian word (place name, common
noun, etc.)? If either check fails, the translation is wrong even if
the German source is rendered «correctly» phoneme-by-phoneme. Use a
proper Ukrainian numismatic equivalent or — when no equivalent exists
— keep the German period form intact (per the i18n policy below).

When in doubt, ask: *would this phrase appear in a peer-reviewed numismatic article*? If no, rephrase.

### 3. Precision conventions

- **Store the source's literal value, never round at YAML-write time.** All numbers in YAML must be traceable. If the source says `3.46 g`, store `3.46` not `3.5`; if Numista publishes `28.893 g`, store `28.893` not `28.89`. Display-time rounding for layout is the build script's job (per the «5-decimal precision» rule below); YAML data carries the source's number unaltered.
- **Decimal separator**: comma in DE (`25,28173 g`), period in EN (`25.28173 g`), comma in UK (`25,28173 г`). The build script handles this via i18n formatter; YAML stores numbers as JSON numbers (`25.28173`).
- **5-decimal precision** for all Feingewicht calculations that appear in text, with trailing zeros after the decimal separator dropped (`1,26`, not `1,26000`; `0,76342` stays) — curator 2026-11-30. Internal computation uses full float precision. A source's own printed value keeps its form (§3 first bullet). Coin tables are NOT affected: their columns keep the build's fixed minimum decimals (`fmt_num` ≥ 2, Δ % 2, fineness 3) — curator 2026-11-30. In the left-block values of the Lybsk Møntfod, Guldgyldenfod and Nobelfod cards a fineness written as a decimal keeps at least three decimals (`(= .500)`, not `(= .5)`; `.9375` stays) — curator 2026-11-30.
- **`=` vs `≈` vs `Kurs`**: strict distinction. `=` for exact mathematical identity; `≈` for approximations ≤0.1%; `Kurs` for historically-set exchange rates that need not reflect metal content.

### 3a. `year_label` field — plain decimal years only

The `coins[].year_label` field accepts **only plain decimal years or year-ranges** (the «Роки» column on the rendered page). Allowed shapes:

```yaml
year_label: '1603'                    # single year
year_label: '1603-1613'               # closed range (en-dash / hyphen)
year_label: '1603–1605, 1607–1609, 1611, 1613'   # mixed list (the canonical multi-year form)
year_label: '1646, 1648'              # comma-separated discrete years
```

**Forbidden in `year_label`** (anything that is not a bare numeric year or range):

- **«(?)» inline marker** — `1606 (?)`, `1670-1699 (?)`, etc. The (?) marker is rendered automatically for fields that carry per-field verification flags (`metal_verified` / `fineness_verified` / `weight_rough_verified` / `diameter_mm_verified` / `mint_verified`); the year column has no equivalent flag and no auto-render path, so inline (?) on `year_label` is a category error (puts the uncertainty marker on the wrong substrate).
- **Roman numerals** — `MDCIII (1603)`, `MDCXLVI`. The coin's literal inscription belongs in `note` prose, not in the structured year field.
- **«ca.» / «ND» / «c.» / «approximately» / «ungefähr»** — any approximation or numismatic-shorthand prefix. The year_label is structural data, not editorial commentary. If the year is genuinely approximate, encode it as the best-attested decimal year + explain the uncertainty in `note` prose («Datierung ungefähr — die einzige Quelle datiert das Stück auf ca. 1606»).
- **Parenthesised qualifiers** — `(1677-1678)`, `(?)`, `(estimated)`. Parens never appear in `year_label`.
- **Range modifiers in prose form** — «1671 oder 1672», «1646/47», «1646 to 1648». Use plain dash / en-dash: «1671-1672» / «1646-1647» / «1646-1648».

**Rare, justified exceptions in the DISPLAY — never in `year_label`** (curator 2026-12-11). When the works themselves give a bound in a form the rules above forbid, the page may show that form, provided (a) the form is the sources' own, (b) the curator approved it for that coin in chat, and (c) it is carried by a flag, so `year_label` / `year_first` / `year_last` stay plain decimal and the timeline keeps working. Two exist: «~» before an approximate first year (attribution `approx_first: true` → `year_first_approx`), and a bound given as one of two years, «1379/81» (attribution `first_or` / `last_or` → `year_first_or` / `year_last_or`; the stored bound is the outer year). First used for the Flensborg Witten / Viertelwitten «~1365–1379/81» and the Witten Jesse 371 «1379/81–1387». A new kind of exception needs its own curator decision and its own flag; never type the form into the label.

**The unverified-field marker `(?)` is the renderer's job, not the data's job.** The renderer adds the (?) span only for fields whose per-field `*_verified` flag is `false`. For year-level uncertainty, set `year_verified: false` on the coin (default `true`) — the renderer auto-emits `(?)` next to the year_label, same mechanism as `metal_verified` / `fineness_verified` / `weight_rough_verified` / `diameter_mm_verified` / `mint_verified`. Typical case: undated Klippen / counterstrikes / «ND» issues where the year column carries an attribution-only estimate. The `year_label` itself stays clean («1606», not «ca. 1606» / «1606 (?)»).

**When a year-format edge case feels contested** — e.g. a coin truly has no readable year and the attribution range is wide — ask the user before committing a non-conformant format. The «hard rule + escape hatch» pattern from §0a applies here too.

### 4. Unconfirmed data marker `(?)`

When a value is estimated, unverified, or based on analogy rather than a primary source, mark the field as unverified. In YAML: `<field>_verified: false` (or `verified: false` for the record as a whole). The build renders `(?)` next to the value with ONE generic tooltip, `marker.unverified` in `data/i18n/ui.yml` — the same text on every coin.

**`verification_note` is not rendered anywhere** — no template and no part of `build.py` reads it. It is the record's internal rationale, for the curator and the audits: why a value is inferred or unattested, which source attests what. Write one only when it says something about THIS record (the inference and its Δ, a source conflict, «only the overview row attests this entry»). Never a per-source boilerplate: seed builders emitted one template per source («Numista seed: …», «Data taken from the Bruun auction catalogue …») on every record; it said nothing the record's fields and `sources` do not, the Bruun one asserted a fineness «follows from» Wilcke 1950 on records that have none, and it was removed from the builders and the seeds (curator 2026-10-24, `1d41e14`). A new builder must not reintroduce one.

**Never fake certainty.** Better to have 10 rows with `(?)` markers than 10 rows of plausible-looking fabrication.

**Say WHY a value is uncertain, and whose uncertainty it is — `Coin.uncertainty`** (curator 2026-10-29, V2_DECISIONS D51). A source that prints the value with its own reservation («ND (ca. 1496-97)», «U.år (1523?)», «Christian 1?») is *hedged* and renders «(?)»; a value the pipeline supplies because the source gives none (an undated coin's reign, a metal read from the denomination name) is *inferred* and renders in «[ … ]». A builder that sets `<field>_verified: False` also writes the entry, with the source's own text verbatim (`as_printed`); every source's entry is kept through the merge, and the tooltip lists them all. A year one source prints plainly and another hedges is a recorded conflict (`year_conflict`), not settled in favour of either. A KMM year never settles it.

**Strict rule for flipping `*_verified` to `true`**: the flip is only allowed when an **identifiable source confirms the value**. Acceptable sources are listed in §5 (coin inscription, museum catalogue, auction catalogue, MGM, Numista with explicit data, Wikipedia with citation, Hede / Wilcke / Schou / Bobzin etc.). Heuristic reasoning — «the Δ falls within typical specimen tolerance», «the value matches the standard», «this looks plausible» — is **not** a valid confirmation. If no source is at hand, leave `verified: false`. The `(?)` marker is honest; a wrong `true` is a silent corruption.

The same applies to *modifying* a value: do not edit a field marked `verified: true` unless a source contradicts it. Do not edit a `verified: false` field to a different value unless a source supports the new value.

**One source with full data is enough for `verified: true`.** Verification is not a quorum requirement — it asks "does any acceptable source attest this exact value?". A single Numista entry (or single ucoin / Hede / IKMK record) that publishes the field directly is sufficient. The flag means «present in a source», not «present in multiple sources».

**When `verified: false` is the right call for a partially-sourced coin:**
A source may publish *some* fields but not others (e.g. a ucoin entry gives weight + diameter but no fineness). For the unsourced field, you may still record the value our project would expect from the standard — but only when **both** of these hold:
1. The fineness (or other missing field) is the **canonical value of the Münzfuß** the coin clearly belongs to (e.g. .500 for an 18½-Fuß Rigsbankskilling, .875 for a 9¼-Fuß Speciedaler) — i.e. the value is *known to us from the standard*, not invented.
2. The arithmetic check using that canonical value × the sourced weight produces a Feingewicht that **falls within the standard's typical Δ envelope** (≤ ~2 % off the soll) — i.e. nothing in the sourced data contradicts the assumption.
In that case write the canonical value and mark **`<field>_verified: false`** with a `verification_note` (internal, not rendered) such as «assumed canonical .500 fineness for 18½-Fuß; ucoin tid X attests weight only, fineness inferred from standard». The `(?)` marker correctly signals to the reader that *this specific field* is inferred, while preserving the coin's place in the table.

**`verified: true` is wrong** in any of these cases: (a) the value comes purely from a back-computation we performed (no source published it directly), (b) the value comes from analogy with another type, (c) the value matches the standard «too neatly» without an explicit source — neat fits are evidence the value is *plausible*, not *attested*.

**Verified-wins-over-unverified — the merge-conflict rule.** When two candidates are being merged into one resulting entry — whether automatically (seed regen merge, auto-suppress fold, cross-location coverage scan, V2 cross-source merger in `scripts/maintenance/merge_seeds_cross_source.py`) or manually (Pattern B consolidation of two curated entries) — and they disagree on the value of a measurement field (`fineness`, `weight_rough_g`, `diameter_mm`, `mint`, etc.): the source-attested value WINS over the `(?)`-marked one. The unverified candidate's value MUST NOT propagate to the result. Concretely: a curated entry carrying `fineness: 0.875` + `fineness_verified: true` (Numista-cited) being merged with a seed entry carrying `fineness: 0.88889` + `fineness_verified: false` (canonical-anchor-inferred) yields a merged entry with `fineness: 0.875` + `fineness_verified: true` — the canonical-anchor inferred reading is dropped because it has weaker provenance than the source-cited one. This rule applies regardless of which side is «existing» vs «fresh» in any specific merge path; verification status drives the precedence, not which YAML the value happened to sit in first. The seed builder's `_merge_one` encodes this directly (see `_VERIFIABLE_FIELDS` in `scripts/maintenance/build_hede_denmark_seed.py`); per-case manual merges follow the same principle by convention.

**Two operational consequences for cross-source matching** (user-confirmed 2026-05-19 during the orphan-unified audit; encoded in `merge_seeds_cross_source.py` commits `4f8bd12` + accumulator follow-up):

  1. **A `*_verified: false` value cannot DISPROVE a merge.** When comparing two candidates that otherwise match on all primary signals (metal + nominal + catalog + ruler) but disagree on a fallback signal like `mint`, the comparator MUST NOT treat the unverified guess as a real disagreement. Implementation: when one side has the relevant `*_verified` flag set to `True` and the other `False` (or both `False`), the comparison returns `unknown` (None), NOT `False` — letting the primary-signal majority drive the decision. Only when BOTH sides are verified AND the values disagree do we record a real divergence. Concrete case: ucoin V1-carryover `dk-tid-163022` (KM-41 Christian IV 4 Skilling 1608-1609) had `mint: Kopenhagen, mint_verified: false` (V1 bootstrap default); Hede's `dk-hede-c4h97` had `mint: Helsingør, mint_verified: false` (Hede authoritative but parser-heuristic, builder hasn't flipped the flag yet). Pre-fix: 4 primary ✓ + 2 fallback ✓ + mint ✗ → `low_confidence` → orphan unified. Post-fix: mint comparison → None → `confident` → auto-merge.

  2. **In the OUTPUT field, the unverified value is dropped, not unioned.** When the merger collects a field across composed_of members, an unverified value MUST NOT propagate as a list-form alongside the verified attestation. Implementation in `_collect_mints` (and the same principle generalises to any field with a `*_verified` companion flag): Tier 1 — if any member has `*_verified: True`, use ONLY those members' values; Tier 2 — when all members are unverified, use only the HIGHEST `_authority_score` source's values (Hede > Bruun > NumisMaster > Numista > Galster > ucoin); Tier 3 — when all members are at authority score 0, union the values (legitimate joint-mint coins where the joint shape comes from one authoritative source). Concrete case: post-merger 163022 + c4h97 → unified entry → `mint: Helsingør` (scalar, Hede authoritative), NOT `[Helsingør, Kopenhagen]` (the wrong V1 ucoin guess is dropped, not preserved alongside).

The two consequences are LINKED: a `*_verified: false` value is a curator's-best-guess placeholder waiting to be replaced by a real source attestation — it must never block a merge that would BRING that real attestation in, and it must never survive the merge alongside the real attestation. This generalises §9a's «source-data is structured, not stringly-joined» rule: list-form attestations are for genuine multi-source agreement on the SAME value (or genuine joint mints), not for preserving guesses next to facts.

**The verified-wins consequences extend to METAL** (user-confirmed 2026-05-20 during the KM# Tn6 «Білон (?)» audit; encoded in `merge_seeds_cross_source.py` post-Tn6 fix). Concretely: the metal-comparison check in `match_pair` honours `metal_verified` the same way mint does — when one side is `metal_verified: false` (typically a builder-inferred guess: ucoin maps Müntzfuß → metal, NumisMaster maps composition → metal), it cannot DISPROVE a merge with a verified-side reading. And the `_collect_metal` accumulator (parallel to `_collect_mints`) prefers verified attestations over unverified guesses when picking the output metal. Concrete case: ucoin V1-carryover `dk-tid-81021` (KM# Tn6 4 Skilling 1815) had `metal: billon, metal_verified: false` (ucoin builder's Müntzfuß-default for post-1813 Scheide); NumisMaster's `denmark-numismaster-66285` had `metal: copper, metal_verified: true` (NumisMaster published «Composition: Copper» + mass 9.75g). Pre-fix: metal billon ≠ copper → matcher returned `no_match` → two phantom unified entries. Post-fix: metal comparison → None (unverified guess ignored per §4) → `confident` → auto-merge → output `metal: copper, metal_verified: true` + multi-source weight list `[4.8g (ucoin), 9.75g (numismaster)]`.

**The same rule generalises to any `<field>` paired with a `<field>_verified` flag.** The pattern is: (a) extend `match_pair` so the comparator honours the verified flag (return None when sides disagree but only one is verified), (b) add a `_collect_<field>` accumulator using the Tier 1 / Tier 2 / Tier 3 precedence from `_collect_mints`, (c) wire the accumulator into `_synthesise_unified_entry` (merger) AND `_enrich_final_entry` (absorb). New verifiable scalar fields added to the schema MUST follow this pattern from the start; backfilling on existing fields is straightforward when needed (mint + metal are the references).

**Source years are immutable — never truncate to fit our taxonomy.** A coin's `year_first` / `year_last` / `year_label` / `year_ranges` reflect what the source documents. **Do not silently shorten** the range to align with a Fuß window, a Phase boundary, or any other locally-defined annotation. If the source documents that a type was minted 1617, 1627, 1628, 1629, then `year_first: 1617`, `year_last: 1629`, `year_ranges: [[1617,1617], [1627,1629]]`, `year_label: "1617, 1627–1629"` — even if our Phase A for that Fuß ends in 1625. Phases and Füße are **our** structural annotations; years are **the source's** factual record. When the documented years overshoot a phase boundary, leave the years intact and (a) place the coin in the phase whose Münzfuß it actually represents (year_first determines phase per §8.2) — `year_last` overshooting the phase end is acceptable, or (b) note the cross-phase span explicitly in the prose. Never quietly clip.

**Adding a `_source_errata` requires the user's explicit, in-chat permission — no exceptions.** The §CN inline source-index errata (`_source_errata`, applied by `apply_source_errata` in `scripts/lib/seed_merge.py`) OVERRIDES what a source faithfully printed — it asserts «the catalogue/source got this index wrong» and substitutes a curator value (or drops it). That is the strongest claim in this project, and a WRONG erratum silently corrupts the record while *looking* authoritative: it carries a `curator:` field and a confident `reason:`, so the next session reads it as settled fact. Claude MUST NOT add, edit, or apply a `_source_errata` entry on its own initiative — not even when the source value «obviously» looks wrong, not even with a plausible rationale. The procedure is mandatory, in this exact order: (a) present the conflict in chat — what the source printed, what you believe is correct, and the independent corroboration (≥2 peers per §0b); (b) wait for the user's explicit «так» / «погоджую» / «yes» / equivalent; (c) only then write the erratum. This rule exists because of a concrete failure: an erratum added on a plausible-but-unverified hypothesis (kmk-156725 «Schou 1 is wrong, the coin is Galster 68» → in fact the Schou 1 was CORRECT and the coin was Galster 69, a *different* type sharing nominal+ruler+mint; added then reverted 2026-06-04) is exactly the §0b «hypothesis dressed as a conclusion» failure — except an erratum makes it permanent in the data. When in doubt, DON'T errata: record the divergence in `data/v2/match_uncertainty/` or surface it in chat, and let the user decide.

**The default for a value a source prints wrongly is the «(!)» mark, not an erratum** (curator direction 2026-10-18, made the priority 2026-10-24). The printed value stays in the data and on the page, marked erroneous, and takes part in nothing else (no union, matching, routing or arithmetic): a catalogue number via `catalog_marks` on the seed (`{register, value, kind: erroneous, reason}`), a mint via `mint_mark`, a reading via the `reading-marker` skill. This keeps what the source gives instead of overwriting it. `_source_errata` is the exception, for a case the curator explicitly wants replaced; both need the curator's «так» first. Real case: Bruun Part I lot 1046 prints «KM-151» on the standing-king ½ Dukat 1647 (Hede 40), which Krause numbers KM 152 — marked «(!)» on `dk-bruun-5814`, not rewritten.

**Where each curation goes, and what has to run after it** (learned 2026-11-17). Both sit on the SEED entry of the publishing source (`data/v2/seed/<source>/<entity>.yml`, rendered via `yaml_io.canonical_lines`), never on a unified or a final. They take effect at different stages: `catalog_marks` are applied by the merger when it loads the seeds, so `merge_seeds_cross_source.py --apply` + absorb is enough; `_source_errata` is applied ONLY by `seed_merge.merge_seed`, i.e. when the seed builder writes the seed — so after adding one by hand, re-run that source's seed builder (`build_<source>_seed.py`) BEFORE merge + absorb, or the correction never reaches seed_unified and final (and a mark on the old value still strips it, leaving the field empty). Check the seed afterwards: `_errata_applied` must appear on the entry.

### 5. Source hierarchy

> **Source-quirks log.** Before investing time in re-diagnosing a surprising answer from any source listed below, scan `docs/SOURCES.md` §13 «Known-issues log». Every entry there cost a session of detective work the first time round; the next session that hits the same pattern should recognise it from the log in 30 s rather than 30 min. When you encounter a new source quirk that took > 15 min to figure out, ADD it to §13 before closing the session.

In descending order of authority:

1. **Coin inscription itself** (from IKMK, museum catalog, or high-resolution photo)
2. **Museum catalogs** (IKMK Berlin, Royal Coin Cabinet Copenhagen, British Museum)
3. **Auction catalog introductions** (Bruun Part II by Stack's Bowers Zürich 2025 is exceptionally well-researched)
4. **MGM Münzlexikon** (Münzen, Geschichte, Menschen)
5. **Numista** — useful for catalog numbers and rough data, but user-edited, treat with some skepticism
6. **ucoin.net** — same tier as Numista; user-edited catalogue covering many overlapping types. Use as confirmation source: when ucoin's weight/fineness/diameter agrees with our value, that counts as a confirmation suitable for flipping `*_verified: true`. When ucoin disagrees, record the divergence via `measurement_alts` rather than picking one silently.
7. **Wikipedia** (DE/EN) — last resort, always cross-check
8. **Secondary literature** (rounded figures, modern retellings) — lowest priority

When sources conflict, primary sources (inscriptions, archives) override secondary/tertiary sources. Always document the source chain in `coin.source`.

**Web-sourced facts → bibliography entry + inline `<sup>` citation, IMMEDIATELY.** Whenever a fact you write into ANY rendered artefact (per-location prose, landing-page text, glossary entries, docs/* notes, anywhere user-facing) comes from a web lookup — Wikipedia, danskmoent.dk, Numista, Stack's Bowers PDF, Reichsgesetzblatt scan, MGM Münzlexikon, Bobzin, Wikisource, etc. — do BOTH steps in the same change, while the source is still open in your context:

1. **Add a bibliography entry** in the appropriate references file:
   - Per-location pages → `data/locations/<loc>-references.yml` (`ref26`, `ref27`, …)
   - Landing-page Müntzfüße overview → `data/shared/german_fuesse-references.yml`
   - Glossary / docs / cross-cutting → cite inline with the entry, link directly in the doc text
   Each entry carries DE/EN/UK content describing the source and the specific claim it backs.
2. **Inline-cite that entry** in the relevant prose with `<sup><a href="#ref{N}">[N]</a></sup>` immediately after the sentence whose factual content the source backs. The bibliography slot alone is dead weight if no `<sup>` ref points to it from the rendered text.

This rule applies equally to:
- Adding a NEW fact (e.g. «Speciesbank gegründet 29. Februar 1788»).
- Verifying a fact you already wrote, then keeping it (e.g. «67 Dukaten aus der rauen, nicht feinen, Cölln. Marck» — verified against Wikipedia DE «Dukat»).
- Confirming a term IS or IS NOT period-attested (e.g. «Zollpfundfuß» dropped because Meyers Konversationslexikon 1888 + Bobzin + Wikipedia DE «Wiener Münzvertrag» do not attest it).

**Why the urgency.** Web-sourced facts citation must happen *while the source is still in your context*. Don't just cite sources at the end of a chat reply — those evaporate; the bibliography file + inline `<sup>` is what actually ships with the artefact and travels with the data. If you defer the citation step to «later», you almost certainly will not have the URL, the exact quote, or the exact wording in scope by the time you commit, and the next session reading the YAML without the chat transcript sees a fact with no source — a silent §0 regression. The compound effect over many sessions is data drift toward unverifiable assertions.

**Skipping either step silently regresses §0 (no invention)** — a fact without a recorded source, OR a recorded source that nothing in the prose links to, becomes invention the next time someone reads the YAML without the chat history.

**Self-check before declaring a web-research task done**: search the diff for the new `ref{N}` ids — they should appear at least twice (once in the references file defining the entry, once or more in the prose as `<sup>[{N}]</sup>` inline). If the ref appears only in the bibliography file, the inline-cite step was skipped; go back and add it. If the diff has prose changes but no new `ref{N}` and the change came from web research, the bibliography step was skipped; go back and add it.

### 5a. Reference-style — bibliographic only, Wikipedia-style

> **The `*-references.yml` files are bibliographies, not commentary. One source per entry, citation-only — no quotes, no analysis, no «this proves X».**

A reference entry's job is to tell the reader **where to verify the claim**, full stop. Anything that interprets, weighs, or argues about what the source says belongs **in the prose where the source is cited**, not inside the bibliography slot. The shape of one entry:

```yaml
- id: ref{N}
  content:
    de: |
      <b>Author surname, First name</b>: <i>Title</i> (Publisher, Year) —
      <a href="https://example.com/url" target="_blank">example.com/url</a>.
      Optional one-line scope note describing what the source attests
      (≤ 140 chars, no quotes, no «proves X»).
    en: …
    uk: …
```

**Required content (every entry):**
- Author / institution name (bold).
- Title (italic).
- Publisher and/or year for printed works; URL for online works.
- Hyperlink with `target="_blank"` for online sources.
- **A verbatim quote** (about 25 words — a guideline, not a hard cap — in quotation marks) of the exact passage the citation backs. **Mandatory** — this is the citation's locator: the reader sees what claim the ref backs without re-reading the source. Standard academic practice (Chicago Manual, MLA) and especially important for unpaginated web sources where the quote IS the only locator. (Clarification 2026-05-14: «посилання завжди на якийсь конкретний уривок з тексту».) (Clarification 2026-10-07: the 25 words are an orientation, not a strict limit — a passage that needs a few more words to be a faithful, self-contained locator may run over; what stays binding is that the quote is ONE passage backing the claim, not a collection.)
- **Concrete page hint** when the source has pagination (see «Mandatory page hints» below). NOT required for unpaginated single-page web articles — the verbatim quote serves as the locator there.
- Optional ≤ 80 chars of additional scope context outside the quote — but the quote alone is usually enough.

**Mandatory page hints for paginated sources.** When the source HAS pagination — PDF book, multi-chapter monograph, auction catalogue, periodical issue (each issue paginated), multi-volume Konversationslexikon (volume + page), scanned ordinance gazette, paper book — the ref body MUST carry a **concrete** page reference to the cited claim alongside the verbatim quote.

The rule applies whenever the source itself has page numbers, regardless of whether the URL exposes them. **It does NOT apply** to single-page web articles (danskmoent.dk/artikler/*.htm, lex.dk entries, Wikipedia HTML articles without print original, etc.) — those have no pages to cite; the required verbatim quote alone serves as locator.

**Cite what you read** (curator direction 2026-10-12). When a printed work was read in a web reproduction that carries no print pagination — danskmoent.dk's transcriptions of Ernst's NNÅ articles or of Galster — the reproduction is the cited source: link it (plus its archive copy), the verbatim quote is the locator, and no page is required or invented. The original publication is named as the reproduction states it («Nordisk Numismatisk Årsskrift 1948, s. 1–38»; an article range is bibliographic data here, not a locator). The reproduction's fidelity to the print is the reproducer's responsibility. The page-hint requirement stays for paginated works we read directly (a PDF / scan). The executable form is the `cite-source` skill.

Forms accepted (use whichever fits the underlying work's pagination scheme):
- `«verbatim quote» (S. 14)` — short quote + page, the canonical form.
- `Band 11, S. 890–891` — for multi-volume works name the volume + pages.
- `Kap. 4, S. 123–125` — chapter + pages when the work is chapter-based.
- `§ 5, S. 12` — paragraph + page in legal / ordinance texts.

**Approximate ranges, vague descriptors, and «irgendwo im Buch» are forbidden.** Specifically NOT acceptable: «ca. S. 14–25», «im ersten Kapitel», «ungefähr Mitte», «passim», «throughout», «зокрема в книзі». The reader who follows the ref must land on the exact line of the claim, not skim the whole work.

**Wikisource / Wikipedia exception.** If the underlying print source has page numbers, those still go in the scope note (Wikisource transcribes per-page, so «MKL 1888, Band 11, S. 890–891» applies even though the URL is a wiki page). Pure wiki-only articles (no print original) use the section anchor instead, e.g. «Abschnitt ‹Geschichte›» / «section ‹History›».

**Paper-only refs — page hints MANDATORY, no exceptions, no URL not a free pass.** A ref to an offline book / monograph / catalogue without an accompanying URL is suspect by construction: if neither you nor the user has read the physical book, citing it is dishonest. The only legitimate path for a paper-only ref to land in our bibliography is *via a digital secondary source that itself cites the paper with a specific page number*. In that case, the secondary's page citation carries over («Behrens 1905, S. NN, gem. Sieg 2018») and we record it with the page hint intact. If a secondary cites the paper source *without* a page hint, the chain is broken — that's a bad citation upstream and we DO NOT pull it into our refs. There is no «exempt because offline» tier; paper-only refs failing the page-hint rule are removed, not preserved.

**Catalogue-of-catalogues / umbrella refs are forbidden.** A single `ref{N}` listing «Stack's Bowers Part I PDF + Part II PDF + Part III PDF + Part IV PDF» is a bundle and violates the «Multi-source bundles» rule below. Each PDF / part is its own work and gets its own atomic ref when cited inline. Catalogue-level «for reference» bibliography entries that no inline `<sup>[N]</sup>` points to are dead weight — the per-claim `sources[].ref` arrays on coin entries already document citations with full part + lot + page detail, that's where the catalogue surfaces.

**Operational test before committing a ref to a long-form source.** Look at the scope-note string. Does a page reference appear as a literal number? If no — do the page-finding step now (pypdf / pdftotext / WebFetch of archive.org's djvu text / pdf-viewer MCP / Wikisource page-marker scan). Skipping it silently regresses §0 — the reader cannot verify the claim without re-skimming hundreds of pages, which means the citation has failed at its primary job.

**Forbidden inside a ref body:**
- Multi-sentence analysis, argumentation, or interpretation («establishes that …», «proves that …», «in other words: …»).
- **Long quotes** — well beyond ~25 words (a modest overrun to keep one passage intact is fine; a stack of several passages is not). The required verbatim quote (above) is sized at about 25 words to serve as locator, not evidence. Longer evidentiary quotes go in the prose where the ref is cited, with the ref pointer next to them.
- Multi-source bundles. Each source gets its own `ref{N}` entry, even if the same prose paragraph cites three of them. Inline citations stack: `<sup><a href="#ref10">[10]</a><a href="#ref11">[11]</a><a href="#ref12">[12]</a></sup>`.
- Cross-references between refs («see ref30», «contrasted with ref29»). Cross-talk goes in the prose.
- Marketing / institutional fluff («the world's largest collection insured for 500 m DKK»).

**Numbering and migration:**
- Existing `ref{N}` ids are stable. When splitting a bundled ref into atomic sources, keep the lowest existing number with the dominant source and **append the new atomic refs at the end of the file** (next free `ref{N+1}`, `ref{N+2}`, …). Never renumber existing entries — every inline `<sup><a href="#ref{N}">` in `data/v2/**` prose (`final/`, `locations/`) and `data/shared/fuesse.yml` would silently break.
- When you split a bundle, update the inline citation in the prose to a stack of the new atomic refs at the same position: a single `<sup>[35]</sup>` becomes e.g. `<sup>[35][39][40]</sup>`.
- When you trim analysis out of a ref body, the analysis usually already exists in the prose that cites the ref (the ref body was a duplicate). If it doesn't, move the analysis into the citing prose; never leave it in the ref slot.

**Why this matters.** A reader scanning the references list expects «author + title + URL» — the same thing every academic encyclopaedia and Wikipedia article does. A 600-word analysis paragraph buried in slot 35 between slots 34 and 36 is invisible to that scan and indistinguishable from prose; it should *be* prose, with the citation hanging off it. Bundled refs make footnote stacks ambiguous (which of the five sources backs *this* sentence?). Atomic refs let the reader follow the exact source that backs each claim.

### 5b. Inline-refs system (preferred for new cites, 2026-05-25+)

The legacy `<sup>[N]</sup>` numeric cites + per-page `*-references.yml` system has a structural flaw: shared content (e.g. `data/shared/fuesse.yml::<fuss>` Müntzfuß cards) renders on multiple pages, but `<sup>[N]</sup>` cite IDs resolve against EACH page's own refs file. Same N can mean different things on different pages → silent misattribution under §0. (See the 2026-05-25 Kurantdukatfod audit thread.)

**Replacement system: stable-key inline-refs.** Prose anywhere in the project can cite a source via stable-key marker:

```html
<sup>[ref:ernst-axel-kurantdukat]</sup>
```

The key is a lowercase-hyphenated identifier (`ernst-axel-kurantdukat`, `wilcke-1950-vol3-altona`, `danskmoent-c7mord-plakat-1782`, etc.). Stable identifiers — not display numbers.

The build's post-render pass (`scripts/lib/refs_pool.py::process_html`):
1. Scans rendered HTML for `<sup>[ref:KEY]</sup>` markers.
2. Resolves KEY against `data/shared/refs_pool.yml` (per-language content).
3. Numbers cites in appearance order, starting after `max(legacy <li value>)` so they sit naturally below legacy refs in the page biblio.
4. Replaces markers with `<sup><a href="#ref-pool-KEY">[N]</a></sup>`.
5. Injects `<li id="ref-pool-KEY" value="N">{content_for_lang}</li>` into the existing `<ol class="refs">` (or creates one before `</body>` if the page has no legacy biblio).

**Why this is better for ongoing work.** Adding a new cite touches ONE file (`refs_pool.yml`) for the source content + ONE place in prose for the marker. No numbering cascade — renderer assigns numbers per page. No cross-page collision — keys travel with prose. Removing a cite leaves the pool entry intact (it may be cited from other prose); no orphan-N gaps in numbering.

**Adding a new ref:**
1. Pick a stable key: lowercase-hyphenated, unambiguous (`{source-author-or-publisher}-{topic-or-document}`).
2. Add `data/shared/refs_pool.yml::<key>` with `de` / `en` / `uk` content following §5a (Wikipedia-style citation + page hint + verbatim quote if applicable).
3. Cite from prose: `<sup>[ref:your-key]</sup>`.

**Forbidden:**
- Renumbering existing keys — they are stable IDs, NOT display numbers.
- Pulling display number from key (e.g. `ref:42` is forbidden) — confusing; use semantic key.
- Inlining the SAME passage under multiple keys — **one passage = one key** (curator direction 2026-10-07). Different passages of one work (different pages of a book; different quoted sentences of an unpaginated web article) each get their OWN key with their own locator — the academic analogue is a work listed once in the bibliography and cited many times at different pages (Chicago short notes, Wikipedia `{{sfn}}`). For an unpaginated online source the verbatim quote IS the locator, so two quotes from one page are two passages, not a duplicate. Never bundle a work's passages into one entry (the former 12-quote Galster entry): the reader following «[2]» must land on the passage that backs THIS sentence. A quoted Danish (or other non-reader-language) passage is followed, in de/en/uk, by a translation in the entry's own language, marked as a translation; the da entry carries the original only.

**Migration status (as of 2026-05-25):** 18 cites migrated (entire `fuesse.yml::courantdukatenfuss` block + `data/v2/locations/denmark.yml::fuss_periods.courantdukatenfuss.hintergrund`). Remaining ~164 cites in fuesse.yml + N location-yml cites stay on legacy `<sup>[N]</sup>` system until incrementally migrated. Both systems coexist on the rendered page (legacy refs numbered 1..max, pool refs numbered max+1..max+M).

### 6. Kurantmünze vs. Scheidemünze distinction

- **Kurantmünze** (vollwertig): nominal ≈ silver content. Issued by state without (or with minor) seigniorage. Full-value money.
- **Scheidemünze** (Billon/copper): nominal > silver content. Difference = seigniorage (state profit). Circulates locally only.
- **Tarifmünze** (special case — Kronemønt 1618–1696): set by fiat to a tariff above silver value; distinct category.

In `coin.kind`: one of `kurant | scheide | tarif | gedenk`. Build script renders these into separate sub-tables within each phase (green divider for Kurant, amber for Scheide). This distinction is **mandatory**: conflating them obscures the economic logic.

**Exception — a Fuß rebuilt from members** (`data/v2/_rebuild_scope.yml`; curator 2026-10-26): its phase is ONE table, rows strictly by year (curator 2026-10-26, replacing the earlier Kurant → Scheidemünze → copper order), with no sub-table headers; only the copper rows are shaded, Scheidemünze rows are not. The `kind` stays in the data and decides only that shading. Kronemønt's tarif sub-tables are not changed.

### 7. Münzfüße are global; phases are local

- **Fuesse** (`data/shared/fuesse.yml`) are universal mathematical constructs: Cöllnische Marck ÷ N. The 9¼-Fuß is the same everywhere. Defined once.
- **Phases** are location-specific: how *this location* applied *this fuss* during *this period*. Bremen's 9¼-Fuß phases differ from Schleswig's.
- Coins reference both: `fuss: reichsdukatenfuss` (global), `phase: A` (local to the location file).

### 7a. Münzfuß description scope — SYSTEM, not specimens

> **A Müntzfuß description (or phase background, timeline bar_title, closing prose, hintergrund) documents the monetary standard as a system — never individual physical coins.** This applies to every prose surface that names the Müntzfuß: `data/shared/fuesse.yml::<fuss>.description / .closing / .pdate_label`, and the per-location `fuss_periods.<fuss>.hintergrund / .closing / .bar_title` blocks in `data/v2/locations/<loc>.yml`.

**The four canonical pillars of a Fuß description:**

1. **Origin** — what political, legal, or economic forcing brought the standard into existence. Which decree / ordinance / treaty / market pressure crystallised it. The *system-level* reason, not «coin X was struck».
2. **Role** — the function the standard served in the monetary system: prestige tier, trade currency, daily-use Kurant, Scheidemünze, accounting unit, Bancovaluta. Its relation to parallel and contemporary standards (predecessor / successor / parallel tier).
3. **Cessation** — what brought the standard to an end: a successor ordinance, monetary union, debasement crisis, jurisdictional change. The *system-level* exit, not «last coin minted by ruler Y».
4. **Cross-references** — links to the predecessor, parallel, or successor Müntzfuß, where this clarifies the place in the chronology. (Same period-correct names per the i18n rule on Müntzfuß noun-forms; never translate.)

**Forbidden inside any Fuß/phase prose surface:**

- **Auction prices** — any currency, any source, any context. **Project-wide out-of-scope.** A Müntzfuß documents a 16th-19th-century monetary standard; modern market valuations of surviving specimens do not belong in the description of the system. (User-stated 2026-05-22: «у нас ніде не варто писати про ціни з аукціонів – це точно поза скоупом».)
- **Individual specimen identifiers** — Bruun Lot N, Stack's Bowers auction-lot detail, NGC / PCGS grades, cabinet provenance, single-piece weights, single-piece mintage figures of one cataloged specimen. Those belong on the coin row that documents the specimen, in `coin.note` / `coin.sources` / `verification_note`.
- **Catalogue index numbers written into the prose** — «Hede f2h3», «Galster 131», «KM 138.2», «Sieg 102.1», a one-issue mintmaster («Mzm. Jørgen Kock»). Naming a specific catalogue entry (or its mint-master) in the description text is issue/specimen-level detail; it belongs on the coin row. The attestation still reaches the reader through the `<sup>[ref:KEY]</sup>` citation — whose `refs_pool.yml` body MAY name the catalogue number as a §5a locator — while the prose names only the standard, the ruler, the period and the fineness step. A catalogue number in the prose is forbidden; the same number inside a ref body is a correct citation. (Curator direction 2026-07-03, enforced by the `fuss-description` skill's C6 + `describe_helper.py` CATALOGUE/MINTMASTER scan. This tightens the earlier reading that treated catalogue TYPE numbers as neutral attestation — that reading holds for coin-row attestation, NOT for the system-level Fuß description prose.)
- **«Sole surviving specimen» / «unique known piece» claims tied to a physical coin** — that's a per-specimen rarity claim, belongs on the coin row. The standard itself doesn't have a survival count; specimens do.
- **«First dated coin of X» / «last coin under standard Y» framed as a specimen-level fact** — unless the claim is genuinely about the standard's origin or cessation AND it's backed by an explicit source. Specimen-level milestone claims drift into invention quickly (§0); a competing earlier specimen surfacing on Numista or in a museum catalogue silently turns yesterday's confident sentence into a falsehood.
- **Mintage figures of specific issues** — these are coin-level (one ruler-year-mint combination), not standard-level. They belong on the coin row. **Exception (curator direction 2026-10-12): a phase description (`phases[<fuss>][].description`, the «details» text of one period) MAY give the number of pieces struck in that period** (from a mint account or ordinance) — it documents the issue the phase is about. **Survivor / known-specimen counts** («N Exemplare bekannt») stay forbidden there too; the one exception is the zero case — a phase description MAY say that no specimen survives.

**Permitted in Fuß prose** (system-level claims, sourced per §5):

- The decree / ordinance year(s) and instrument names that established or terminated the standard.
- The accounting structure (fineness, weight, fractions, Cöllnische-Marck divisor).
- The political-economic role and place in the period's monetary hierarchy.
- The chronological span as a *standard*: «in force 1496-1532», not «struck 1496-1532 by Hans, then Frederik I».
- Computation attribution per §0: «errechnet aus N Stücken aus der Marck» when a derived figure is genuinely the build's own arithmetic.

**Operational test before any sentence enters a Fuß prose surface:**

1. Does this sentence describe the *standard* (origin / role / cessation / structure / relation to other standards)? If yes — keep, with citation per §5.
2. Or does it describe one or more specific coins, weights of cabinet specimens, auction outcomes, grading certificates, hammer prices? If yes — it doesn't belong here. Move the historical fact (without the specimen scaffolding) elsewhere or delete.

This rule complements §0 (no invention) and §0a (reader voice vs analyst voice): §0 forbids unsourced facts; §0a forbids project-meta language; §7a draws the line between *standard-level prose* (the Müntzfuß card) and *specimen-level prose* (the coin row). Together they keep the Müntzfuß cards as concise system-level documentation, not as galleries of celebrated cabinet pieces.

**Tool.** The **`fuss-description` skill** (`.claude/skills/fuss-description/`) is the executable form of this rule: it scores a fuss's `description` field against a 6-criterion rubric (founding · role · per-phase differentiator · no metric-fixation · every claim sourced · no specimens) → X/10, loopable until it clears a threshold (default 8+). Use it when writing or auditing any Müntzfuß description; run `describe_helper.py <fuss>` for the mechanical signal-scan. See «## Skills».

### 8. Coin placement rules (audit checklist)

Every coin must be in:
1. **The correct fuss** by its actual Münzfuß (not where it might seem to fit rhetorically). E.g., dual-denom Rigsbankskilling belong in 18½-Fuß (their Primär-Fuß), not in 9¼-Fuß even though 5 Schilling Courant = 1/12 Speciestaler.
2. **The correct chronological phase** within that fuss. First year of issue determines phase.
3. **The correct Kurant/Scheide category** within that phase.

Never shortcut this. Mis-placement has happened repeatedly and always produces confused conclusions.

### 8a. Müntzfuß disambiguation when sources don't decide

**When this rule applies — both conditions must hold:**

1. The available sources (inscription, catalogue, ordinance per §5) do not directly establish which Müntzfuß the coin belongs to.
2. The coin's year(s) fall within a window where two or more Müntzfüße were in force or could plausibly have been struck.

If sources do decide, follow §8.1 — this rule does not apply, and inventing ambiguity where none exists is a §0 violation.

**Filtering pipeline.** Apply each step in order against the candidate-fuss set; the first step that picks a unique fuss is the answer. Each step narrows the candidate set rather than producing the final decision on its own (except where stated).

1. **Metal mismatch.** Drop any candidate fuss whose metal class doesn't match the coin's metal. A gold coin cannot belong to a silver-only fuss; a silver coin cannot belong to `reichsdukatenfuss`. Bimetal pairings (e.g. Pistolenfuß-paired silver coins, Vereinsmüntzfuß silver-tier paired to Vereinsgoldmünze) are handled per the relevant fuss definition.

2. **Denomination-name mismatch.** Each fuss carries a characteristic denomination repertoire. If the coin's nominal is typical for fuss B but never appeared in fuss A, drop A. Soft signal — denomination drift across fusses does happen — but a clean nominal-name match still narrows the set quickly. Examples: «Rigsbankskilling» is characteristic of 18½-Thaler-Fuß; «Speciedaler» of 9¼-Thaler-Fuß and not 9-Thaler-Fuß; «Vereinsthaler» exclusively of Vereinsmüntzfuß.

3. **Feingewicht (when fineness is specimen-attested) — Δ-from-Soll comparison.** Compute `Δ = (specimen_Feingewicht − Soll_Feingewicht) / Soll_Feingewicht` for each candidate fuss's Soll-value at this fraction. Coins typically run slightly under the standard (specimen variance + wear); a small fraction run slightly over (rarely beyond +2%, with rare exceptions for tariff coins or high-quality cabinet specimens). The candidate with the smallest |Δ| — and an absolute Δ within roughly ±2% — is the placement.

4. **Bruttogewicht (when fineness is unknown) — pattern comparison.** Without specimen-attested fineness, Feingewicht can't be computed directly. Compare the raw weight against existing same-nominal entries already placed under each candidate fuss in this project's YAML — does the specimen's Bruttogewicht cluster with one fuss's typical band and not the other's? Use as the placement signal when the pattern is clean.

5. **Fineness hint (when known but Feingewicht-Δ alone wasn't decisive).** Each fuss has a characteristic fineness signature for a given metal (e.g. .875 silver = 9¼-Thaler-Fuß; .896 gold = Pistolenfuß; .986 gold = Reichsdukatenfuß). Use as a supporting signal alongside steps 3-4 — never alone, since fineness drift, debasement, and specimen-tolerance can disrupt the signature.

6. **Escalate to user** if steps 1-5 don't pick a unique candidate. Surface the data — coin id, year, metal, nominal, Bruttogewicht, fineness (if known), the surviving candidate fusses with their Soll-values + computed Δ — and wait for the placement decision. Do not silently assign per §0.

**Scheidemünze residual.** When the specimen's Feingewicht (or Bruttogewicht-pattern at known typical fineness) is dramatically below every candidate's Soll for a full-Kurant of that fraction (typically > 20% under), the coin is not a full-Kurant of any candidate — it's a Scheidemünze per §6. Place under the *parent* full-Kurant fuss of the period (the established standard, not a contender new fuss) and mark `kind: scheide`. This handles deliberately-debased small-change tiers (Kipper-period Doppelschillinge, post-reform billon Skilling, etc.) where specimen variance can't explain the gap.

### 9. Coin inclusion criteria (source-agnostic)

When deciding whether a coin entry belongs in a location's coin table — regardless of where it was sourced (Numista, Bruun, IKMK Berlin, Lange, MGM, hand-typed from a museum visit) — apply these five exclusions, and only these:

1. **Patterns / trial strikes** — entries whose title says `(Silver pattern strike)`, `(Gold pattern strike)`, `(Pattern)`, "Probe", "Essai", "trial strike" etc. They were not struck for circulation. Skip. **Caveat — the bare Krause `Pn*` catalogue number alone is NOT sufficient to skip:** Krause numbers unique FULL-VALUE show coins (Portugaløser, multi-Ducat gold) `Pn` too, and those stay. Rely on the title wording, not the `Pn` number; the `Pn` number is only a *gate* for the off-nominal test in item 5 (curator decision 2026-06-25).
2. **Exonumia** — medals, jetons, commemorative tokens, Tin/White-metal pieces without a denomination. They belong to separate registers, not to coin tables.
3. **Off-strike single specimens (off-metal strikes)** — `Guldafslag` (gold off-strike of a silver mother coin), `Sølvafslag` (silver off-strike of a gold mother coin), presentation strikes, off-metal proofs that share the silver mother coin's dies but were struck on a different planchet in tiny numbers (sometimes a single cabinet specimen). Hede / Bruun often catalogue these inline on the silver mother's page with a sub-Schou number («Schou 1a» beside the silver coin's «Schou 1»). They were NEVER intended for circulation; numismatically they belong to a presentation / Probekopf register, not the location's circulation-coin table. **The hallmark to recognise the case:** one (or very few) attested specimen + metal differs from the mother coin's circulation metal + appears inline on the mother coin's catalogue page rather than getting its own Hede/KM number. When this pattern fires, DO NOT add the off-strike as a separate `metal: gold` coin entry referencing the silver mother's Hede page — that's the c4h47 trap (caught 2026-05-13). The whole entry is skipped from our table; the mother silver coin stays.
4. **Duplicates and sub-variants — decided by the catalogue-index GRAPH, not by a single index difference.** A true **duplicate** is two entries carrying the **same FULL index** (both `KM 138.2`, both `Hede 39A`) for the same physical type — these collapse into ONE entry per §9a (merge every observation, never drop). But a bare index *difference* does NOT by itself make two entries distinct types: the decision needs the whole index graph (procedure below).

   **Sub-indices are sub-variants of ONE coin, not separate types.** A base index plus a sub-suffix — `KM 138.1 / 138.2 / 138.3`, `Hede 39A / 39B / 39C`, `Sieg 102.1 / 102.3` — denotes design / mint / mintmaster / die / fineness *variations within one base type*. The base number (`KM 138`, `Hede 39`, `Sieg 102`) **is** the type; the sub-suffix is the variation. Same base + different sub-suffix is a **sub-variant-to-merge** into one row, NOT a distinct type. (We tripped over this repeatedly — the old «different index = different type» heuristic was too blunt; this is the corrected rule, curator direction 2026-06-28.)

   **This is the default, not an absolute rule** (curator 2026-11-07). Sub-variants of one base number are sometimes NOT one coin: a catalogue may put different denominations under one number with letters (Hede Frederik II 7A–7G: Portugaløser, Rosenobel, 2 Dukat, Engelot, Ungersk Gylden, Guldkrone, Rhinsk Gylden), or another catalogue may separate the sub-variants on another principle and the curator chose to follow that separation. Such curator separations are recorded as `no_merges` (e.g. Hede Norge 8A–8D, 9A / 9B). A denomination difference, a metal difference, or a standing curator `no_merges` overrides the shared base; anything that rests only on the shared base is a proposal for the curator, not a settled merge.

   **Catalogues enumerate variants at different granularity, and they disagree with each other.** One catalogue may split a coin into `.1 / .2 / .3` sub-variants while another groups the very same pieces under a single number (with or without letter sub-tags), and a third assigns them unrelated base numbers (Krause numbering restarts per volume). The enumeration divergence is NOT evidence of distinct types — it is just different cataloguing granularity. Concrete: `KM 138.1–138.5` (five Krause sub-variants) ARE `Hede 39` (one Hede number with letters 39A–39G) — one coin.

   **Operational rule — build the index graph, look for a unifying catalogue.** Before declaring two candidate entries «same coin» or «different type», collect EVERY catalogue index each entry carries across ALL its sources (KM, Hede, Sieg, Schou, Dav, Lange, Fr, …) into one graph, then:
   - If **any** catalogue assigns the candidates a single base index (with or without sub-variations) → they are **ONE coin**. Merge into one entry per §9a, preserving every sub-index in list-form (`km: [138.1, 138.2, 138.3, 138.5]`, `hede: [39, 39A, 39B]`) so no provenance is lost. When the unification spans Krause VOLUMES (a Danish KM and a German KM of the same Hede coin), keep the volume provenance distinct via dict-form `km` so the two Krause traditions are not conflated (the c5h125 / c7h13 pattern).
   - They are **distinct types** (separate rows) only when EVERY catalogue assigns them distinct BASE indices that no catalogue unifies — e.g. `KM 66 = Hede 118` (1619) vs `KM 67 = Hede 119` (1619–1623): both Krause AND Hede separate them → two coins, two rows (the c4h119 case).
   - **When the graph is contested** (a catalogue is missing for one candidate, or the sources genuinely disagree on the base) → escalate to the user per §0/§8a, don't guess.

   **Caveat — same bare numeric index across different catalogue volumes is NOT automatically the same coin** (the inverse trap). Krause-Mishler numbering restarts within each country / region: `KM#75` in the «Denmark» Krause volume is an entirely different coin from `KM#75` in the «German States — Schleswig-Holstein» volume. Likewise Hede (Danish), Sieg (Danish-Norwegian), Lange (Holstein), Behrens (Lübeck) — each catalogue's numbering is internal to that catalogue. Two entries colliding on a bare numeric `km`, `hede`, `lange` etc. unify **only if** they refer to the SAME catalogue scope (same country/region in Krause; same author in the regional catalogues). When building the index graph, always pre-screen by composition + nominal + ruler + year before treating a bare-number collision as a unifying edge; if those don't line up, the «same» number is just a numeric coincidence between two unrelated catalogue volumes (which is why the graph needs a *real* unifying catalogue, not an accidental number clash).

   **Two further caveats on edge STRENGTH, both documented in `docs/SOURCES.md` §13.12.** (a) *Editions renumber.* Sieg's 2001 catalogues permuted the whole Christian VII reign, and our two suppliers of Sieg numbers sit on opposite sides of it — so two Sieg numbers ~30 apart on a Christian VII coin are the same type in two systems, not two types, and a bare agreement may be a false edge. Verified n = 25, zero exceptions. Until the residual there is resolved, **Sieg is not usable as the load-bearing key for Christian VII** — use Hede or Schou. Hede itself has 1964 / 1971 / 1978 printings with changed numbering. (b) *Catalogues are not independent witnesses.* Sieg → Hede → Schou is a derived chain (Sieg's principal source is Hede; Hede's systematics rest substantially on Schou), so agreement between a catalogue and the one it derives from is ONE reading propagated twice, not corroboration. An edge from a derived catalogue is weaker than the same edge from its source, and a mid-chain error travels downstream.

5. **Off-nominal presentation strikes** (curator decision 2026-06-25) — a piece struck so that its **stamped nominal is *much smaller* than the intrinsic value of its metal weight** (e.g. a «1 Krone» struck on a 5-ducat gold planchet: Numista titles it «5 Ducats», `value.raw` «1 Krone», KM `PnJ16`). The metal can be the very one the nominal would normally use — so this is NOT an off-metal strike (item 3); the disqualifier is the **gross nominal-vs-bullion gap**: the coin would never circulate at its stamped face value because its metal is worth far more. A presentation / show piece, out of scope.

   **Hallmark signal: «Pn» in the Krause (KM) index** — these sit under Krause pattern/presentation numbers. «Pn» is the *necessary gate* (not sufficient on its own) that, combined with the large nominal-vs-weight gap, flags the piece.

   **Direction matters — off-nominal is STRICTLY «nominal ≪ metal value»:**
   - **Scheidemünze is the OPPOSITE** — nominal **>** metal content (token small change, §6). That is normal sub-standard money and STAYS. Only the «nominal far below bullion value» direction is off-nominal.

   **Do NOT confuse with — these are KEPT, not off-nominal:**
   - **Full-value gold show coins** whose nominal IS the bullion denomination — a Portugaløser (nominal «1 Portugaløser» = 10 ducats of gold), a genuine Dukat (`value.raw` «1 Ducat»). Nominal ≈ metal value → keep.
   - **Dual-denomination / value-equivalent coins** — «¼ Ducat / 3 Mark», «1 Krone (4 Mark)», «10 Schilling Courant / ⅙ Speciesthaler». The «/» or «(…)» records two names for the SAME value, not a nominal-vs-bullion mismatch → keep.
   - **Overweight specimens, tariff coins, source-data errors** — a slightly-heavy specimen, a tariffed coin, or a wrong weight in the source is NOT off-nominal. The gap must be **large** AND the «Pn» marker present; when in doubt, keep and flag.

   Implemented in `build_numista_seed._excluded_strike_reason` as: title leading segment exactly «N Ducat(s)/Dukat» (Numista titles these by the bullion weight) + `value.raw` non-bullion + «Pn» in KM. (First caught: numista 468992.)

**Do NOT skip:**
- Multiple coins of the same denomination per ruler when they carry distinct BASE catalogue indices that **no** catalogue unifies (each distinct base type = its own row). Sub-variants of one base (`KM 138.1` vs `138.2`, unified by `Hede 39`) are NOT separate rows — they merge into one entry per item 4.
- Coins outside the currently-added time window if they fall within the location's overall historical scope. Extend the relevant phase to cover them rather than dropping the coin.
- Coins where the source lacks fineness or weight — add them with `verified: false` and let `(?)` markers render. Under-documentation is preferable to omission.

This rule was introduced after a manual import accidentally collapsed multiple KM# variants into single representatives ("one 1 Thaler John Adolphus per period"), losing typological coverage. A complete catalog ingest from any source should match that source 1:1 except for the five exclusions above.

**Which polities' coins a page shows is a separate test** (curator, 2026-10-15; full text `docs/SOURCES.md` §13.16): a hierarchical tie to Denmark (the Danish king also held that crown or duchy, or the land was a Danish fief) AND a compatible standard. A different base mark (e.g. the Stockholm mark against the Cologne mark) argues against inclusion; small parameter drift does not. Every polity added to or removed from a page is a separate curator decision.

**Applying an exclusion to a coin already in the data — the surface is `data/v2/exclusions/<entity>.yml`, and a parser filter is NOT a substitute.** Tightening a source filter (`PATTERN_RE` in a parser, an `_excluded_*` rule in a seed builder) only stops the builder EMITTING the entry. It does NOT remove one that is already in the seed: `merge_seed` deliberately preserves entries the parser no longer produces (`orphan_curated`, appended to the seed's tail) so that no filter change can silently drop curated data. So a filter-only fix re-runs the entire pipeline and changes NOTHING in the render — which reads as «the fix failed» when it behaved exactly as designed. The two changes serve different purposes and a real exclusion usually needs BOTH: the `exclusions/` entry removes the coin that is here, the filter stops a future re-harvest re-introducing it. Full procedure, including the verification that the off-strike's mother coin survives untouched: `docs/PLAYBOOKS.md` PB-12. (Learned the hard way on `dk-bruun-7396`, 2026-07-31.)

### 9a. Multi-specimen merge — preserve all data, never collapse

> **Deduplication is data merge, not data drop.** When the same coin (per §9.4 — same KM# / Hede# / Lange# / Sieg# index) appears as **multiple specimens** (two Bruun-PDF lots of the same KM in different auction parts; three Bruun lots of the same KM in different years; ucoin + Numista + museum entries for the same type) the records merge into ONE coin entry — but **every per-specimen observation that differs (weight, fineness, year, condition, mintmark) must be preserved**.

**The mistake to avoid.** Picking the "best" specimen for the canonical fields and reducing the others to a one-line mention in `note` text. The other specimens' weight observations, condition grades, mint-master initials and provenance disappear from the structured data — future sessions reading the YAML without the chat history see a single arbitrary observation and have no way to reconstruct the variance the source documented.

**The right pattern (per field):**

- **`weight_rough_g`** — list of `{value, source}` entries, one per specimen. The list grows with each new specimen; old entries are never overwritten or replaced.
  ```yaml
  weight_rough_g:
    - value: 13.26
      source: Bruun III, lot 11304 (Bruun-coll. 8149, 1842 specimen)
    - value: 13.28
      source: Bruun IV, lot 17185 (Bruun-coll. 8168, 1844 specimen)
    - value: 13.29
      source: Bruun IV, lot 17190 (Bruun-coll. 8184, 1847 specimen)
  ```
- **`fineness`** — single field, but if multiple measurements diverge meaningfully, switch to a similar list shape (or note the variance + cite the divergent source).
- **`sources`** — one entry per specimen citation (auction lot / museum record / catalogue listing). Each `ref` field carries the specimen-specific detail (collection-id, lot-no, page, year, condition, weight) so a reader can identify exactly which physical coin contributed which value.
- **Multi-year same-KM** — ONE entry with `year_label: "1842, 1844, 1847"`, `year_first: 1842`, `year_last: 1847`, `year_ranges: [[1842,1842], [1844,1844], [1847,1847]]`. Each year's specimen contributes its own weight to `weight_rough_g` and its own citation to `sources`.
- **Bruun-citation primacy** — `bruun_collection_id` / `bruun_part` / `bruun_lot_no` / `bruun_page` carry the **best-conditioned** (or earliest if grade tied) specimen as a fast-lookup anchor. Alternative specimens travel in `sources` with full Bruun-coll/part/lot/page detail in the `ref` text — losing none of the citation data, just structured slightly differently.

**Why this matters.** Catalog variance — specimen weights spanning ±0.5g for the same KM, different mintmasters' initials across years, NGC grades from VF-30 to MS-65 — is **research signal**. Numismatic scholarship lives off these variations. Collapsing them into one number forces every future researcher to re-extract the data we already had in hand.

**Operational test before committing a "merge"**: inspect the diff. For every specimen of the source you're consuming, the diff must add at least:
- one `weight_rough_g` list entry (if weight is published)
- one `sources` list entry (always, with full per-specimen citation)

If a specimen contributed neither, the merge is data-lossy — go back and add the per-specimen entries.

**This rule applies to ANY data merge across sources** — Bruun is just the current trigger. ucoin + Numista + museum entries for the same KM should similarly merge into one entry with multi-source weight/grade/diameter data preserved as a list, never collapsed to a single representative value.

**Intra-sub-variant thinning (counter-balance to over-collection).** §9a above guards against under-merging: each specimen carries a unique observation and must be preserved. The opposite failure mode is *over-collection from one resource*: when a single museum / catalogue holds many specimens of the *exact same* sub-variant, the intermediate weights between min and max contribute no additional information about the standard's variance envelope — they are noise from one source's holdings, not independent measurements. Apply the following thinning rule when both conditions hold:

1. **One coin entry has ≥5 `weight_rough_g` entries from a single resource** (IKMK / Bruun / ucoin / Numista — counted per-resource, not in total).
2. **Within that resource, those entries sub-group by published catalog index** (per the source's own classification — IKMK `literatur` field for Lange/Hede tag, Bruun `refs` for KM/Hede/Lange, ucoin `km` field with sub-suffix) **into one bucket of ≥5 specimens** sharing the same sub-variant tag.
3. **Fineness is uniform or absent across that bucket** — same `fineness` value (or no fineness recorded). If the bucket includes multiple fineness readings, do not thin: the variance is informative.

When all three hold, sort the bucket's entries by weight ascending, keep three:

  - **min** — position 0 of the sorted list
  - **middle by list position** — position `len // 2` (NOT the median value; the entry that sits at the middle index of the weight-sorted list, deterministic for tied weights via stable sort)
  - **max** — position `len - 1`

Discard the other entries along with their corresponding `sources[]` URLs. The retained three define the variance envelope; the discarded entries' specimen IDs are by-definition not numismatically distinguishing within that sub-variant (had any been distinguishing — e.g. mule, counterstamp, off-metal strike — IKMK / Bruun would have catalogued it as a separate sub-variant tag, breaking out of this bucket).

Specimens that the source itself flags as singular — mules, off-metal strikes, counterstamped pieces, hand-curated annotations like `(mule)` or `(1620 cf Lange 534)` in our existing source labels — sit in their own one- or two-entry sub-variant buckets and are NOT eligible for thinning. The bucket size threshold (≥5) protects these single-specimen variants automatically.

**Operational reuse.** Apply this thinning rule on **every** new specimen import, not only IKMK / Bruun — any time we add weight readings from a single resource (museum API, auction catalogue, online catalogue, ucoin, Numista, future sources) that crosses the threshold within one sub-variant, do the thin at import time so the YAML never carries the noise in the first place. Better to never accumulate it than to clean it up after. The maintenance script `scripts/maintenance/thin_intra_subvariant_specimens.py` encodes the canonical decisions per audit pass; the same shape — sort by weight, keep `[0, len//2, -1]`, drop the rest plus matched `sources[]` — generalises to any resource. (Codified 2026-05-09 after a 20-specimen sweep across km-46 / km-5 / km-9.)

**Same-weight duplicate (degenerate-thin sub-rule).** Independent of the ≥5-threshold rule above, a separate degeneracy can occur with as few as TWO specimens: when two or more entries from the same resource AND same sub-variant carry the **identical numeric weight** (within display precision — same value at 2 decimals for `weight_rough_g`), those entries don't add measurement signal — they're either two custodial copies of one published reading or two specimens that happen to weigh in identical at our reporting precision; either way, only one preserves all available data, the others are noise. Discard all-but-one of the same-weight duplicates plus their matching `sources[]` URLs. Choose which to keep by maximising data: the entry whose underlying source record (IKMK JSON / Bruun lot dict / ucoin URL-index entry / Numista cache) carries the most populated fields stays; ties — when records carry the same number of populated fields — break either way (no semantic difference between them at that point). Like the threshold-rule, this fires both at import time AND in audit passes; reuse the same `thin_intra_subvariant_specimens.py` shape.

**Source-data is structured, not stringly-joined.** When two or more independent sources attest the SAME numeric value (e.g. Hede and Numista both publish 28,893 g for a Speciedaler), each attestation is its own `FieldValue` entry that shares the value but carries one source label:

```yaml
weight_rough_g:
  - {value: 28.893, source: "Hede 39A"}
  - {value: 28.893, source: "Numista"}
  - {value: 28.89,  source: ucoin}
```

Never collapse multi-source attestation into a single entry with a `\n`-joined source string (`"Hede 39A\nNumista"` is forbidden). The display pipeline already groups list-form entries by rounded value, so two same-value entries collapse into ONE rendered span with both sources accumulated into the tooltip — visually identical to the joined form, structurally clean. Audit / dedup / future query tooling can iterate entries directly without parser-of-display-string kludges.

The same rule applies to `fineness[]` and `diameter_mm[]` source attribution — every list-form measurement field uses one entry per attestation. (Closed via TODO I, 2026-05-10. Migration script: `scripts/maintenance/split_multisource_weight_entries.py`.)

**Reconciliation NEVER replaces `sources` — always UNION.** When a manual final reconciliation copies fields from a seed_unified cluster after a merger run, the `sources` list MUST be unioned, NEVER overwritten: `final.sources = union(final.sources, cluster.sources)`, never `final.sources = cluster.sources`. The cluster is NOT a superset of the final's prior sources — the final may carry citations from earlier dedup folds (e.g. a `km-651-1` Bruun lot folded into `c7h13a`) or prior curator additions that the current cluster doesn't re-attest. A blind replace silently drops those (caught 2026-06-28: c7h13 lost «Bruun Part III, lot 11295» — the SOLE source for KM 651.1; a sweep then found 5 such finals). The normal absorb path is safe (`_enrich_final_entry` → `_collect_sources` unions); this rule binds the HAND-WRITTEN reconciliation path. Same union-not-replace discipline applies to `weight_rough_g`, `fineness`, `diameter_mm`, `catalog` (use the merger's `_collect_*` / `_deep_merge_catalog` helpers, or `dedup_final_foundations.fold` which already unions). Guards: `scripts/maintenance/audit_lost_citations.py` (detector + `--apply` healer; wired into `.githooks/pre-commit` Check 6, hard-block when a `data/v2/final/*.yml` is staged).

## Architecture overview

Full pipeline (Layer A source → Layer B computed → Layer C categorised → Layer HTML), schema (Pydantic models), build-script anatomy, seed pipelines, GitHub Actions deploy: **`docs/ARCHITECTURE.md`**.

**External-source data pipeline — 4 phases (mandatory, no shortcuts).** Every byte of external coin data flowing into the project from any catalogue / archive / scraped source passes through the 4-phase pipeline in `docs/ARCHITECTURE.md` §«Data pipeline — 4 phases»:

  1. **HARVEST** — `scripts/fetch_<source>.py` → `scripts/cache/<source>/*.{htm,pdf,json}` (raw, widest data, submodule)
  2. **SYNTHESIS** — `scripts/parse_<source>.py` → `scripts/cache/<source>/*.json` typed sidecars + `_parsed_index.json` (one file per source entry, broader than project scope on purpose)
  3. **SEED** — `scripts/maintenance/build_<source>_seed.py` → `data/v2/seed/<source>/<entity>.yml` (entity-keyed, filtered to project scope, Coin-schema, written natively from cache via `lib/v2_seed_writer.write_v2_seed`)
  4. **CURATED** — cross-source merge → `data/v2/seed_unified/<entity>.yml`, then fuss/phase classification → `data/v2/final/<entity>.yml`, with §9a multi-specimen merge / §9.4 dedup

Scripts drive every phase transition. **Hand-typing data into a later phase without provenance from the earlier phase is forbidden — this is exactly the §0 «no invention» rule's bypass case.** The cache-backing audit recipe (`docs/ARCHITECTURE.md` §«PHASE_AUDIT») can verify any seed file traces 100% to Phase-1 cache provenance; when adding a new source, run the audit before declaring the seed «done».

**Manual-override preservation rule** (mandatory across all phases). Curators MAY edit individual fields on existing entries (correct a fineness, fix a year_first, switch an issuing_entity, …) at any phase. Phase-transition scripts MUST preserve those edits across regenerations — never blindly overwrite curated data. The reference implementation pattern is `scripts/maintenance/build_hede_denmark_seed.py` with its `CURATED_FIELDS` allowlist + `DEEP_MERGE_FIELDS` dict-merge + `_VERIFIABLE_FIELDS` verified-wins rule + `_curation_holds: {field: "why", …}` per-entry escape hatch. Full mechanic in `docs/ARCHITECTURE.md` §«Manual-override preservation». **Every seed builder is merge-aware (verified 2026-09-12)** — not because each implements the merge, but because the shared writer `lib/v2_seed_writer.write_v2_seed` routes every per-entity write through `lib.seed_merge.merge_seed`. So a re-seed preserves `CURATED_FIELDS`, the `_curation_holds` escape hatch and `_source_errata` (both in `_PRESERVE_ALWAYS_KEYS`), and keeps orphan-curated entries verbatim. A builder that does not itself mention `merge_seed` is NOT wholesale-write — grep it for a `write_v2_seed(` call, which is what actually decides. Any NEW builder must go through that writer; one that writes its seed yaml directly would lose curation on the next regen.

**Curation rationale rule** (mandatory when adding `_curation_holds`). The `_curation_holds` field is per-entry escape hatch listing fields whose state must survive regen. Two shapes accepted (`merge_seed` reads both via `set(...)` on the keys):
- **List form** (legacy, backward-compatible): `_curation_holds: [fineness, fineness_verified]` — bare field names, no rationale.
- **Dict form (PREFERRED for new edits)**: `_curation_holds: {fineness: "Canonical Müntzfuß-anchor per §4 (Wilcke 1950)", fineness_verified: ~}` — value is free-text rationale (or `null` to freeze without commentary).

When you ADD a new hold during a curation pass, ALWAYS use dict-form with a written reason. Future sessions reading the YAML without this conversation's context need to know WHY a field was frozen — otherwise the override becomes an undocumented black-box (the «archaeological reconstruction» problem). Reasons should explain:
- What was changed (the new value or the «absent» state)
- Why the change was made (source citation, schema constraint, parser-anomaly fix)
- What would break if regen overwrote the curated value

Legacy list-form entries are not retroactively required to migrate but SHOULD be opportunistically converted to dict-form whenever the surrounding code is touched.

**Data-accumulation principle** (mandatory across pipeline transitions, user-confirmed 2026-05-18). **Pipeline phases ACCUMULATE data; nothing is silently lost.** When the cross-source merger or any phase-transition script encounters two records describing the same physical coin (per §5.2 match hierarchy), the unified output PRESERVES every distinct value across:

- **Catalog refs** (numista, hede, sieg, bruun_collection_id, lange, fr, dav, galster, friedberg, davenport, jensen_skjoldager, schive, skaare, mb, etc.) — `str | list[str]` schema; when two members carry different values, output is list-form with both preserved. Same physical coin can have multiple Numista N#s, multiple Bruun collection-ids, etc.
- **year_ranges** — UNION across members (combine + de-overlap). Hede's `[[1591, 1593]]` + Numismaster's per-year `[[1591,1591], [1592,1592], [1593,1593], [1595,1595]]` → `[[1591, 1593], [1595, 1595]]`. The richer breakdown wins.
- **weight_rough_g / fineness / diameter_mm** — multi-source lists per §9a (every reading per source preserved).
- **sources** — union (deduped by url+ref+type).
- **mint** — union (list-form if multi-mint).

**Display layer FILTERS for presentation** (one canonical name, primary catalog ref, summary year-range) — that's a render-time concern. The underlying data retains all variants for audit, future re-display, or rule refinement. The filter is configurable; the data is not.

**Scalar text fields without an established synonym list** (nominal, ruler, etc.) — top-authority wins for the OUTPUT, but conflicts MUST be surfaced in `data/v2/match_uncertainty/<entity>.yml::merge_conflicts` so the discarded variant is not silently lost from project records. Note: a synonyms list for nominal canonicalisation does not yet exist; building one is a Phase 8 consistency-pass task.

**Why this matters.** Pipeline scripts that silently overwrite when merging violate this invariant. Any data-loss case must be either: (a) fixed in code to accumulate, (b) surfaced via `match_uncertainty/` for visibility, or (c) explicitly accepted by curator decision in `merge_decisions/` / `classification_decisions/`. Silent loss is the failure mode — accumulation is the default.

Reference implementations:
- `scripts/maintenance/merge_seeds_cross_source.py::_merge_km_field` — cross-volume KM accumulation
- `scripts/maintenance/merge_seeds_cross_source.py::build_unified` — multi-source measurement lists + year_ranges union
- `scripts/lib/seed_merge.py::merge_seed` — orphan-curated preservation

`docs/HARVEST_GUIDE.md` covers Phase 1 (harvest) in depth — per-source playbooks, tool fallback chain, JS-SPA browser-state pitfalls. Phases 2-4 live in `docs/ARCHITECTURE.md`.

What a session edits by hand:

```
data/shared/fuesse.yml               # Münzfüße definitions (global)
data/v2/locations/<loc>.yml          # Per-location DISPLAY: phases + fuss_periods + timeline
                                     #   (NO coins — those are assembled from entity files at build time)
data/v2/merge_decisions/<entity>.yml         # Curator surface: cross-source coin merges / splits
data/v2/classification_decisions/<entity>.yml # Curator surface: fuss / phase / kind assignments
data/locations/<loc>-references.yml  # Bibliography sidecar (legacy <sup>[N]</sup> refs; shared with V2)
data/shared/refs_pool.yml            # Inline-refs pool (stable-key <sup>[ref:KEY]</sup> cites)
data/i18n/{ui,issuing_entities}.yml  # UI strings + entity metadata

config/theme.yml                     # Colors, typography, dimensions
templates/{landing,location}.html.j2 # Jinja2 templates
```

Coin fields are **not** hand-edited — the V2 pipeline assembles coins from
`data/v2/{seed,seed_unified,final}/<entity>.yml`; curator input is the three
decision surfaces above (+ `data/i18n/issuing_entities.yml`). See the V2
pipeline note at the top of this file.

The build pipeline is **`scripts/build.py`** + `scripts/lib/*` (read-only for normal data edits — see ARCHITECTURE.md §«Build script» if you need to modify). **`scripts/cache/`** is a git submodule (`munzfuss-harvest` private repo) holding raw + parsed fetches; the build does NOT read it — only fetchers / parsers / audits / maintenance scripts do (see «Harvest cache» below). **`site/`** is gitignored build output — never hand-edit; fixes belong in templates or data.

**Never edit `output/debug/` or `site/` manually. Always edit `data/` and rebuild.**

## Build command

```bash
python scripts/build.py                                            # all pages (~40s; V2 is the only pipeline)
python scripts/build.py --location schleswig_holstein              # single location, all languages
python scripts/build.py --location denmark,schleswig_holstein,lubeck   # multi-location (comma-separated)
python scripts/build.py --location schleswig_holstein --lang de    # single page
python scripts/build.py --debug                                    # also writes output/debug/*.json
python scripts/build.py --validate-only                            # schema validation, no rendering
python scripts/build.py --jobs 4                                   # opt-in parallel renderer (rarely helps)
python scripts/build.py --site danskmoent                          # a different published site → site-danskmoent/
```

**Site profiles.** `--site <id>` selects a profile from `config/sites/<id>.yml`
— which locations that site contains, its origin, languages, default language,
whether it has a landing grid, and its output tree. It defaults to `munzfuss`,
which is itself an ordinary profile (`all_except: []`, landing on, pages under
`/<loc>/<lang>/`), NOT a privileged default. `danskmoent` is the Danish site:
`denmark` alone, mounted at the site root, no landing. `--site` is distinct from
`--location`, which remains a PARTIAL build of one site and still suppresses the
landing rebuild. Full reference: `docs/ARCHITECTURE.md` §«Site profiles».

Two things that bind when touching this: every rendered URL comes from
`page_urls()` / `lang_url()` in `scripts/lib/sites.py` — never spell one inside a
template (a test enforces it) — and the DEFAULT LANGUAGE is `root_lang` in the
profile, never a hard-coded `'en'`. Both sites are expected to change theirs
(danskmoent → `da`, munzfuss → `de`).

### Run (re)builds and hook-bearing commits in the background — never block on them

> **Rule (user direction 2026-07-10): every full `scripts/build.py` (re)build,
> and every `git commit` whose pre-commit hook runs `build --validate-only`,
> MUST be launched with `run_in_background: true` — do NOT sit in a synchronous
> foreground wait.** A full build is ~40 s–2 min; a hook-bearing commit adds
> another ~2–3 min for the HARD-BLOCK `build --validate-only`. Foreground waiting
> wastes the session AND the foreground ~2-min Bash timeout kills the command
> mid-run (this repeatedly aborted commits before the rule existed).

`run_in_background: true` detaches the command: it keeps running across turns and
re-invokes you with a `<task-notification>` when it exits. So:

- **Build for verification** — launch it in the background; when the completion
  notification arrives, read its output file and do the verification then. Don't
  block in between.
- **End-of-turn preview auto-build (PB-11)** — launch in the background and end
  the turn; it finishes detached. The later notification is harmless.
- **Commit with the slow hook** — run `git commit <pathspec> -m …` with
  `run_in_background: true` too. Every hook protection still applies (a failed
  HARD-BLOCK check still aborts the commit). Do NOT tell the user it landed until
  the completion notification confirms it, and run only ONE background git op at a
  time — wait for its notification before the next (the shared-index race in the
  «Surgical staging» Git-safety protocol still applies).

> **NEVER put a trailing `&` inside a `run_in_background: true` Bash command.**
> The harness ALREADY detaches the whole command; an inner `&` forks the real work
> (e.g. the `git commit`) into a grandchild that (a) ESCAPES the task's completion
> tracking — the `<task-notification>` fires as soon as the wrapper's foreground
> part (echoes etc.) exits, so the task reports «done» while the real work is still
> running — and (b) for a hook-bearing `git commit`, keeps holding `.git/index.lock`
> for the full duration of its pre-commit hook (`build --validate-only`, ~2-3 min),
> so the very next git op fails with «`fatal: Unable to create … index.lock: File
> exists`». Write the plain command with NO trailing `&` and let `run_in_background:
> true` do the detaching. (Real failure 2026-07-14: a `git commit … &` inside a
> backgrounded bash orphaned the commit; it eventually landed as `4afaafd`, but a
> second commit launched meanwhile died on the lock and the orphan had to be waited
> out.) The one legitimate use of `&` is a genuine parallel-fan-out you then `wait`
> on within the SAME script — never for a git op, and never as the last token.

Foreground (synchronous) Bash is fine only for genuinely fast commands
(`--validate-only` alone when you need its result now, a single-page build
spot-check, `git status`/`git log`, the audit scripts). The moment a command is a
FULL build or a hook-bearing commit, background it.

The build renders the V2 entity-keyed pipeline (`data/v2/{locations,final}/`)
exclusively. The V1 render path (`--include-v1` / `--v1-only` flags, the
`data/locations/<loc>.yml` coin yamls, the `data/seed/` seed-merge layer)
was removed 2026-06-24 once V2 reached parity. CI deploys this same default
build; there is no longer a `/v1/` tree.

### Build-time caches — scope and invalidation

The build pipeline keeps four **process-scoped** caches in
`scripts/build.py` to avoid re-parsing ~12 MB of V2 YAML on every
location render (without them a full build is ~3× slower):

- `_V2_FINAL_CACHE` — `data/v2/final/<entity>.yml` parsed dicts
- `_V2_SEED_CACHE` — `data/v2/seed/<source>/<entity>.yml` flattened seed list
- `_V2_UNIFIED_CACHE` — `data/v2/seed_unified/<entity>.yml` parsed dicts
- `_V2_ABSORBED_SEED_IDS_CACHE` — derived absorb-chain set (function of
  the three above)

**Scope: per-process module globals.** They populate lazily on first
call and stay through the process. Each new `python scripts/build.py`
invocation starts with empty caches — your YAML edits are picked up.

Verified via empirical test (commit `0feccaa` body): mutating
`data/v2/final/<entity>.yml` between runs produces a different
rendered HTML hash; restoring the file returns to baseline. There is
no disk cache of BUILD STATE, no shared-memory layer — those four are
purely Python module globals. One disk cache does sit underneath them:
`lib/yaml_cache.py` (`output/yaml_cache/`, gitignored) keeps parsed YAML
keyed by the SHA-1 of each file's TEXT, so an edited file is always
parsed afresh and an unchanged one is unpickled instead; the build, the
merger, absorb and the pre-commit checks share it. `MUNZFUSS_YAML_CACHE=0`
turns it off; deleting the directory is always safe.

**Read-only contract.** Callers MUST treat cached objects as
read-only. The `_resolve_dict_fields_per_location` path uses
`{**old, ...}` spreads and dict comprehensions so cached dicts never
get mutated downstream. If you add a new consumer that touches the
cached structures, copy first (`dict(c)` / `list(lst)`) before
mutating — otherwise you corrupt cache state for every subsequent
location render in the same process.

**One known limitation** — relevant only to **long-lived processes**
that import `scripts/build.py` and call `_load_v2_*` multiple times
across YAML edits (test suite re-running fixtures, hypothetical
watcher daemon, REPL session). In those scenarios the cache won't
notice the YAML edit until the process restarts. To force-invalidate
without restarting:

```python
import build as bld
bld._V2_FINAL_CACHE = None
bld._V2_SEED_CACHE = None
bld._V2_UNIFIED_CACHE = None
bld._V2_ABSORBED_SEED_IDS_CACHE = None
```

For the actual CLI build (`python scripts/build.py`) this never
comes up — every invocation is a fresh process.

### Preview lifecycle

The Claude Preview MCP serves a live preview against the rendered output. Two operational rules govern Claude's interaction with it; both are documented in **`docs/PLAYBOOKS.md` PB-11 «Preview-mode lifecycle»**:

- **Auto-build at end-of-turn** — when preview is running AND this turn modified a build-trigger file (`data/**`, `templates/**`, `scripts/build.py`, `scripts/lib/**`, `config/theme.yml`, `assets/**`), run `python scripts/build.py` once before ending the turn. PB-11 §«Auto-build at end-of-turn» has the full trigger-file list + detection heuristic.
- **Never call `preview_stop` unilaterally** — the user owns the preview lifecycle. Explicit-permission phrasings («stop / restart / перезапусти превʼю» that names the preview AND a stop / restart action) authorise the call; «refresh / reset» do NOT. The «restart implies stop» rule is scoped strictly to restart phrasings. PB-11 §«Stop / restart — never unilateral» carries the full rule.
- **HARDENED 2026-05-22 — preview stays running until the user says otherwise, in this chat, with the explicit action word.** Anything ambiguous («maybe we should restart preview to see X», «I'll handle preview», «preview seems stuck», a stack trace from the preview tool, a build error that the preview would surface, etc.) does NOT authorise a stop. The DEFAULT is leave-running. Even when «restarting preview» would visibly improve the iteration loop or fix an apparent staleness, Claude must NOT stop on its own initiative — instead surface the situation to the user in chat and let them say «stop / restart». Auto-build per the rule above is still required; auto-stop of the preview process is forbidden.

## Git workflow

- **main** = source of truth. Every push triggers GitHub Actions → build → deploy to Pages.
- **Feature branches** for larger changes (new location, template rework).
- **Commit messages**: conventional prefixes — `data:` (YAML changes), `schema:` (model changes), `template:` (render changes), `build:` (script logic), `docs:`, `fix:`.
- **Commit messages MUST be in English only** (subject + body), regardless of the language used in the chat conversation. Project communication may be in Ukrainian, but git history is English-only.
- **A commit message with backticks / `$` / apostrophes → write it to a file and use `git commit <pathspec> -F <msgfile>`, never `-m "…"`.** The harness eval-runs Bash, so zsh command-substitutes backticks (`` `id` ``) and `$(…)` / `$VAR` inside a double-quoted `-m` string; a body that wraps a code identifier in backticks aborts the commit with `(eval): parse error` and leaves the tree dirty — and a `… | tail` pipe hides the failure behind `tail`'s exit 0. Writing the message to a scratchpad file and committing with `-F` reads it verbatim (no shell parsing), and also handles apostrophes (`d'or`, `Stack's`) + newlines. `-m '…'` (single quotes) fixes backticks but breaks on those apostrophes, so it is NOT the general fix. Reserve `-m "…"` for short, metacharacter-free one-liners. After ANY backgrounded commit, confirm it landed via `git log -1` / `git status`, not the piped exit code.
- Commit small, commit often. YAML diffs are readable.

### Commit cadence + push permission (operational rule)

> **Commit at every atomic task boundary.** When a discrete task finishes — a bug fix lands, a prose passage is rewritten, a new field is added, a research finding is integrated — create a commit immediately. Do not let modified files accumulate across multiple unrelated tasks; that turns the eventual commit into an archaeology problem and destroys reviewable history.
>
> **What counts as «atomic»:**
> - One logical change with one clear motivation (e.g. «fix Mark Sch.-H. Courant fraction», «add Krone formal-standard sourcing», «rewrite kronemont_fine bar_title»).
> - Touches one or a few related files. If a single change spans 6+ files across unrelated subsystems, it's probably 2-3 atomic tasks bundled together — split.
> - Builds cleanly on its own (`python scripts/build.py --validate-only` passes).
>
> **End-of-task procedure (build → atomic commits → handoff / SOURCES § 13 / daily note updates → push reminder)**: `docs/PLAYBOOKS.md` PB-8 «Session lifecycle» § «Session end».
>
> **Never push autonomously** — pushes go to public Pages and need explicit user approval. End the response with a one-liner like «N commits ready locally — `git push` when ready.»
>
> **Push permission grant.** A request from the user to push — phrased as «пуш», «push», «git push», «push it», «запуш», or any equivalent that names the push action — counts as explicit permission to push to `origin/main` for that turn. No follow-up confirmation is required; run `git push` and report the resulting refspec range. The push permission is per-turn and per-request — it does not pre-authorise future pushes elsewhere in the session.

### Surgical staging under a shared working tree (Git safety protocol)

> **This rule binds EVERY session that runs `git commit` — interactive
> chat sessions, the hourly harvest routine, any cron / automated run.
> Not just the harvest routine.** Multiple Claude sessions routinely
> operate in the SAME working tree at once (interactive editing +
> background harvest cron + V2-pipeline work). They all share ONE
> `.git/index`. That shared index is the trap.

**The failure mode (observed 2026-05-30, commit `2bfa76b`).** Session A
runs `git add <A's files>` — those files now sit in the shared index.
Before A commits, session B runs `git add scripts/cache && git commit -m
"…"`. B's **bare `git commit` commits the ENTIRE index** — A's staged
files get swept into B's commit, mislabelled and undocumented. A
harvest cache-pointer bump thereby bundled an unrelated session's
in-flight `data/v2/final/*` + `scripts/maintenance/*` edits.

**Why the obvious guards don't fully protect.** «Never `git add -A`» +
«stage by explicit path» stop a session from *staging* others' files —
but they do NOT stop a **bare `git commit` from committing files
another session already staged**. «Re-check `git status` before commit»
is racy (TOCTOU — files can be staged between the check and the commit).

**The rule — commit with an explicit pathspec, always:**

```bash
# New / untracked files (e.g. fresh cache JSONs) — add THEN commit the
# SAME explicit paths. The pathspec on `git commit` is the race-proof
# part: it commits ONLY those paths, ignoring whatever else is staged.
git add path/a path/b && git commit path/a path/b -m "…"

# Already-tracked path (e.g. the scripts/cache submodule pointer) — no
# add needed; pathspec-commit alone:
git commit scripts/cache -m "…"
```

**Forbidden (all commit the whole shared index → sweep parallel work):**
- bare `git commit -m "…"` (no pathspec) — commits everything staged.
- `git add . / git add -A / git add -u` — blanket-stage.
- `git commit -a` — auto-stages every tracked modification.

`git commit <pathspec>` commits only the named paths from the working
tree and leaves every other index entry untouched (still staged for the
other session). It is race-proof regardless of what else is dirty or
staged. This is the canonical «Git safety protocol» referenced by
`docs/HARVEST_ROUTINE.md` §0.8 and `docs/PLAYBOOKS.md` PB-10.

**If a bundle happens anyway** (a commit captured files you didn't
intend), do NOT amend — split it with the self-recovery in
`docs/HARVEST_ROUTINE.md` §0.8 (`git reset --soft HEAD~1` → un-stage →
re-commit each set with its own pathspec + message).

**Architectural note.** A per-session `git worktree` (separate index)
would eliminate the shared-index race at the root, but our `scripts/cache`
submodule makes multi-worktree support costly to maintain — so
pathspec-commit is the in-place discipline we use instead.

### Script directory layout

Three tiers under `scripts/` picked by recurrence pattern (active build path / lifecycle-bound utilities / throwaway scratch). Tier definitions + decision tests for new scripts: **`docs/CONVENTIONS.md` §«Script directory layout»**. Per-script inventory of the maintenance tier: **`scripts/maintenance/README.md`**.

## Harvest cache

`scripts/cache/` is a git submodule (private repo `munzfuss-harvest`). The build pipeline does NOT read it — only fetchers / parsers / audits / maintenance scripts do. Pages deploys are unaffected (CI doesn't pull the submodule).

- **Research ORIGINALS (PDF, ALTO XML, archive scans) are NOT in the submodule** (since 2026-11-25): they live in the research library outside git, `~/munzfuss-library/` (`LIBRARY_ROOT`, override `MUNZFUSS_LIBRARY_DIR`), under the same relative path as before (`fogtman/d1/…pdf`). `scripts/cache/_library_manifest.yml` records each (sha256, origin URL when known, release-asset backup in the private repo `munzfuss/munzfuss-library`). Read one through `lib.originals.original()` or `library.py path <rel>` (both still accept the old `scripts/cache/<rel>` spelling found in older notes); restore a missing one with `library.py fetch <rel>`; a NEW original goes in with `library.py add <rel> [--url …]` + `library.py backup` — never `git add` (the harvest pre-commit refuses PDF / ALTO / scans / files > 20 MB). Text layers, page maps and parsed data stay in the submodule. Plan and history (the harvest history was rewritten without the originals; old superproject commits resolve the cache only from the local mirror `~/munzfuss-harvest-archive-2026-11-25.git`): `docs/plans/research_library_split.md`.
- **First clone on a new machine, build doesn't need the submodule, what workflows do need it**: `docs/ARCHITECTURE.md` §«Harvest cache (submodule)».
- **Committing harvest changes — the submodule-first-then-bump-pointer dance + symptom diagnosis when `git status` shows `modified: scripts/cache (new commits)`**: `docs/PLAYBOOKS.md` PB-10 «Committing harvest cache changes».
- **Building a NEW harvester (per-source fetcher + parser + seed builder + cache shape)**: `docs/HARVEST_GUIDE.md` — canonical reference capturing the patterns established during §AZ (Bruun + Wilcke + danskmoent.dk Galster + Numista HTML + NumisMaster MC_NNNNN), the tool fallback chain, common pitfalls (Python urllib em-dash UA encoding, Numista API-vs-HTML routes, harness bash sleep restrictions, JS-rendered SPA discovery via Chrome MCP), per-source playbook (URL patterns + data-shape + parser-quality benchmarks), and decision tree for picking the right access strategy. Read this BEFORE adding a new source so the next session doesn't re-discover what's already figured out.

## Data editing workflow

Coins are not hand-added — they flow through the V2 pipeline (harvest → seed →
merge → classify). A typical edit is one of:
  - **Display / prose**: `data/v2/locations/<loc>.yml` (phases, fuss_periods, timeline)
    or `data/shared/fuesse.yml` (Müntzfuß definitions).
  - **A coin's fuss / phase / kind**: an assignment in
    `data/v2/classification_decisions/<entity>.yml`, then
    `scripts/maintenance/absorb_seeds_into_final_v2.py --entity <e> --apply`.
  - **A cross-source merge / split**: a decision in
    `data/v2/merge_decisions/<entity>.yml`, then the merger + absorb re-run.

Then:
1. `python scripts/build.py --validate-only` locally to catch schema errors
2. Optionally `python scripts/build.py --location schleswig_holstein --lang de` to preview
3. Commit (atomic, pathspec per the Git-safety protocol)
4. GitHub Actions rebuilds and deploys (~1 min) on push

**Editing a data YAML from a SCRIPT — always through `scripts/lib/yaml_io.py`.**
Never a bare `yaml.safe_dump`, never a hand-rolled `ruamel.yaml.YAML()`, never
a bespoke line-editor written for the occasion. The project's YAMLs are
emitted by several serializers at different widths and sequence offsets;
round-tripping one through the wrong config silently reformats the WHOLE file,
so a one-field edit lands as a multi-thousand-line diff that buries the change
and costs the next session the same discovery. `yaml_io` detects the family
from the path and hands back the right serializer:

- **one field on a coin, by id** → `yaml_io.edit_coin_field(path, coin_id,
  field, value)`. Line-based, no round-trip, the rest of the file byte-for-byte
  untouched. This covers most one-off fixes; reach for it first. In
  `data/v2/final/` `id` is NOT an entry's first key (`fuss` … `issuing_entity`
  sit above it), so never locate a coin by «its `id:` line onward» in your own
  code — use `yaml_io._coin_block_bounds`. Before `91449fd` (2026-10-06) that
  exact mistake inside `edit_coin_field` rewrote the NEXT coin's field.
- **genuinely structural** (insert / remove / reorder entries) →
  `yaml_io.load()` / `save()`, which round-trip with the file's own settings.
- **a line you write yourself** → render it with `yaml_io.canonical_lines()`,
  so the line you insert is the line the serializer would have produced. A
  hand-written line that the family's width would fold differently does not
  break anything today — it raises the file's round-trip residual, which is
  the next session's spurious diff. That is how `fuesse.yml` went from 0 to
  614 residual lines in a single session (2026-09-20).

The full rule, the family table and the reasoning: **`docs/CONVENTIONS.md`
§«Programmatic edits»**. The pre-commit hook's Check 9 enforces the one
invariant that matters — a commit may not RAISE a file's round-trip residual
— so the debt cannot grow silently again.

## i18n policy

Strategy A (inline): each translatable field is a `{de: ..., en: ..., uk: ...}` object in YAML.

**Every wording edit goes into ALL language fields at once** (curator direction 2026-09-29: «обовʼязково, всі правки мають бути у всіх мовах»). When the curator asks for a change quoting one language — usually `uk` — make the equivalent change in every language field of that text (`de`, `en`, `uk`, `da`) in the same edit, without asking, and say so in the reply. A change that reaches only the quoted language leaves the pages out of step. Instrument and standard names keep their §2 tier-1 form in every language. Supported fields: `title`, `description`, `note`, `verification_note`, boilerplate texts.

Non-translated fields (global identifiers):
- Catalog references (KM#, Hede, Sieg, Bruun-lot) — never translated
- `nominal` — kept as literal inscription (Danish/German/Latin); translation is in `note` if needed
- Mint names, ruler names — use standard academic spellings, identical across languages
- **City names in prose — the form of the power that ruled the city at the time** («чия влада того й назва», curator 2026-10-13), identical in every language field: Malmø, København, Roskilde, Flensborg, Gottorp, Skien under the Danish crown; Lübeck, Hamburg, Worms under the Empire. Regions and states ARE translated (Шлезвіг, Гольштейн, Данія). Apply it to text being written or revised; existing prose elsewhere is converted only when that text is worked on.
- Münzfuß names in technical form (`9¼-Fuß`) — displayed identically across languages
- Numbers — localized by formatter, not translated per-row

**Rule: NEVER translate coin denominations or Müntzfuß names in formal denomination references** — the «Rechnungs- und Kursbindungen» / «Розрахункові та курсові звʼязки» / «Accounting and exchange links» block, Grundwerte rows that name a specific denomination as the subject of a metric (e.g. «Feingewicht Vereinskrone»), structured key/value pairs, table column headers, etc. In those formal slots the period German / Latin / Danish form stays intact across DE / EN / UK.

**Müntzfuß (-Fuß / -fod) standard names are stricter still — they NEVER translate, in ANY context** (formal block, flowing prose, headings, alike). «Reichsdukatenfuß» stays «Reichsdukatenfuß» on every page; «Kurantmøntfod» stays Danish; «9¼-Thaler-Fuß» stays the same compound. This is one tier above the denomination rule.

**For coin denominations in flowing historical prose (description, hintergrund, closing, phase narrative), localised forms are acceptable** — «67 дукатів з повної Кельнської марки», «as trade gold, Hungarian and Venetian ducats also circulated», «угорські, венеційські й турецькі дукати того ж стандарту». The strict period-form rule applies to the formal accounting / specification slots, not to every single occurrence of the noun across the artefact. When the same denomination appears both in a Rechnungsfraktionen block (formal) and a description paragraph (prose) on the same page, the formal block uses the German period form and the prose uses whatever reads naturally in the target language.

This includes (non-exhaustive):
- **Coin denominations**: Thaler, Reichsthaler, Gulden, Kreutzer, Batzen, Pfennig, Heller, Groschen, Mariengroschen, Schilling, Sechsling, Dreiling, Marck, Mark, Skilling Danske, Kroneskilling, Krone, Dukat, Friedrichsdor, Pistole, Vereinsthaler, Vereinsmünze, Vereinsdoppeltaler, Doppelkrone, Conventionsthaler, Couranttaler, Speciedaler, Rigsdaler, Rigsbankdaler, Rigsbankskilling, Mark Banco / Marck Banco, Pfund Banco, Schilling Banco, Pfennig Banco, Sterntaler, Blutdollar — and any variant compound (e.g. «1 Reichsthaler Sch.-H. Courant», «1 Marck Courant», «½ Reichsthaler»).
- **Müntzfuß / standard names**: 9-Thalerfuß, 9¼-Thalerfuß, 10½-Thalerfuß, 12-Thalerfuß, 14-Thalerfuß, 18½-Thalerfuß, 30-Thalerfuß, 24-Guldenfuß, 24½-Guldenfuß, 52½-Guldenfuß, 45-Guldenfuß, 20-Guldenfuß, 10⅔-Pfund-Banco-Fuß, Reichsmüntzfuß, Reichsdukatenfuß, Konventionsfuß, Vereinsmünzfuß, Reichsgoldmünzfuß, Graumannscher Müntzfuß, Lübischer Müntzfuß, Hamburgischer Banco-Fuß, Altonaer Banco-Fuß, Burgundischer Fuß, Zinnaischer Müntzfuß, Schleswig-Holsteinisch Courant, Schillingfuß, Rigsbankdalerfuß, Bancovaluta, etc. — and any synonym written as a `-Fuß` compound.
- **Institutional / ordinance names**: Hamburger Bank, Altonaer Bank, Schleswig-Holsteinische Speciesbank, Königliche Münze zu Altona, Wiener Münzvertrag, Münchener Münzvertrag, Dresdener Münzvertrag, Reichsmünzordnung, Forordning, Müntzconvention, Bankordnung — proper nouns of period institutions and decrees. **These names are §2 tier 1**: this list is their canonical spelling, they carry whatever form their sources print, and the §2 tier-3 house-style table never applies to them (nor does any re-spelling, in any language).

What that means in practice: a UK reader sees «1 Thaler = 24 Gute Groschen», not «1 талер = 24 хороших гроші». An EN reader sees «1 Thaler Specie = 60 Schilling S.-H. Courant», not «1 Specie thaler = 60 Schleswig-Holstein Courant shillings». Quantifiers, common verbs and connective prose ARE translated normally; only the period-correct numismatic noun stays.

The exception remains the small set of explicitly-translated UI labels in `data/i18n/ui.yml` (column headers, button captions, section titles like «Rechnungsfraktionen» / «Accounting fractions» / «Розрахункові фракції»). Those are user-interface chrome, not numismatic content.

UI strings (column headers, navigation, buttons) live in `data/i18n/ui.yml`.

## Anti-patterns to avoid

> Many of these are restatements of §0–§9a above; keep this section for the patterns NOT covered there. Items related to source invention (§0), silent rounding (§3 precision conventions), and the verification marker (§4) belong upstream; do not duplicate.

1. **Mental reframing of user requests.** If the user says "don't change X", don't change X even if a "better" change seems obvious.
2. **Fixing YAML in one place while leaving equivalent issue elsewhere.** E.g., don't rename KM# 82's nominal without checking KM# 42.1 for the same pattern.
3. **Leaving HTML hand-edits in site/.** site/ is regenerable. If the fix belongs there, it belongs in the template or data.
4. **Proposing a coin-merge without checking metal/composition first.** When suggesting that a ucoin/Numista entry is the same coin as an existing base entry (i.e. fold-as-alt), **metal must be a hard filter** before nominal/year/weight overlap. Two coins of the same denom + year + ruler but different metals (gold vs silver, billon vs copper) are NEVER the same type — they're related issues at most. Pre-screen scripts that match by year + denom token overlap will produce false positives if they ignore composition; always include the metal field in the comparison output and flag mismatches as automatic disqualifiers, not «similar candidates worth checking». Same applies to fineness mismatches beyond ~2 %, which usually flag a different Krause sub-variant — but note that a sub-variant is still ONE coin per §9.4 (sub-indices are variations of one base type). The fineness mismatch means it is not a *trivial automatic* same-coin fold; whether the two sub-variants unify into one entry is the §9.4 index-graph curator decision, not a mechanical pre-screen merge.
5. **Writing «cf. X» or «X-unlisted» refs into catalog index columns.** A «cf.» reference (`KM-cf. 15`, `Lange-cf. 264a`, `lange: cf. 445`, `KM-unlisted (cf. 136)`) points at a similar OTHER coin, not at the entry's own catalogue index. A bare «-unlisted» entry (`KM-unlisted`, `Fr-unlisted`, scalar `lange: unlisted`) is a negative claim that this coin is NOT in catalogue X — equivalent to just not citing X. Neither belongs in `catalog.km / hede / sieg / lange / fr / dav / others`. When the cf-relation is historically load-bearing (Bruun's auction quote names it as the nearest comparable type), keep it in `note` prose framed as «closest-related reference is X (cf.)» — never as a positive catalog field for THIS coin. Per V2_DECISIONS D31 the merger filters cf-form + unlisted-form values at ingest so no future seed re-introduces them; if you encounter either shape in a catalog field anywhere, it's a regression — strip it and check why the filter missed it.
6. **Writing mintmaster initials into the `mint` field.** Mint column = mint city/cities (`Altona`, `Kopenhagen`, `Glückstadt`). Mintmaster initials live in the dedicated `mintmaster: str | None` field, NEVER as a parenthetical suffix on mint (`mint: "Altona (FK VS)"` is forbidden; `mint: "Altona"` + `mintmaster: "FK VS"` is correct). Same applies to list-form mint: `[Altona (VS), Kopenhagen]` → `mint: [Altona, Kopenhagen]` + `mintmaster: "VS"`. Per V2_DECISIONS D32. Parens containing DIGITS (`(.1)`, `(.2, .3)`, `(683.1 M)`, `(683.2 IC)`) encode catalog-sub-variant or mintmark — a SEPARATE issue, not yet cleaned up; leave those alone for now.

## Checking your work

Before committing:
```bash
python scripts/build.py --validate-only   # schema OK
python scripts/build.py                    # builds successfully
# open site/schleswig_holstein/de/index.html in browser — spot check
git diff data/                             # sanity check on changes
```

Tests are **`unittest`** — pytest is not installed. Runner, the two
conventions every file here follows, and what is worth a test at all:
**`tests/README.md`**. A live-corpus test takes ~2 min; background it.

```bash
.venv/bin/python -m unittest discover tests -v
```

After non-trivial changes, run the project-health dashboard:
```bash
.venv/bin/python scripts/audit_health.py --fast
```
Reports schema validation, per-location coin counts, seed state, cache freshness, prose lint, i18n consistency, TODOs, git state, specimen-thinning candidates. See «Project audit tooling» below for the full audit suite.

## When to ask the user

- Ambiguous coin provenance, multiple plausible catalog entries
- Conflicting sources on fineness
- Whether a new variant deserves its own row or a note on existing row
- Translation calls for specialized numismatic terms in UK (Ukrainian numismatic vocabulary is sparse)

Never invent translations for technical German numismatic terms without confirming with the user.

For the **preview lifecycle (stop / restart) rule**, see «Preview lifecycle» above and `docs/PLAYBOOKS.md` PB-11 — preview-stop is governed by a dedicated rule, not by the «ask when in doubt» reflex.

## Prior work (context)

This project began as iterative research in claude.ai chat. Three legacy HTML artifacts (Schleswig-Holstein, Pan-German Münzfüße overview, Lübeck coin catalog 1749–1810) preserved the early analytical content; the build never consumed them directly. Their data has been fully migrated into the V2 YAML pipeline, so the `reference/` directory was removed during the V1 teardown (2026-06-24) once V2 reached parity.

- **`docs/DECISIONS.md`** — specific analytical decisions (e.g. why KM# 73 Stapelholmer Schanze is classified as 1698-reduced, why Bremen's 1840 silver Münzfuß reconstruction uses 71/72 fineness, etc.).
- **`docs/GLOSSARY.md`** — German / Danish / Ukrainian numismatic term mappings.

## Tools and resources

Per-source quirks, access policies, URL patterns, and known-issues log live in **`docs/SOURCES.md`**. Highlights:

- **Numista** (`en.numista.com`) — `docs/SOURCES.md §1.1`. Two strictly separate access modes: bulk via API v3 only (see «Numista API budget» rule below); ad-hoc single-page verification via Chrome MCP fine. §13.1 carries known-issues quirks.
- **IKMK Berlin** (`ikmk.smb.museum`) — `docs/SOURCES.md §8.1`. JSON endpoint pattern + bulk-fetch workflow.
- **Bruun PDFs** (Stack's Bowers L. E. Bruun Collection, 4 PDFs) — `docs/SOURCES.md §1.3` + §13.3 known-issues.
- **Hede / Wilcke / NNUM** (via danskmoent.dk) — `docs/SOURCES.md §2 + §3` + §13.4 known-issues.
- **MGM Münzlexikon, Bobzin, lex.dk, Wikipedia** — `docs/SOURCES.md §6` (encyclopaedic web sources).
- **Paper-only** (Lange 1908/12, Sieg-Møntkatalog, Storgaard 2001, Aagaard) — `docs/SOURCES.md §4 + §5`.

The **«Quick reference matrix» at `docs/SOURCES.md §0`** maps each common research task (find a Hede page, verify a Krause KM#, look up a Stempelvariante, etc.) to the right source.

### 9b. Seed ids are the only stable handle — never measure a re-flow by unified/final id

Of the three V2 id layers, exactly one is stable. A **seed id** (`dk-hede-c7h8`, `dk-tid-70716`, `kmk-625271`) never changes. A **unified id** is `unified-<top-authority member>` per V2_PIPELINE §5.2, so it RENAMES the moment a merge decision adds a higher-authority member — `unified-dk-bruun-7749` becomes `unified-dk-hede-c7h8` while describing the very same coin. A **final id** follows the unified. Any before/after comparison keyed on unified or final ids measures with a ruler that changes length during the measurement, and reports coins as «lost» that merely moved into a renamed class.

**The traversal is `scripts/lib/v2_index.py` — import it, never re-derive it.**
`seed_unified[].composed_of` holds SEED ids while `final[].composed_of` holds
UNIFIED ids (and, on older entries, seed ids directly). The same field name
means a different layer at each level, and a probe that asks the wrong map does
not fail — it returns an empty answer that reads as a finding. `V2Index.load()`
resolves both shapes, and `.seed()` / `.by_unified()` RAISE `LayerError` on a
layer mismatch instead of missing quietly. Pinned by `tests/test_v2_index_layers.py`.
This rule exists because the prohibition below was not enough on its own: 55
files across `scripts/` walk `composed_of` by hand, and in one session
(2026-08-25) five fresh probes reported «0 of 14 077 kmk seeds reach final» and
«0 of 166 coins relocated» — both pure key mismatch, both wrong.

**Use `scripts/maintenance/trace_coin.py`** — `why <seed-id>` answers «why is this value what it is» (§0b-1, run it before calling a value wrong); `trace <seed-id…>` answers «where is this coin now» (seed file, unified class, final, entity, fuss/phase, source count); `snapshot` + `diff` do a seed-keyed before/after over a re-flow and separate REAL losses (seed vanished, final lost, fuss/phase changed, sources dropped) from expected churn (entity move, class rename). Do not hand-roll this in a shell heredoc: three separate ad-hoc versions in one session (2026-07-29) each produced a confident and wrong loss report, twice from a silent `dict.get(k, default)` fallback that turned a lookup miss into plausible nonsense instead of an error.

**Verify at the END of the chain, against a COMMITTED baseline, and read the diff.** A parser change is not verified at the parser; a seed change is not verified at the seed. Four measurements failed in one session (2026-08-01) — a truncated cache field (`body_excerpt` is `body[:600]`), a resolution scoped to one entity's `seed_unified` while cross-entity members live elsewhere, a `trace_coin` snapshot taken with seeds updated but `seed_unified`/`final` stale, and a one-line merge change whose 872-line damage was visible only in the diff. Every one had the same shape: **the comparison baseline was not what the author assumed**. Prose alone does not fix this — §0b already demanded verification from real data and all four happened anyway — so the discipline is mechanical: **`scripts/maintenance/verify_reflow.py`** diffs `data/v2/final/*.yml` against `git HEAD` (a baseline that cannot be half-applied or truncated), classifies each change as a gain or a loss, and exits 1 on any loss; it is wired into `.githooks/pre-commit` Check 7 as a hard block whenever a final yaml is staged. **A DELIBERATE removal is recorded, never bypassed — and «deliberate» means agreed with the curator in chat first:** present each value you intend to remove, why it is wrong, and the source that shows it; only after the user's explicit «так» / «погоджую» may it be recorded (same discipline as `_source_errata`, §4). A removal you merely believe is right is not deliberate. Once agreed: when a fix removes a wrong value from final (a filename token read as a catalogue number, half of a split citation, a borrowed mint), add an entry to `data/v2/_recorded_removals.yml` — `{seed: <seed id that carried it>, kind: field, field: <register>, dropped: [<value>], reason: …}` (or `kind: thinning` for a whole §9a-thinned coin, or `kind: declassify` per seed when the curator takes a coin's fuss away — Check 7 also blocks, keyed by SEED, any seed that was in a classified final at HEAD and now sits in `seed_unsorted`, which is how a class rename or a Hede sub-letter split used to drop a classification unseen) — and commit it with the data. Check 7 excuses exactly that one value and still blocks everything else. Whole coins removed from the render go to `data/v2/exclusions/` (§9, PB-12) instead. `git commit --no-verify` is not the answer to a Check-7 block. `trace_coin.py snapshot` now refuses a half-applied tree outright. Note also that committing seeds WITHOUT re-running merge+absorb leaves HEAD in a state where the seeds imply a re-flow nobody has performed — Check 6 and Check 7 both key on a staged `final/`, so neither can catch that; re-flow before you commit the seeds.

**Two re-flow traps that make an error look fixed or make it stick** (learned 2026-10-06):

- **A change to shared pipeline code is measured on EVERY source's values, not on the source you are fixing.** `lib/v2_seed_writer.py`, `lib/mint_registry.py`, `lib/catalog_codes.py`, `lib/seed_merge.py`, the merger and absorb serve all sources. A fix to the writer's nominal handling measured on the KMM cache alone cut NGC nominals on another entity (`f304044` → `0362060`). Before committing, run the old and new function over the distinct values of every seed (and the relevant caches) and list each result that differs — the count must equal what you intended.
- **Re-flow from HEAD's `final` / `seed_unified`, never over a previous run's output, while you are still iterating a fix.** `nominal`, `fuss`, `phase`, `kind`, `ruler`, `mintmaster` are foundation-immutable in absorb, and verification flags OR-merge with the value the final already stores — so a wrong value written by an earlier, faulty run survives the corrected run and looks like the fix did nothing (or, worse, like it worked when it did not). `git checkout -- data/v2/final data/v2/seed_unified`, then merge + absorb, then measure.

**Never report a loss from an exploratory script alone.** `audit_lost_citations.py` (citations) and `audit_curation_loss.py` (field-level curation) are the dedicated auditors. When a hand-written check disagrees with them, the hand-written check is wrong until proven otherwise — resolve the contradiction BEFORE stating anything as fact. In exploratory analysis code a missing key must raise, not default; a fallback that fabricates a plausible value is worse than a crash, because it ships as a conclusion (§0b).

### 9c. «Опрацьовуємо наступну стопу» = the Fuß joins the rebuild-from-members list

When the curator says a Fuß is next — «опрацьовуємо / розбираємо наступну
стопу», «беремось за стопу X», «переходимо до стопи X» — that ALWAYS means:
its finals are to be rebuilt from their members, discarding what the old
self-union kept (stale citations, values no member gives, a hand-written
`promoted_to`, an inferred flag), and the Fuß is added to
`data/v2/_rebuild_scope.yml` once its review is accepted (curator
2026-10-24). It is never a prose task or a one-off look at the finals. The
procedure is the `fuss-rebuild-review` skill (re-flow with the Fuß in scope,
comparison with `main` by seed id, field by field and on the rendered page in
every language, the curator's verdict, the scope file, the plan log
`docs/plans/per_fuss_rebuild.md`). A Fuß outside the list keeps the
self-union, so a fix that a Fuß needs reaches its finals only when the Fuß
is in the list.

## Project audit tooling

Four scripts cover the project's mechanical-quality checks. Use them at session start (`audit_health.py`), at session end (`audit_prose.py` / `audit_i18n.py`), and continuously via the pre-commit hook.

- **`scripts/audit_health.py`** — one-shot project-health dashboard with 9 sections (build / data completeness / per-location coin count / Hede seed state / cache freshness / prose lint / cross-lang i18n / TODOs / git). Run `.venv/bin/python scripts/audit_health.py --fast` for a ~5 s «morning briefing» before starting multi-step work; drop `--fast` for the full build-validation pass. `--json` for machine-readable; `--section A,B,C` to slice.
- **`scripts/audit_prose.py`** — single-language linter for CLAUDE.md §0a / §0z / §2a / §2 / §0b violations across `data/**/*.yml` rendered-prose surfaces. `--rule '§N'` / `--language X` / `--location <NAME>` / `--staged` filters; `--json` output.
- **`scripts/audit_i18n.py`** — cross-language consistency detector for DE/EN/UK triples. Catches missing translations, citation-count mismatches, catalog-ref divergences, length-ratio extremes, and the Müntzfuß-name-translation trap.
- **`scripts/maintenance/trace_coin.py`** — seed-keyed coin locator + re-flow diff + curation-provenance. `trace <seed-id…>` for «where is this coin now»; `snapshot` / `diff` around a merge+absorb re-flow to separate real losses from id churn (see §9b — the ONLY sanctioned way to measure a re-flow); **`why <seed-id> [--field N]`** for «which curator decision made this value what it is» — mandatory before calling any value wrong, per §0b-1.
- **`.githooks/pre-commit`** — seven checks, run only when the commit touches the relevant files: (1) `build.py --validate-only` HARD BLOCK; (2) `audit_prose.py --staged` HARD BLOCK on ERRORS, advisory on warnings (promoted 2026-09-03 once §W took the corpus to 0 errors — the error tier is §0z/§0a role-3 leaks and §2a fabricated non-words, none of which has a legitimate use; the WARNING tier will NOT be promoted, because all of §2 lives there and §2 tier 3 is house style, which by its own wording is never grounds to refuse a commit); (3) `audit_i18n.py` advisory; (4) `audit_v2.py --quick` (I1/I2/I3/I5/I8) HARD BLOCK on staged `data/v2/**`; (5) `validate_decisions.py` structural + `--check-members` (member-resolution) HARD BLOCK on staged `merge_decisions/**`; (6) `audit_lost_citations.py` HARD BLOCK on staged `final/**`; (7) `verify_reflow.py` HARD BLOCK on losses against HEAD on staged `final/**`. **Install once per clone via `./scripts/install_hooks.sh`** — sets `git config core.hooksPath .githooks`. Bypass per-commit with `git commit --no-verify`. See `.githooks/README.md` for what blocks and why.

## Skills (executable procedures)

Project skills live in `.claude/skills/<name>/SKILL.md` (version-controlled — the `.gitignore` un-ignores `.claude/skills/`). Invoke via the Skill tool / `/<name>`. They are the EXECUTABLE form of recurrent procedures (the prose lives in `docs/PLAYBOOKS.md`); prefer them over re-deriving a flow by hand — they bake in the guards learned from real failures.

- **`v2-merge-coins`** — merge OR split coins in the V2 pipeline via `merge_decisions`. Use for «роби мердж», «це over-merge», «почисти orphan-и». Enforces the two guards that prevent the recurring failures: (a) the **§9.4 over-merge gate** — `merge_helper.py graph <entity> <ids>` flags candidates with NO shared catalogue base (merged on ruler+nominal+year alone — the gottorp KM33/Lange274b class); (b) **seed-id resolution** — `merge_helper.py resolve <entity> <id>` maps any render/final/foundation id to the SEED id a `merge_decision` requires. Members are SEED ids OR a bare Hede code (the merger's `_expand_member` expands `dk-hede-c4h112` → `c4h112a/c4h112b`, grouping them so a `no_merges` never blocks the within-coin pair — NEVER re-point a bare Hede code to a flat sub-variant list). Covers the foundation-reset trap (a curated `km-NN-…` final whose stored catalog re-grabs a member after a split). Executable form of PB-1.
- **`v2-audit`** — READ-ONLY pipeline health review. Use for «перевір пайплайн», «є over-merge десь?», «health check». Orchestrates: member-resolution (`validate_decisions.py --check-members`), the **over-merge scan** (`merge_helper.py scan <entity>` — proactively finds the gottorp class instead of by chance), `audit_v2.py` invariants, `audit_lost_citations.py`, `audit_health.py`. Surfaces findings + routes each to its fix; it never edits data. Remediation is `v2-merge-coins`, not this skill.
- **`fuss-description`** — write / revise / SCORE a Müntzfuß description (`data/shared/fuesse.yml::<fuss>.description`, de/en/uk) against a fixed **6-criterion rubric → X/10**, loopable until it clears a threshold (default 8+). Use for «оціни опис стопи», «напиши/перепиши опис стопи», «покращ опис стопи до 8+». The rubric is the executable form of §7a (system-not-specimens) + §0 (no invention) + §5 (sourcing) + §0z (reader voice): C1 founding (how/why/by whom) · C2 role/function · C3 per-phase differentiator · C4 no metric-fixation (metrics live in Grundwerte) · C5 every claim sourced · C6 no specimen mentions. Helper `describe_helper.py <fuss>` surfaces candidate violations (bare metrics, specimen intrusions, uncited claims, unresolved refs) — candidates, NOT verdicts; the score is agent judgment after source-verification (§0b). **Never invent to raise the score** — an unsourceable fact stays a labelled gap and caps the score.
- **`research-dossier`** — write, extend, and SCORE a `docs/research/<topic>.md` dossier against a fixed **6-criterion rubric → X/10**, loopable (default threshold 8+). Use for «створи документ про цю стопу», «напиши дослідницький документ», «онови досьє», «оціни повноту документа». Executable form of `docs/research/README.md` + §0 / §0b / §0b-1 / §5a / §0z: C1 scope + exclusions stated · C2 parameters complete per period (a gap the sources cannot fill is written as a gap, never inferred) · C3 every change tied to a **dated, named instrument** · C4 provenance chains named (who reproduced whom — the Galster-rework-of-Wilcke class; derived catalogues are not independent witnesses) · C5 open questions listed WITH what would settle each · C6 figures independently recomputed and our own data inventoried against the source. Helper `dossier_helper.py <path>` surfaces candidate violations. SCORE is READ-ONLY. Same hard rule as `fuss-description`: **never invent to raise the score** — an unavailable parameter stays a labelled gap.
- **`reading-marker`** — put / change / remove a curation mark on one measured reading: «(!)» erroneous, «(*)» suspect, «(§)» template. Use for «познач як підозріле», «це помилкове / шаблонне значення», «додай (*) / (!) / (§)». The mark goes on the SEED reading of the publishing source (never on final — absorb erases it), rendered via `yaml_io`, then merge + absorb; pre-commit Check 10 (`audit_curation_marks.py`) verifies it reaches final. Not for «(?)» (`*_verified: false`) and not for replacing a value (`_source_errata`).
- **`merge-candidate-table`** — READ-ONLY. Build a field-by-field comparison table between a coin RECORD under examination (📍) and its merge CANDIDATE(s) (🎯) BEFORE executing a merge. Use for «порівняй ці монети», «побудуй таблицю порівняння», «таблиця мердж-кандидатів», «record vs merge-candidate», «is this the same coin as». Marks each field ✅ match / ⬜ missing (record just poorer — NOT a disqualifier) / ❌ conflict (a real ❌ on a verified field kills the merge), names the **load-bearing catalogue key** that justifies the merge per §9.4 (never nominal+ruler+year alone — that's the over-merge trap), sub-index-in-range counts as ✅ (Schou 3 ∈ 3-4), and lists source links for both sides clearly separated (📍 record vs 🎯 candidate). The read-only evidence step that feeds a curator verdict; hands off execution to `v2-merge-coins` (same-entity or cross-entity). Never edits data.
- **`record-diff-table`** — READ-ONLY. A DIFFERENCE table between two coin records at any layer and revision (a final on `main` vs the working tree, two finals, a seed vs a final): four columns — field · A · B · comment/proposal — one row per field that differs, sources compared by URL only (the `ref` label ignored). Use for «побудуй таблицю порівняння», «таблиця відмінностей», «що змінилось у цьому записі». Helper `diff_table.py <spec-A> <spec-B>`. For a merge verdict use `merge-candidate-table` instead.
- **`fuss-rebuild-review`** — review one Müntzfuß for the per-Fuß rebuild from members (`data/v2/_rebuild_scope.yml`, plan `docs/plans/per_fuss_rebuild.md`), or bring a `seed_unsorted` coin into a Fuß already reviewed. Use for «розбери стопу», «переходимо до стопи X», «порівняй стопу з main», «переведи монету з seed_unsorted у стопу». Re-flow from HEAD with the Fuß in scope, compare every final with `main` by seed id and field by field — sources by URL AND by label — and on the rendered `t/<fuss>.html` in every language of every site, explain each difference, curator verdict, scope file, plan log, commit. Helper `fuss_compare.py {data|build-base|page}`.
- **`cite-source`** — create, fix or AUDIT a citation: the `refs_pool.yml` entry AND the `<sup>[ref:KEY]</sup>` marker / quoted passage in the prose. Use for «додай посилання», «процитуй джерело», «перевір посилання / список джерел», «додай архівну копію», «додай переклад цитати». One place for every citation rule: one passage = one key (no overlapping quotes), verbatim quote ~25 words, page hint for paginated works, a translation after every quote not in the field's language (pool `(dt.: / transl.: / перекл.: / overs.: «…»)`, prose bare `(«…»)`; da keeps a Danish quote untranslated), original titles untranslated, no «Verbatim:» label, a Wayback copy beside every web link (find it via the Wayback UI — the API is often 429; Save Page Now only with the curator's yes), fixed per-language formulae, four languages in lock-step. Helper `cite_helper.py` lints keys, a Fuß's prose (`--fuss`), a rendered section (`--page … --section …`), and shows who cites a key (`--usage`).
- **`coin-note`** — write, change or move a coin's Note (the Note column) in `data/v2/notes/<entity>.yml`, keyed by seed id (D54). Use for «напиши / перепиши Note», «скороти нотатку», «додай до Note монети». Encodes the curator's Note rules: only what the sources say about THIS coin (the period / Fuß / town in general goes to the period description), legend and images and likeness to other types in the Note, datings in the year tooltip, no reference to another coin's Note (repeat instead), citations via `cite-source`, four languages together, then re-flow and check the page.
- **`coin-exclusion`** — exclude a record from the render via `data/v2/exclusions/<entity>.yml` (PB-12). Use for «виключи», «виключи як undocumented stub», «прибери цей запис KMM». Picks the right block — `exclusions:` (`id: kmk-<n>`, whole seed) vs `specimens:` (`kmm: <n>`, one object inside a multi-object seed, guarded: never strips a weighed / photographed object or a coin's last source, so a lone record there changes nothing) — then re-flows and checks the coin left final.
- **`kmm-triage`** — READ-ONLY usefulness triage of the KMM (kmk-*) records inside one Müntzfuß before a clean-up: category 1 (no index, weight or image) = undocumented-stub candidates, 2.1 / 2.2 (index only, given by another source or unique, ranges counted), 2 (weight or image only), 3 (two of three), 4 (all three). Use for «почисти kmk / KMM записи в стопі», «некорисні kmk записи», «категоризуй записи KMM». Helper `kmm_triage.py --fuss <id>`; exclusions and merges only on the curator's verdict.
- **`add-source-work`** — bring a printed work (PDF) into the harvest cache and the corpus search: duplicate check, download, text-layer check (a scan without OCR indexes empty), plain-text extract, PDF → printed page mapping read from the running heads, `_corpus.yml` record, index rebuild + test search, cache commit then pointer bump. Use for «збережи цю працю до нас», «додай PDF у кеш / корпус», «зроби текстову копію для пошуку», «чи є в нас ця книга». Helper `add_work.py {dupes|fetch|inspect|extract|offsets|entry|verify}`. Citing the work afterwards is `cite-source`.
- **`fuss-cite-audit`** — READ-ONLY audit of EVERY citation of one Müntzfuß on one location page: timeline row, heading, card, everything in «details» (background, instruments, phase descriptions, closing) and the Note of each coin in the fuss's table (coin `sources` column excluded). Use for «запусти аудит всіх цитат стопи X на сторінці Y», «перевір посилання в розділі стопи». Languages come from the site profile (danskmoent `da/de/en/uk`, munzfuss `de/en/uk`), never a fixed list; citation counts are compared per surface across those languages; data-side language gaps (silent fallbacks) are listed; coins are the build's own `_assemble_v2_location` selection. Per-key rules are `cite-source`'s (`cite_helper.lint`) — this skill adds the boundary, `--verbatim` quote check against the cache, and a `--claims` map for the sentence-vs-passage judgment. Fixes go back through `cite-source`. Helper `fuss_cite_audit.py --fuss F --location L`.

## Tool fallback chain — never stop on first failure

When one tool returns 403/blocked/empty, **escalate to the next tier** rather than giving up. Do not report «source X is blocked, can't verify» until you have tried the entire chain. The user has explicitly asked Claude to remember this and use the next tool when one fails.

**Tier 0 — the local corpus, before any web tool.** Most sources this project cites are already harvested in `scripts/cache/` and indexed for full-text search: `.venv/bin/python scripts/kb/kb.py build` (once per session), then `kb.py search "<words>" [--kind source|literature|catalogue|register|web|dossier] [--work <id>]`; `kb.py works` lists what is indexed. A subject that may stand in a work of another language (Danish / German / Low German / Latin): add `--xl`, and give the equivalents it reports missing with `kb.py term add` (README §«Cross-language search»). The project's own dossiers (`docs/research/**/*.md`) are in the same index as kind `dossier` (since 2026-11-04): a hit there is what an earlier session already established and which keys it rests on — read it first, then the source it cites; a dossier is never itself cited. Old spellings and OCR slips fold; hits give work, printed page, file and line — open the file and quote from it, never from the snippet. A figure from a table, or an author / attribution from a contents page or caption, is checked with `kb.py page <pdf> <n> --mode layout` first (the PDF is read from the research library); when the OCR of a hit looks doubtful, look at the original page itself: `kb.py image <work> <printed page> [--volume V] [--crop x0,y0,x1,y1]` renders it to a PNG and prints the path — the indexed text is plain pdftotext, which can interleave columns (`scripts/kb/README.md` §«Second text layer»). Recipe for researching a Fuß: `scripts/kb/README.md`. No hit ≠ no source (handwritten scans, paper-only works and uncached web pages are not indexed) — then continue with the web chain below.

**A useful source found on the way and not held — propose saving it** (curator 2026-12-14). When research turns up a work, volume, scan or article that helps and is not in the corpus (`add_work.py dupes` first), name it in the same reply — link, size, what it gives — and propose to save it; on the curator's yes, or when he already said so for the task, run `add-source-work` (library + extract + `_corpus.yml`). A source only read online is lost to the next session's search.

**For fetching public web content (preferred order — cheapest first):**

1. **WebSearch** — for finding URLs and broad topical hits. Cheap, fast, no rate limits in practice. Good for «does X exist» / «what's the URL of Y».
2. **WebFetch** (Anthropic-built) — single URL → small-model summary. Good for short pages with a focused question. Often blocked by aggressive bot defences (Numista returns 403, NGC returns 403).
3. **Apify rag-web-browser** (`mcp__Apify__apify--rag-web-browser`) — Google search results + targeted page scrape. Bypasses some 403s by fetching through Apify infra. Numista *sometimes* works here, often returns 403 too. Useful for getting Markdown of a single known URL even when WebFetch fails.
4. **Chrome MCP** (`mcp__Claude_in_Chrome__*`) — real Chrome browser via the user's extension. Bypasses **all** bot defences because it's an actual logged-in browser session on the user's machine. Heaviest tool (real browser, batched actions, screenshots) — use last, but never forget it exists.
5. **Ask the user** — if all four tiers fail, ask the user to paste the page HTML / Markdown / a screenshot directly into chat. Do not silently abandon the verification. Phrase it precisely: «`<source-name>` page `<URL>` still won't load through any tool I have. Could you open the page in your browser and paste the relevant section here?»

**For PDF content** (Bruun Part II, Wilcke I/II, NNUM articles, danskmoent.dk PDFs):

Use the **pdf-viewer MCP** (`mcp__pdf-viewer__display_pdf` to open, then `mcp__pdf-viewer__interact` to navigate / search / get_text / get_screenshot). Accepts both local file paths and HTTPS URLs. Most efficient for: searching by lot number across a 356-page Bruun catalogue, extracting Hede tables, getting a specific page screenshot for cross-reference. If the PDF tool is unavailable in this session, fall back to: WebFetch on a direct PDF URL → ask the user to provide the relevant page text.

**Pattern for browser automation via Chrome MCP:** always batch actions with `browser_batch` (the runtime gives a system-reminder if you don't). Sequence: `list_connected_browsers` → `select_browser` → `tabs_context_mcp(createIfEmpty: true)` → then a single `browser_batch` with `[navigate, get_page_text]` per URL. For multi-page comparisons, one `browser_batch` per URL keeps the round trip count low. Per-source access policies (some sites have site-specific rules — e.g. Numista catalogue pages are OK to open via Chrome MCP for ad-hoc verification but bulk extraction is API-only; ucoin.net catalogue pages are OK with low-volume + attribution but user-pages are not) live in the «Tools and resources» section above and in `docs/SOURCES.md`; defer to those before invoking Chrome MCP for any specific source.

**Project-context note for access decisions:** this is a **non-commercial scholarly numismatic register** — that classification matters when evaluating whether a source's ToS / scraping framework permits our use. Most «is scraping legal» analyses distinguish commercial scraping (resale, ad-monetised replication, competitive intelligence) from non-commercial research scraping (academic / educational, with attribution, low volume); we sit firmly in the second category. When weighing a source's access policy, default-assume our use is on the more-permitted side of that line, and call it out explicitly in source notes (`docs/SOURCES.md`) when the source's framework hinges on the distinction.

**General principle:** when a tool fails, the next sentence in your response should *not* be «I cannot verify». It should be «trying tier N+1». Only report «cannot verify» after the whole chain — including asking the user — has been exhausted.

## Numista API budget — ASK before bulk-fetching (May 2026 only)

> **Time-scoped rule: applies through May 2026 only.** Re-evaluate at the
> start of June 2026 — the user's monthly Numista quota resets and the
> rule may be relaxed or dropped. If today's date (see `# currentDate`
> in this file's context) is past 2026-05-31, ask the user whether this
> rule still stands before applying it.

The user is on a **rate-limited Numista API plan** (200 calls / 24h on the free tier; in May 2026 the user explicitly noted the remaining monthly budget is scarce). Calling `https://api.numista.com/v3/...` consumes that quota.

**While this rule is active: before issuing more than ~5 Numista API requests in a session, STOP and ask the user.** Phrase it as a budget request, not a fait accompli, and propose alternatives. Example:

> «Для класифікації 70 коінів треба ~140 Numista API викликів (search + type fetch). У тебе ліміт квоти. Альтернативи:
> (a) Обробити лише 10 пріоритетних KM# і пропустити решту
> (b) Витратити квоту і прийняти ~140 запитів
> (c) Відкласти до наступного reset-у квоти
> Як вирішиш?»

**Never silently burn the quota.** Even if the script is technically correct and the data would be useful, the user needs to make the budget call. Cached requests in `scripts/cache/numista/<nid>.json` are free to re-read — only LIVE API calls count. So always check the cache first, and only ask permission for the new fetches.

The same principle applies to any other paid/quota'd resource you might integrate later (e.g. authenticated APIs, paid scraping services) — but those have their own scope and timeline; this specific rule is May-2026-bound.

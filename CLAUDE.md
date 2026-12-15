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
> **V2 entity-keyed pipeline** is the production coin-data pipeline (`docs/V2_PIPELINE.md`, `docs/V2_DECISIONS.md`); the curator never edits coin fields by hand, only the decision surfaces; which layer a change belongs to is fixed in `docs/ARCHITECTURE.md` §«Layers». Full note → `.claude/rules/coin-data-pipeline.md`.

> **Where the rest of the rules live.** Sections marked «→ rule file» keep their number here as an anchor with a one-line essence; their full text is in `.claude/rules/<file>.md`, which Claude Code loads automatically when a matching file is read or edited (`coin-data-pipeline.md` — `data/**`, `scripts/maintenance|lib/**`, tests; `prose-and-citations.md` — `data/**/*.yml`, `docs/research/**`; `harvest-cache.md`; `build-internals.md`). **Before work in one of those areas that touches no matching file first** (a script that edits data, web research that will end in a citation), read the rule file. The essence lines are a reminder, never a substitute.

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

→ rule file `.claude/rules/prose-and-citations.md`. In rendered prose: no project meta, no «we / our», no modelling decisions or process artefacts; the only allowed self-reference is computation attribution («errechnet aus …»). First person inside a verbatim quote is the source's voice.

### 1. What's on the coin vs. what's calculated

> **Only what is literally inscribed on the coin goes in the `nominal` field. Calculated equivalents, historiographical nicknames, and secondary rechnerische Äquivalenten go in `note` (Bemerkung).**

Examples:
- Coin inscription `*VIII* SKILLING DANSKE` → `nominal: "8 Skilling Danske"`. NOT `"8 Skilling Dansk (= 4 Skilling Lybsk = 1/12 Speciedaler)"`. The equivalents go in `note`.
- Coin inscription `MONNO GLVCKSTAD · XVI · E·REIC· HS·DA` → `nominal: "1/16 Reichsthaler Holstein-Dänisch"` (matching the legend). NOT `"1/16 Speciedaler"` (modern classification).
- `Rigsort` is a historiographical nickname — does NOT appear on the coin — goes in `note`.
- Pre-1841 Rigsbankskilling: legend is `*16* REICHS=BANK SCHILLING`, single-inscribed. Post-1841 (after Forordning 18. Dez. 1841): dual-inscribed. Do not conflate.

### 2. German orthography — source form first, period register as house style

→ rule file `.claude/rules/prose-and-citations.md`. Tier 1: a name, quotation, title or URL keeps the source's form, untouchable — including the Danish name of a Danish decree in every language (and the German name of an imperial law). Tier 2: a -Fuß / -fod name is one string in all languages. Tier 3: our own DE connective prose prefers the period register (Müntz-, biß, Thaler …) — a recommendation, warning at most.

### 2a. Academic register (mandatory in all four languages: DE, EN, UK, DA)

→ rule file `.claude/rules/prose-and-citations.md`. Formal, written, scholarly register in DE / EN / UK / DA: no colloquialisms, intensifiers, conversational wording, editorialising, personified sources («джерела мовчать» → «у джерелах не засвідчено»), vague hedging; no non-words («stope»); test every uk calque of a German term (the «прягеа» / «Реймсько-» trap), see `docs/GLOSSARY.md`.

### 3. Precision conventions

→ rule file `.claude/rules/coin-data-pipeline.md`. Store the source's literal value, never round in YAML. 5-decimal Feingewicht in text (trailing zeros dropped); coin tables keep the build's fixed decimals. `=` exact, `≈` ≤ 0.1 %, `Kurs` a decreed rate.

### 3a. `year_label` field — plain decimal years only

→ rule file `.claude/rules/coin-data-pipeline.md`. `year_label` holds plain decimal years / ranges / lists only — no «(?)», «ca.», «ND», Roman numerals or parentheses; year uncertainty is `year_verified: false`; «~» and «1379/81» only via curator-approved flags.

### 4. Unconfirmed data marker `(?)`

→ rule file `.claude/rules/coin-data-pipeline.md`. An estimated / unsourced value carries `<field>_verified: false` (renders «(?)»); flip to `true` only when an identifiable source prints that value — one source suffices, a neat fit does not. `Coin.uncertainty` says why (hedged vs inferred). Verified wins over unverified in every merge; source years are never truncated. **Adding or editing a `_source_errata` needs the curator's explicit «так» in chat; the default for a wrongly printed value is the «(!)» mark.**

### 5. Source hierarchy

→ rule file `.claude/rules/prose-and-citations.md`. Authority: coin inscription > museum catalogue > auction-catalogue introduction > MGM > Numista / ucoin > Wikipedia > secondary literature. Scan `docs/SOURCES.md` §13 before re-diagnosing a source quirk. **A web-sourced fact gets its bibliography entry AND its inline citation in the same change, while the source is still open.**

### 5a. Reference-style — bibliographic only, Wikipedia-style

→ rule file `.claude/rules/prose-and-citations.md`. Bibliography only, Wikipedia-style: one source per entry, a verbatim quote of ~25 words as locator, a concrete page for every paginated work, no analysis, no bundles, no cross-refs; cite what you read. Executable form: `cite-source` skill.

### 5b. Inline-refs system (preferred for new cites, 2026-05-25+)

→ rule file `.claude/rules/prose-and-citations.md`. New citations use `<sup>[ref:KEY]</sup>` resolved from `data/shared/refs_pool.yml`; keys are stable, one passage = one key.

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

→ rule file `.claude/rules/prose-and-citations.md`. A Fuß / phase description documents the standard as a system (origin, role, cessation, cross-references) — no specimens, auction prices, catalogue numbers in the prose, single-issue mintages or survivor counts. Executable form: `fuss-description` skill.

### 8. Coin placement rules (audit checklist)

Every coin must be in:
1. **The correct fuss** by its actual Münzfuß (not where it might seem to fit rhetorically). E.g., dual-denom Rigsbankskilling belong in 18½-Fuß (their Primär-Fuß), not in 9¼-Fuß even though 5 Schilling Courant = 1/12 Speciestaler.
2. **The correct chronological phase** within that fuss. First year of issue determines phase.
3. **The correct Kurant/Scheide category** within that phase.

Never shortcut this. Mis-placement has happened repeatedly and always produces confused conclusions.

### 8a. Müntzfuß disambiguation when sources don't decide

→ rule file `.claude/rules/coin-data-pipeline.md`. Only when sources do not decide the Fuß: filter by metal → denomination → Feingewicht Δ (≈ ±2 %) → Bruttogewicht pattern → fineness signature → ask the curator. Far below every Soll = Scheidemünze of the parent Fuß.

### 9. Coin inclusion criteria (source-agnostic)

→ rule file `.claude/rules/coin-data-pipeline.md`. Exclude only patterns / trial strikes (by title, not by a bare `Pn`), exonumia, off-metal strikes, true duplicates and off-nominal presentation strikes. Sub-indices of one base are one coin by default — decided on the catalogue-index graph across all registers, not by a single index difference. A coin already in the data leaves the render only through `data/v2/exclusions/` (PB-12, `coin-exclusion` skill).

### 9a. Multi-specimen merge — preserve all data, never collapse

→ rule file `.claude/rules/coin-data-pipeline.md`. A merge accumulates: one `weight_rough_g` / `sources` entry per specimen and per source, never a joined source string; thinning only by the per-resource ≥ 5 rule (min / middle / max) and the same-weight rule; reconciliation always UNIONS `sources`, never replaces.

## Architecture overview

→ rule file `.claude/rules/coin-data-pipeline.md`. Pipeline HARVEST → SYNTHESIS → SEED → CURATED (`docs/ARCHITECTURE.md`); hand-typing data into a later phase is forbidden. Every seed builder writes through `lib/v2_seed_writer.write_v2_seed`, which preserves curation; a new `_curation_holds` is dict-form with a reason; pipeline phases accumulate and never silently drop a value.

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

→ rule file `.claude/rules/build-internals.md`. The build's YAML caches are per-process (plus a content-keyed disk cache); every fresh `scripts/build.py` run sees every edit. Cached objects are read-only.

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

→ rule file `.claude/rules/harvest-cache.md`. `scripts/cache/` is the private harvest submodule (not read by the build). Research originals (PDF, ALTO, scans) live in `~/munzfuss-library/` via `library.py` / `lib.originals` — never `git add`. Commit the cache first, then bump the pointer (PB-10).

## Data editing workflow

→ rule file `.claude/rules/coin-data-pipeline.md`. Coins are never hand-added or hand-edited: edit display prose (`data/v2/locations/`, `fuesse.yml`) or a decision surface, then re-flow. **Edit a data YAML from a script only through `scripts/lib/yaml_io.py`** (`edit_coin_field`, `load` / `save`, `canonical_lines`).

## i18n policy

→ rule file `.claude/rules/prose-and-citations.md`. **Every wording edit goes into all language fields at once.** Coin denominations keep their period form in formal slots (localised forms are fine in flowing prose); -Fuß / -fod names never translate anywhere; city names take the form of the power that ruled the city then; regions and states translate.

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

→ rule file `.claude/rules/coin-data-pipeline.md`. Seed ids are the only stable handle; traverse `composed_of` with `scripts/lib/v2_index.py`; measure a re-flow with `trace_coin.py` and `verify_reflow.py` against HEAD, re-flowing from HEAD's final / seed_unified. A deliberate removal is agreed with the curator first and recorded in `data/v2/_recorded_removals.yml`.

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

→ `audit_health.py --fast` at session start; `audit_prose.py` / `audit_i18n.py` for prose; `trace_coin.py why | trace | snapshot | diff` for coins (§0b-1, §9b); `.githooks/pre-commit` runs the hard-block checks (install once: `./scripts/install_hooks.sh`). Full description: `docs/ARCHITECTURE.md` §«Project audit tooling».

## Skills (executable procedures)

→ Project skills (`.claude/skills/<name>/SKILL.md`) are the executable form of recurrent procedures and carry the guards learned from real failures — prefer them over re-deriving a flow. The skill listing shows each one's triggers; the index with helpers is `.claude/skills/README.md`.

## Tool fallback chain — never stop on first failure

→ Never stop on the first failing tool. **Tier 0: the local corpus** — `scripts/kb/kb.py search` (`--xl` across languages; dossiers are indexed as kind `dossier`; check a doubtful OCR with `kb.py page` / `kb.py image`). Then WebSearch → WebFetch → Apify rag-web-browser → Chrome MCP → ask the curator to paste the page; PDFs via the pdf tools. A useful source not held → propose saving it in the same reply (`add-source-work`). Full text and per-source policy: `docs/SOURCES.md` §«Tool fallback chain».

## Numista API budget

The curator's Numista API plan has a call quota. Because of it, calling the Numista API (`https://api.numista.com/v3/...`) without the curator's explicit permission in chat is forbidden. Cached responses in `scripts/cache/numista/` cost nothing to read.

---
paths:
  - "data/v2/**"
  - "data/locations/**"
  - "data/shared/**"
  - "data/i18n/**"
  - "scripts/maintenance/**"
  - "scripts/lib/**"
  - "scripts/build.py"
  - "scripts/parse_*.py"
  - "scripts/fetch_*.py"
  - "tests/**"
---

# Coin data and the V2 pipeline

> Moved verbatim from `CLAUDE.md` (2026-12-15) to load only with matching files; section numbers are unchanged, so «CLAUDE.md §N» references resolve here. Same authority as CLAUDE.md.

## V2 entity-keyed pipeline (from the CLAUDE.md header)

> **V2 entity-keyed pipeline — the production coin-data pipeline.** Plan/reference: `docs/V2_PIPELINE.md`; canonical decision journal (every architectural decision with rationale + code locations): `docs/V2_DECISIONS.md`. A 4-phase fully-automated flow keyed by **political entity** (not display location): HARVEST → SYNTHESIS → SEED (`data/v2/seed/<src>/<entity>.yml`, written natively from parser cache via `lib/v2_seed_writer.write_v2_seed`) → cross-source merge (`data/v2/seed_unified/`) → fuss/phase classification (`data/v2/final/<entity>.yml`). Display pages declare `consumes_entities: [...]` and the build assembles per-location from N entity files at render time (`_assemble_v2_location()` in `scripts/build.py`). **Curator never edits coin fields by hand** — curator input is restricted to these decision surfaces: which entities the project supports (`data/i18n/issuing_entities.yml`), cross-source merge confirmations (`data/v2/merge_decisions/` — RESHAPE), fuss/phase confirmations (`data/v2/classification_decisions/` — CLASSIFY), per-coin §9 exclusions (`data/v2/exclusions/` — REMOVE from the render; see §9 + PB-12, and note that a parser filter alone does NOT remove a coin already in the seed), and coin Notes (`data/v2/notes/<entity>.yml`, keyed by seed id — the Note column; write them with the `coin-note` skill, never on a seed or a final; V2_DECISIONS D54). In every case the preferred path is updating script rules so the case becomes auto-handled. **Which layer a change belongs to** (parser / seed builder / merge / absorb / render, and which decision file) is fixed in `docs/ARCHITECTURE.md` §«Layers — what each one is for, and where a change belongs» — read its two tables BEFORE writing any transformation or curator decision; a layer decides only its own question. Read `docs/V2_PIPELINE.md` + `docs/ARCHITECTURE.md` §«V2 entity-keyed pipeline» before touching ANY of: `_assemble_v2_location()` (`scripts/build.py`), `lib/v2_resolver.py`, `lib/v2_entity_classify.py`, `lib/seed_merge.py`, `scripts/maintenance/merge_seeds_cross_source.py`, `relink_promoted_v2.py`, or any `data/v2/{seed,seed_unified,final,merge_decisions,classification_decisions}/` file. **V1 removed 2026-06-24:** the legacy render path — `data/locations/<loc>.yml` coin yamls, the `data/seed/` seed-merge layer, `_merge_seeds_into_raw`, `seed_v2_regroup.py`, the `--include-v1` / `--v1-only` build flags — was deleted once V2 reached parity (the rendered site was byte-identical without it). The `data/locations/<loc>-references.yml` bibliography sidecars REMAIN (shared with V2).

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

# Cases behind the rules

> Role-1 archive (AI / next analyst). The rule texts in `CLAUDE.md` and `.claude/rules/*.md` keep the rule and a pointer here;
> the incidents, measurements and rationale that produced each rule are kept verbatim below (moved 2026-12-15). Not a rule source:
> when this file and a rule text disagree, the rule text wins.

## §0b — the KM-240 / KM-241 «Bruun-parser typo» (2026-05-10)

*From `CLAUDE.md`.*

Concrete real example from this project (caught 2026-05-10): a 2-Speciedaler 1663 row carried two competing KM numbers — Bruun's auction catalogue printed «KM-240», Numista showed «KM-241» for the same physical type. The note prose was written explaining this as «Bruun-parser typo / OCR artefact». When the underlying `scripts/cache/bruun/lots/part4.json` was opened afterwards, the `body_excerpt` plainly read «Dav-3547; KM-240; Hede-62A; Sieg-80.1; ...»: Stack's Bowers' own auction catalogue had printed «KM-240». The parser captured this faithfully. The «typo» explanation was a hypothesis dressed as a conclusion — the actual story (Bruun cataloguer cited the 1-Speciedaler's KM number on the 2-Speciedaler lot, likely an «adjacent KM» mistake on Bruun's side, or an older Krause edition) only emerged after checking the body_excerpt + cross-referencing four other sources.

## §0b-1 — dk-hede-c5h39 declared defective twice (2026-08-08)

*From `CLAUDE.md`.*

**The failure this exists to stop** (2026-08-08, twice in two days, same coin). `dk-hede-c5h39` was declared defective for carrying «Schou 4, a value appearing nowhere on the page», then escalated the next day to «swapped Hede numbers — nominal and weight right, catalogue numbers wrong». Both verdicts were reached by diffing the seed against danskmoent and against `scripts/cache/hede/c5h39.json`. Both were wrong. Bruun's lot 13186 prints «Fr-161; KM-A433; Hede-39; Sieg-106; Schou-4» on the physical specimen; the curator called it for Bruun over danskmoent on 2026-07-16; the call is implemented as two `_source_errata` in that very seed entry — ten lines below the catalog block that was being read — plus the parser typo map. Two attempted «repairs» of that working construction followed, one inert and one actively harmful, before anyone read either record.

## §0z — three further mis-targeting examples

*From `CLAUDE.md`.*

- «Period-offizielle Bezeichnung 1871–1914: ‹Mark deutscher Reichswährung› — Grundlage für die Karte Reichsgoldmünzfuß.» — the «Grundlage für die Karte» half is project-internal scaffolding; the historical fact (the period name) is fine on its own without naming the card it backs.
- «`Konventionscouranttaler` — die Bezeichnung der MÜNZE (24-Groschen-Variante zum Konventionstaler bei 32 Groschen), nicht ein eigener Müntzfuß-Name» — explains the project's *classification* of the term (whether it's a Fuß or a coin name). Useful to us; invisible noise to the reader, who just wants to know what «Konventionscouranttaler» is.
- «Drei Datierungs-Anker — bewusst getrennt halten: 1667 / ~1700 / 1738. Die einzelne Standard-Karte zeigt ‹1566 → ca. 1700› als Faustanker; die Timeline-Visualisierung auf den Locations-Seiten gibt jeden Anker einer eigenen Schichtart (mint=1667, circulation=1700, status=1738), um die historische Asymmetrie sichtbar zu machen.» — pure project-decision narration. The reader cares that the three dates are documented; how *we* visualise them is not their concern.

## Background commits — the orphaned commit of 2026-07-14

*From `CLAUDE.md`.*

 (Real failure 2026-07-14: a `git commit … &` inside a
> backgrounded bash orphaned the commit; it eventually landed as `4afaafd`, but a
> second commit launched meanwhile died on the lock and the orphan had to be waited
> out.)

## §4 — removed per-source verification_note boilerplate (2026-10-24)

*From `.claude/rules/coin-data-pipeline.md`.*

 Never a per-source boilerplate: seed builders emitted one template per source («Numista seed: …», «Data taken from the Bruun auction catalogue …») on every record; it said nothing the record's fields and `sources` do not, the Bruun one asserted a fineness «follows from» Wilcke 1950 on records that have none, and it was removed from the builders and the seeds (curator 2026-10-24, `1d41e14`). A new builder must not reintroduce one.

## §4 consequence 1 — dk-tid-163022 vs dk-hede-c4h97 (mint)

*From `.claude/rules/coin-data-pipeline.md`.*

 Concrete case: ucoin V1-carryover `dk-tid-163022` (KM-41 Christian IV 4 Skilling 1608-1609) had `mint: Kopenhagen, mint_verified: false` (V1 bootstrap default); Hede's `dk-hede-c4h97` had `mint: Helsingør, mint_verified: false` (Hede authoritative but parser-heuristic, builder hasn't flipped the flag yet). Pre-fix: 4 primary ✓ + 2 fallback ✓ + mint ✗ → `low_confidence` → orphan unified. Post-fix: mint comparison → None → `confident` → auto-merge.

## §4 consequence 2 — output mint of 163022 + c4h97

*From `.claude/rules/coin-data-pipeline.md`.*

 Concrete case: post-merger 163022 + c4h97 → unified entry → `mint: Helsingør` (scalar, Hede authoritative), NOT `[Helsingør, Kopenhagen]` (the wrong V1 ucoin guess is dropped, not preserved alongside).

## §4 metal — KM# Tn6 4 Skilling 1815 (dk-tid-81021 vs numismaster-66285)

*From `.claude/rules/coin-data-pipeline.md`.*

 Concrete case: ucoin V1-carryover `dk-tid-81021` (KM# Tn6 4 Skilling 1815) had `metal: billon, metal_verified: false` (ucoin builder's Müntzfuß-default for post-1813 Scheide); NumisMaster's `denmark-numismaster-66285` had `metal: copper, metal_verified: true` (NumisMaster published «Composition: Copper» + mass 9.75g). Pre-fix: metal billon ≠ copper → matcher returned `no_match` → two phantom unified entries. Post-fix: metal comparison → None (unverified guess ignored per §4) → `confident` → auto-merge → output `metal: copper, metal_verified: true` + multi-source weight list `[4.8g (ucoin), 9.75g (numismaster)]`.

## §4 errata — kmk-156725 Galster 68 / 69 (2026-06-04)

*From `.claude/rules/coin-data-pipeline.md`.*

 This rule exists because of a concrete failure: an erratum added on a plausible-but-unverified hypothesis (kmk-156725 «Schou 1 is wrong, the coin is Galster 68» → in fact the Schou 1 was CORRECT and the coin was Galster 69, a *different* type sharing nominal+ruler+mint; added then reverted 2026-06-04) is exactly the §0b «hypothesis dressed as a conclusion» failure — except an erratum makes it permanent in the data.

## §9 — why the five exclusions are the only ones

*From `.claude/rules/coin-data-pipeline.md`.*

This rule was introduced after a manual import accidentally collapsed multiple KM# variants into single representatives ("one 1 Thaler John Adolphus per period"), losing typological coverage. A complete catalog ingest from any source should match that source 1:1 except for the five exclusions above.

## §9a — why specimen variance is kept

*From `.claude/rules/coin-data-pipeline.md`.*

**Why this matters.** Catalog variance — specimen weights spanning ±0.5g for the same KM, different mintmasters' initials across years, NGC grades from VF-30 to MS-65 — is **research signal**. Numismatic scholarship lives off these variations. Collapsing them into one number forces every future researcher to re-extract the data we already had in hand.

## §9a reconciliation — c7h13 lost its only KM 651.1 source (2026-06-28)

*From `.claude/rules/coin-data-pipeline.md`.*

 (caught 2026-06-28: c7h13 lost «Bruun Part III, lot 11295» — the SOLE source for KM 651.1; a sweep then found 5 such finals)

## yaml_io — the edit_coin_field bug fixed in 91449fd (2026-10-06)

*From `.claude/rules/coin-data-pipeline.md`.*

 Before `91449fd` (2026-10-06) that
  exact mistake inside `edit_coin_field` rewrote the NEXT coin's field.

## yaml_io — fuesse.yml residual 0 → 614 (2026-09-20)

*From `.claude/rules/coin-data-pipeline.md`.*

 That is how `fuesse.yml` went from 0 to
  614 residual lines in a single session (2026-09-20).

## §9b — composed_of probes walked by hand (2026-08-25)

*From `.claude/rules/coin-data-pipeline.md`.*

This rule exists because the prohibition below was not enough on its own: 55
files across `scripts/` walk `composed_of` by hand, and in one session
(2026-08-25) five fresh probes reported «0 of 14 077 kmk seeds reach final» and
«0 of 166 coins relocated» — both pure key mismatch, both wrong.

## §9b — three hand-rolled loss reports (2026-07-29)

*From `.claude/rules/coin-data-pipeline.md`.*

 Do not hand-roll this in a shell heredoc: three separate ad-hoc versions in one session (2026-07-29) each produced a confident and wrong loss report, twice from a silent `dict.get(k, default)` fallback that turned a lookup miss into plausible nonsense instead of an error.

## §9b — four failed measurements (2026-08-01)

*From `.claude/rules/coin-data-pipeline.md`.*

 Four measurements failed in one session (2026-08-01) — a truncated cache field (`body_excerpt` is `body[:600]`), a resolution scoped to one entity's `seed_unified` while cross-entity members live elsewhere, a `trace_coin` snapshot taken with seeds updated but `seed_unified`/`final` stale, and a one-line merge change whose 872-line damage was visible only in the diff. Every one had the same shape: **the comparison baseline was not what the author assumed**. Prose alone does not fix this — §0b already demanded verification from real data and all four happened anyway — so the discipline is mechanical:

## §9b trap 1 — NGC nominals cut by a KMM-only fix (f304044 → 0362060)

*From `.claude/rules/coin-data-pipeline.md`.*

 A fix to the writer's nominal handling measured on the KMM cache alone cut NGC nominals on another entity (`f304044` → `0362060`).

## §2 — why the three tiers (2026-09-02 measurement)

*From `.claude/rules/prose-and-citations.md`.*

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

## §5 — why the citation is made at once

*From `.claude/rules/prose-and-citations.md`.*

**Why the urgency.** Web-sourced facts citation must happen *while the source is still in your context*. Don't just cite sources at the end of a chat reply — those evaporate; the bibliography file + inline `<sup>` is what actually ships with the artefact and travels with the data. If you defer the citation step to «later», you almost certainly will not have the URL, the exact quote, or the exact wording in scope by the time you commit, and the next session reading the YAML without the chat transcript sees a fact with no source — a silent §0 regression. The compound effect over many sessions is data drift toward unverifiable assertions.

## §5a — why refs are bibliography only

*From `.claude/rules/prose-and-citations.md`.*

**Why this matters.** A reader scanning the references list expects «author + title + URL» — the same thing every academic encyclopaedia and Wikipedia article does. A 600-word analysis paragraph buried in slot 35 between slots 34 and 36 is invisible to that scan and indistinguishable from prose; it should *be* prose, with the citation hanging off it. Bundled refs make footnote stacks ambiguous (which of the five sources backs *this* sentence?). Atomic refs let the reader follow the exact source that backs each claim.

## §5b — migration status as of 2026-05-25

*From `.claude/rules/prose-and-citations.md`.*

**Migration status (as of 2026-05-25):** 18 cites migrated (entire `fuesse.yml::courantdukatenfuss` block + `data/v2/locations/denmark.yml::fuss_periods.courantdukatenfuss.hintergrund`). Remaining ~164 cites in fuesse.yml + N location-yml cites stay on legacy `<sup>[N]</sup>` system until incrementally migrated. Both systems coexist on the rendered page (legacy refs numbered 1..max, pool refs numbered max+1..max+M).

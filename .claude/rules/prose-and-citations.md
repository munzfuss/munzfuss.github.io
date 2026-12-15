---
paths:
  - "data/**/*.yml"
  - "docs/research/**"
  - "templates/**"
---

# Prose, citations and i18n

> Moved verbatim from `CLAUDE.md` (2026-12-15) to load only with matching files; section numbers are unchanged, so «CLAUDE.md §N» references resolve here. Same authority as CLAUDE.md.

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

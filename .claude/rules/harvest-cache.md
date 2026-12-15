---
paths:
  - "scripts/cache/**"
  - "scripts/fetch_*.py"
  - "scripts/parse_*.py"
  - "scripts/maintenance/library.py"
  - "scripts/lib/originals.py"
  - "scripts/kb/**"
---

# Harvest cache and research library

> Moved verbatim from `CLAUDE.md` (2026-12-15) to load only with matching files; section numbers are unchanged, so «CLAUDE.md §N» references resolve here. Same authority as CLAUDE.md.

## Harvest cache

`scripts/cache/` is a git submodule (private repo `munzfuss-harvest`). The build pipeline does NOT read it — only fetchers / parsers / audits / maintenance scripts do. Pages deploys are unaffected (CI doesn't pull the submodule).

- **Research ORIGINALS (PDF, ALTO XML, archive scans) are NOT in the submodule** (since 2026-11-25): they live in the research library outside git, `~/munzfuss-library/` (`LIBRARY_ROOT`, override `MUNZFUSS_LIBRARY_DIR`), under the same relative path as before (`fogtman/d1/…pdf`). `scripts/cache/_library_manifest.yml` records each (sha256, origin URL when known, release-asset backup in the private repo `munzfuss/munzfuss-library`). Read one through `lib.originals.original()` or `library.py path <rel>` (both still accept the old `scripts/cache/<rel>` spelling found in older notes); restore a missing one with `library.py fetch <rel>`; a NEW original goes in with `library.py add <rel> [--url …]` + `library.py backup` — never `git add` (the harvest pre-commit refuses PDF / ALTO / scans / files > 20 MB). Text layers, page maps and parsed data stay in the submodule. Plan and history (the harvest history was rewritten without the originals; old superproject commits resolve the cache only from the local mirror `~/munzfuss-harvest-archive-2026-11-25.git`): `docs/plans/research_library_split.md`.
- **First clone on a new machine, build doesn't need the submodule, what workflows do need it**: `docs/ARCHITECTURE.md` §«Harvest cache (submodule)».
- **Committing harvest changes — the submodule-first-then-bump-pointer dance + symptom diagnosis when `git status` shows `modified: scripts/cache (new commits)`**: `docs/PLAYBOOKS.md` PB-10 «Committing harvest cache changes».
- **Building a NEW harvester (per-source fetcher + parser + seed builder + cache shape)**: `docs/HARVEST_GUIDE.md` — canonical reference capturing the patterns established during §AZ (Bruun + Wilcke + danskmoent.dk Galster + Numista HTML + NumisMaster MC_NNNNN), the tool fallback chain, common pitfalls (Python urllib em-dash UA encoding, Numista API-vs-HTML routes, harness bash sleep restrictions, JS-rendered SPA discovery via Chrome MCP), per-source playbook (URL patterns + data-shape + parser-quality benchmarks), and decision tree for picking the right access strategy. Read this BEFORE adding a new source so the next session doesn't re-discover what's already figured out.

---
paths:
  - "scripts/build.py"
  - "scripts/lib/**"
---

# Build internals

> Moved verbatim from `CLAUDE.md` (2026-12-15) to load only with matching files; section numbers are unchanged, so «CLAUDE.md §N» references resolve here. Same authority as CLAUDE.md.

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

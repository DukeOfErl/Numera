ADR block: `2150`–`2190` (CLAUDE.md is the authority).

## 1. The slice

- [x] 1.1 Candidate rules measured over the corpus, in both directions; every newly admitted entry
      read
- [x] 1.2 Tests first, then the slice and the entries left out by id (seven after code review)
- [x] 1.3 Defects seeded into a copy, baseline green and canary caught first; the survivors given
      tests. A first pass seeded whole clauses only and missed words that could be dropped unseen;
      after code review every alternative in the patterns is a mutant (67)

## 2. Records

- [x] 2.1 ADR-2150; the spec delta; conformance; CHANGELOG; roadmap;
      `src/numera_validator/CLAUDE.md`
- [x] 2.2 `openspec validate --strict`; archive

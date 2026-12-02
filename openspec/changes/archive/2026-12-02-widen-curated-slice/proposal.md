## Why

The hosted app is about to answer from the harvest store. One of its first-view examples, and the
three recorded at the door, ask about *E. coli* ribosomes and *E. coli* and mouse cell sizes, and
the store holds no entry for any of them: the curated slice is yeast and the cytoskeleton.

## What Changes

- The curated slice also holds *E. coli* and mouse entries giving a ribosome count per cell or a
  cell's size. Every quality rule still applies.
- Seven entries that pass every rule are left out by id, with the reason: read in full, none is
  shown to be a measurement of what it names.

## Capabilities

### Modified Capabilities
- `curated-tier`: "Only entries with no sign of doubt are curated" names the wider slice and the
  entries left out by id.

## Impact

- `src/numera_validator/curated.py`; ADR-2150.
- The demo store's curated tier is reloaded: 438 entries, from 423. No harvested value and no
  review decision changes.

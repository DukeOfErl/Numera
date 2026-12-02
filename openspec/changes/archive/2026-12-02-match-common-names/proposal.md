## Why

A search for "fission yeast" found the BioNumbers entries only. Harvested entries name a species by
its binomial alone, and the common name is not a substring of that, so a reader asking by common
name was shown an answer that left out the harvested values (PMC13262867-6 among them).

## What Changes

- A common name written before a binomial in one stored organism also reaches the entries stored
  under that binomial alone.

## Capabilities

### Modified Capabilities
- `corpus-query`: "Common naming variants resolve without a round trip" covers a common name.

## Impact

- `src/numera_ask/repository.py`; ADR-2200; the first page's ring example.

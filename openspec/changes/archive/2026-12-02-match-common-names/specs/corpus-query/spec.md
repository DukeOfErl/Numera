## MODIFIED Requirements

### Requirement: Common naming variants resolve without a round trip

The system SHALL carry a deterministic index mapping common naming variants to the values stored in
the corpus, built from the corpus itself and shared across all sessions. Search SHALL consult it, so
that a widely used abbreviation resolves to the stored value without the agent first having to
discover the corpus's wording.

A common name written before a binomial in a stored value SHALL also reach the entries stored under
that binomial alone, so that a species is found whichever way its source wrote it. Something stored
under a longer name, such as a virus named after the species, SHALL NOT be reached that way.
For a short, listed set of laboratory species, the binomial SHALL also reach the entries stored
under the species' common name alone; no other common name is taken to mean one species.

This index is deliberately deterministic and shared rather than learned per user. It is the same
mapping for everyone, it can be inspected and corrected, and a search that used it can be explained.
Accumulating the same knowledge as per-session memory would make retrieval vary between users for no
benefit, and make a wrong mapping invisible.

#### Scenario: A common abbreviation is used
- **WHEN** a search uses a widely used short form of an organism name, such as `E. coli`
- **THEN** entries stored under the corpus's own wording for that organism are matched

#### Scenario: A common name is used for a species stored without it
- **WHEN** a search uses `fission yeast` and entries are stored both as `Fission yeast Schizosaccharomyces pombe` and as `Schizosaccharomyces pombe`
- **THEN** both are matched

#### Scenario: A laboratory species stored under its common name alone
- **WHEN** a search uses `Homo sapiens` and entries are stored as `human`
- **THEN** they are matched

#### Scenario: A common name that covers several species
- **WHEN** a search uses `Candida albicans` and entries are stored as `yeast`
- **THEN** they are not matched

#### Scenario: A longer name begins with the species
- **WHEN** a search uses a common name whose species' binomial also begins the name of a virus stored in the corpus
- **THEN** the virus's entries are not matched

#### Scenario: The index is inspected
- **WHEN** the index is examined
- **THEN** each mapping and the stored value it resolves to can be read
- **AND** a mapping can be corrected without retraining or replaying any session

#### Scenario: A term is not in the index
- **WHEN** a search term has no mapping
- **THEN** matching proceeds on the term as given
- **AND** vocabulary discovery remains available to establish the corpus's wording

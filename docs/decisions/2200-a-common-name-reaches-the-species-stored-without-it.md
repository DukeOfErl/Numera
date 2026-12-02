# ADR-2200: A common name reaches the species stored without it

- **Status:** accepted
- **Date:** 2026-12-02
- **Pull request:** none yet (`feat/common-names`)
- **Amends:** [ADR-0130](0130-deterministic-alias-index.md) (the deterministic alias index)

## Context

ADR-0130 says a common name is a substring of the stored value and needs no mapping. That held for
BioNumbers, which writes "Fission yeast Schizosaccharomyces pombe". A harvested entry names the
species alone, as the paper does. So "fission yeast" found the curated entries only, and the answer
to a question about it read as if the harvested ones did not exist: 25 harvested entries of fission
yeast, 39 of budding yeast, 3 of the African clawed frog. "S. pombe" reached both, through the
abbreviation index. Found 2026-12-02, when the ring-diameter question missed PMC13262867-6.

## Decision

Where a stored organism puts words before a binomial ("Fission yeast" / "Schizosaccharomyces
pombe") and the binomial is also stored **by itself**, a search term found in those words also
selects the bare species. The last capitalised-lowercase pair is the binomial, as a common name can
look like one ("Fission yeast", "African clawed"). The bare name must equal the binomial, ignoring
case: a prefix match put "Micromonas pusilla virus MPv" under "alga" in the full corpus. The index
is built at load and listed by `aliases()`, as ADR-0130 requires.

Measured: over the store, 7 common names gain 7 species' bare entries, all correct. Over the full
corpus file 7 of 2,169 terms change what they find ("alga", "algae", "green", "green algae",
"diatom", "bacteria" and "b"), each to a species of that group, and no term of the evaluation's question set changes.

**The reverse, for four laboratory species.** "Homo sapiens" did not reach entries stored as
"human" (31), nor "Mus musculus" "mouse" (15), "Gallus gallus" "chicken" (14) or "Rattus
norvegicus" "rat" (2). The rule cannot simply be run backwards: a common name stored by itself
usually covers several species ("yeast" has ten in the store), and one that is unique in this corpus
need not be one species ("monkey" beside a single gibbon entry). So the four are a short list in
the code, reached by the binomial or its abbreviation, whether or not the long form is stored.

## Trade-off accepted

The four are assumed to mean what a paper means by them: "mouse" is *Mus musculus*. A wild or other
mouse stored as bare "mouse" would be reached by that binomial. Any other species needs its line
added to the list.

A species stored bare with a suffix ("Tetrahymena pyriformis (GL)") is not reached, the cheap
direction. Word order inside a property is unchanged: "cytokinetic ring" still does not find
"cytokinetic actin ring".

# ADR-2150: The curated slice covers the app's own example questions

- **Status:** accepted
- **Date:** 2026-12-02
- **Pull request:** none yet (`feat/curated-slice`)
- **Amends:** [ADR-1510](1510-the-curated-tier-admits-only-undoubted-entries.md) (which BioNumbers entries are curated)

## Context

The curated tier admits BioNumbers entries from the harvest's slice: yeast by organism, the
cytoskeleton by property or keyword. Before the hosted app was switched to the store, its example
questions were checked against it (2026-12-02). One first-view example asks how many ribosomes an
*E. coli* cell has, and the door's three recorded examples ask about *E. coli* ribosomes, *E. coli*
volume and mouse cell sizes. The store held no entry for any of these.

Options:

1. **Admit all *E. coli* and mouse entries.** Counted over the corpus: 543 *E. coli* and 135 mouse
   entries would pass the quality rules, outnumbering the 423 there. That is a different store.
2. **Admit the quantities the questions ask about, for those two organisms.**
3. **Admit the entries the recorded answers cite, by id.** Most fail a quality rule (no PubMed
   reference, no method, fused bounds), and a list of ids says nothing about the next entry.

## Decision

Option 2. The slice also holds, for *Escherichia coli* and *Mus musculus*, a number of ribosomes
per cell and a cell's size. Both are read from the **wording**: "number of ribosomes", and "cell
volume" or "volume of <up to three words> cells", with only conditions after it. A first version
asked for an extent word and a cell word anywhere and listed the cell's parts to keep out; code
review showed that "diameter of mitochondria in cardiomyocytes" passed it, and a list of parts is
never complete. Beside the wording, the unit must be one of length or volume, spelled with its case (`μM` is a
concentration), or a count per cell.

Every quality rule still applies. Every entry that newly passed was read, and seven are left out by
id, in `READ_AND_LEFT_OUT`, each with its reason:

- `108946`, 27,000 ribosomes per *E. coli* cell, is extrapolated from *Spiroplasma melliferum*.
- `114286`, the "diameter of MEFs", quotes a sentence giving the size of their nuclei.
- `109355`–`109359`, *E. coli* cell volume at five growth rates, give as their method the
  measurement of mRNA and protein. Whether the volume was measured could not be checked: the paper
  is closed access (doi 10.1039/c3mb70119k). They may return if it shows that it was.

By id, not by a word rule. "Assuming" would catch the first, and it also occurs in the comments of
15 entries already curated; refusing those is a separate decision. Loading gives 438 entries: 15
added, none lost.

## Trade-off accepted

The ids are a list a person maintains, and a corpus re-export that renumbered entries would silently
empty it; BNIDs are BioNumbers' own and have not moved. The wording leans to refusal, the cheap
direction (ADR-1510): a size worded any other way is left out.

The recorded door answers still cite entries the store lacks, so asking one live gives a different
answer: *E. coli* ribosomes from two entries (12,000 and 20,100 per cell), mouse sizes from five.
The 15 curated entries whose comments state an assumption are unexamined.

"""Two-tier retrieval, tolerant matching, and the read-only guarantee."""

from __future__ import annotations

import dataclasses
import io

import pytest

from numera_ask.corpus import load
from numera_ask.repository import CorpusRepository
from numera_ask.trace import configure, start_question

FIXTURE = "tests/fixtures/corpus_sample.jsonl"
SECOND, COUNT = 100002, 100020


@pytest.fixture
def repo() -> CorpusRepository:
    return CorpusRepository(load(FIXTURE))


# -- two-tier retrieval ---------------------------------------------------


def test_search_caps_rows_but_reports_the_true_total(repo):
    result = repo.search(property="Cell", limit=2)
    assert len(result.rows) == 2
    # Without the total, a caller cannot tell "that is all" from "that is some".
    assert result.total_matched == 4
    assert result.truncated is True


def test_an_untruncated_search_says_so(repo):
    result = repo.search(property="ribosomes", limit=50)
    assert result.total_matched == 1
    assert result.truncated is False


def test_a_search_matching_nothing_returns_nothing_invented(repo):
    result = repo.search(property="does not occur anywhere")
    assert result.rows == ()
    assert result.total_matched == 0


def test_compact_rows_carry_enough_to_choose_between_entries(repo):
    row = repo.search(property="Cell diameter", organism="cerevisiae").rows[0]
    assert (row.entry_id, row.value, row.units) == (100010, "5.0", "μm")
    assert "Saccharomyces" in row.organism


# -- tolerant matching and the alias index --------------------------------


def test_a_substring_of_the_stored_organism_matches(repo):
    assert repo.search(organism="coli").total_matched == 4


def test_matching_ignores_case(repo):
    assert repo.search(organism="BACTERIA").total_matched == 4


def test_an_abbreviated_binomial_resolves_through_the_index(repo):
    # "e. coli" is not a substring of "Bacteria Escherichia coli", so this can
    # only work through the alias index -- which is why the index exists.
    assert "e. coli" not in "Bacteria Escherichia coli".lower()
    assert repo.search(organism="e. coli").total_matched == 4


def test_the_index_is_inspectable_and_deterministic(repo):
    aliases = repo.aliases()
    assert aliases["e. coli"] == frozenset({"Bacteria Escherichia coli"})
    # Rebuilding from the same corpus yields the same mapping.
    assert CorpusRepository(load(FIXTURE)).aliases() == aliases


def test_an_unmapped_term_falls_back_to_plain_matching(repo):
    assert repo.search(organism="Xenopus").total_matched == 1


# -- vocabulary discovery -------------------------------------------------


def test_vocabulary_lists_stored_values_with_counts(repo):
    values = dict(repo.vocabulary("organism", "coli"))
    assert values == {"Bacteria Escherichia coli": 4}


def test_vocabulary_distinguishes_absent_from_differently_worded(repo):
    # Nothing stored for this term at all.
    assert repo.vocabulary("organism", "Drosophila") == ()
    # Stored, but under wording a caller might not guess.
    assert repo.vocabulary("organism", "frog")[0][0].startswith("African clawed frog")


def test_a_keyword_matches_an_entrys_keywords(repo):
    """Found by mutation testing: inverting this match to `not in` survived the
    whole suite. Keyword search is a retrieval path -- matching the wrong entries
    silently changes what the model is allowed to answer from."""
    # "radius" appears only in an entry's keywords, never in a property.
    assert [row.entry_id for row in repo.search(keyword="radius").rows] == [SECOND]


def test_a_keyword_matches_a_property_the_keywords_do_not_carry(repo):
    """The second half of the same condition: "ribosomes" is in the property and
    not in the keywords, which are stored singular. Joining the two checks with
    `and` instead of `or` also survived."""
    assert [row.entry_id for row in repo.search(keyword="ribosomes").rows] == [COUNT]


@pytest.mark.parametrize("keyword", ["RADIUS", "Radius"])
def test_keyword_matching_ignores_case_on_both_sides(repo, keyword):
    """The model writes the question's wording, not the curator's. Case-folding
    either side away survived every test."""
    assert [row.entry_id for row in repo.search(keyword=keyword).rows] == [SECOND]


def test_vocabulary_lists_properties_as_well_as_organisms(repo):
    """Only the organism field was exercised: renaming the property key to
    "PROPERTY" survived. This is how the agent discovers the corpus's wording
    after an empty search, and properties are the harder half to guess."""
    assert repo.vocabulary("property", "cell") == (
        ("Cell diameter", 2),
        ("Cell length", 1),
        ("Cell volume", 1),
    )


def test_vocabulary_leads_with_the_commonest_value(repo):
    """The order carries the meaning -- it tells the agent which wording the
    corpus actually uses. Inverting the sort, and dropping it entirely, both
    survived."""
    counts = [n for _, n in repo.vocabulary("property", "cell")]
    assert counts == sorted(counts, reverse=True)
    # Organisms, because there the count order and the alphabetical order differ.
    # Among properties they coincide, so that listing cannot tell a real sort from
    # no sort at all -- which is how dropping the key entirely went unnoticed.
    values = [value for value, _ in repo.vocabulary("organism", "")]
    assert values[0].startswith("Bacteria"), "the commonest organism should lead"
    assert values != sorted(values), "this is not merely alphabetical"
    # Ties broken by name, so the listing is stable between runs.
    tied = [v for v, n in repo.vocabulary("property", "cell") if n == 1]
    assert tied == sorted(tied)


# -- full entries and cross-references ------------------------------------


def test_a_full_entry_exposes_its_cited_identifiers(repo):
    assert repo.get(100001).cited_ids == (102065, 104333)


def test_an_entry_citing_nothing_has_an_empty_list(repo):
    assert repo.get(100003).cited_ids == ()


def test_an_unknown_identifier_returns_nothing(repo):
    assert repo.get(999999) is None


# -- read-only ------------------------------------------------------------


def test_the_repository_exposes_no_way_to_change_the_corpus(repo):
    """An exact list, so a new public name has to be justified rather than noticed.

    Every name here is a read. `resolve_organism` and `resolve_property` were made
    public for the evaluation, which has to judge "did the agent search for the
    asked organism" with the same resolution `search` uses -- comparing the strings
    instead would score a search for "E. coli" as not a search for "Escherichia
    coli", reporting the resolution's success as the agent's failure. Neither
    touches the corpus. `saved_ids` reads the store's id for a harvested label, so a
    record can carry the id that never moves (ADR-1610).
    """
    public = [n for n in dir(repo) if not n.startswith("_")]
    assert sorted(public) == [
        "aliases",
        "get",
        "resolve_organism",
        "resolve_property",
        "saved_ids",
        "search",
        "vocabulary",
    ]


def test_entries_cannot_be_mutated(repo):
    entry = repo.get(100002).entry
    with pytest.raises(dataclasses.FrozenInstanceError):
        entry.value = 99.0  # type: ignore[misc]


def test_answering_a_question_leaves_the_corpus_unchanged(repo):
    before = repo.search(property="", limit=1000).total_matched
    repo.search(property="Cell")
    repo.get(100001)
    repo.vocabulary("organism", "coli")
    assert repo.search(property="", limit=1000).total_matched == before


# -- tracing (completes group 2's verification) ---------------------------


def test_a_truncated_search_records_both_figures(repo):
    buf = io.StringIO()
    configure(buf)
    trace = start_question()
    repo.search(property="Cell", limit=2, trace=trace)
    line = buf.getvalue()
    assert '"matched": 4' in line and '"returned": 2' in line
    assert '"truncated": true' in line
    assert trace.question_id in line


def test_records_for_one_question_share_an_identifier(repo):
    buf = io.StringIO()
    configure(buf)
    trace = start_question()
    repo.search(property="Cell", trace=trace)
    repo.get(100001, trace=trace)
    lines = [line for line in buf.getvalue().splitlines() if line]
    assert len(lines) == 2
    assert all(trace.question_id in line for line in lines)


def test_two_questions_are_distinguishable_in_the_trail(repo):
    buf = io.StringIO()
    configure(buf)
    first, second = start_question(), start_question()
    repo.search(property="Cell", trace=first)
    repo.search(property="ribosomes", trace=second)
    assert first.question_id != second.question_id
    assert first.question_id in buf.getvalue()
    assert second.question_id in buf.getvalue()


def test_an_alias_resolution_is_recorded_so_a_wrong_one_is_visible(repo):
    buf = io.StringIO()
    configure(buf)
    repo.search(organism="e. coli", trace=start_question())
    assert "Bacteria Escherichia coli" in buf.getvalue()


# -- hardening found by review --------------------------------------------


def test_repeated_identifiers_are_refused_rather_than_collapsed(tmp_path):
    import json

    path = tmp_path / "dupe.jsonl"
    path.write_text(
        "\n".join(
            json.dumps({"entry_id": 7, "property": p, "units": "u", "value": 1.0})
            for p in ("first", "second")
        )
        + "\n",
        encoding="utf-8",
    )
    # Otherwise search shows two rows for one identifier while get() returns one,
    # so the agent cites one entry and reads another's data.
    with pytest.raises(ValueError, match="repeated identifiers"):
        CorpusRepository(load(path))


@pytest.mark.parametrize("limit", [-1, 0])
def test_a_nonsensical_limit_does_not_silently_drop_matches(repo, limit):
    # limit arrives from the model as a tool argument. Negative values slice from
    # the end; zero returns nothing against a non-zero total.
    result = repo.search(property="Cell", limit=limit)
    # Exactly one, not "at least one": >= 1 let a clamp to any floor survive.
    assert len(result.rows) == 1
    assert result.total_matched == 4


def test_an_unknown_vocabulary_field_is_recoverable(repo):
    # The agent reaches for this when a search came back empty, so the failure has
    # to be something it can act on rather than a KeyError.
    with pytest.raises(ValueError, match="unknown field"):
        repo.vocabulary("keyword", "x")


def test_a_common_name_phrase_does_not_become_an_abbreviation():
    from numera_ask.repository import _abbreviated_binomials

    # "African clawed frog Xenopus laevis" must not yield "a. clawed".
    assert _abbreviated_binomials("African clawed frog Xenopus laevis") == {"x. laevis"}


def test_a_binomial_followed_by_an_authority_is_still_abbreviated():
    from numera_ask.repository import _abbreviated_binomials

    # Requiring the pair to be the final two tokens would lose this one.
    assert _abbreviated_binomials("Peanut Arachis hypogaea L.") == {"a. hypogaea"}


def _organisms(*names):
    """A repository holding one entry per organism, in the order given."""
    entry = next(iter(load(FIXTURE)))
    return CorpusRepository(
        tuple(
            dataclasses.replace(entry, entry_id=i, organism=name) for i, name in enumerate(names, 1)
        )
    )


SPECIES = (
    "Fission yeast Schizosaccharomyces pombe",
    "Schizosaccharomyces pombe",
    "Budding yeast Saccharomyces cerevisiae",
    "Saccharomyces cerevisiae",
    "African clawed frog Xenopus laevis",
    "Xenopus laevis",
)


@pytest.mark.parametrize(
    ("term", "expected"),
    [
        ("fission yeast", {"Fission yeast Schizosaccharomyces pombe", "Schizosaccharomyces pombe"}),
        (
            "Fission  Yeast",
            {"Fission yeast Schizosaccharomyces pombe", "Schizosaccharomyces pombe"},
        ),
        ("frog", {"African clawed frog Xenopus laevis", "Xenopus laevis"}),
        ("yeast", set(SPECIES[:4])),
        # The binomial reached both already, and still reaches no more.
        ("Schizosaccharomyces pombe", set(SPECIES[:2])),
        ("pombe", set(SPECIES[:2])),
        ("S. pombe", set(SPECIES[:2])),
    ],
)
def test_a_common_name_reaches_the_species_stored_without_it(term, expected):
    """A curated entry is "Fission yeast Schizosaccharomyces pombe" and a harvested one only
    "Schizosaccharomyces pombe": the common name found the first alone, and 25 entries read as
    uncovered (ADR-2200)."""
    assert _organisms(*SPECIES).resolve_organism(term) == expected


@pytest.mark.parametrize(
    ("stored", "term"),
    [
        # Another thing named after the species, as the corpus stores one.
        ("Micromonas pusilla virus MPv", "alga"),
        ("Micromonas pusillae", "alga"),
        # A bare species of another genus, and the common name by itself.
        ("Micromonas commoda", "alga"),
        ("Arabidopsis thaliana", "alga"),
        # The common name of another species.
        ("Micromonas pusilla", "diatom"),
    ],
)
def test_a_common_name_reaches_no_other_organism(stored, term):
    names = ("Alga Micromonas pusilla", "Diatom Thalassiosira pseudonana", stored)
    assert stored not in _organisms(*names).resolve_organism(term)


LABORATORY = (
    ("Human Homo sapiens", "human", "Homo sapiens", "H. sapiens"),
    ("Mouse Mus musculus", "mouse", "Mus musculus", "M. musculus"),
    ("Chicken Gallus gallus", "chicken", "Gallus gallus", "G. gallus"),
    ("Rat Rattus norvegicus", "rat", "Rattus norvegicus", "R. norvegicus"),
)


@pytest.mark.parametrize(("long", "common", "binomial", "short"), LABORATORY)
@pytest.mark.parametrize("stored", [0, 1])
def test_a_laboratory_species_is_reached_under_its_common_name_alone(
    long, common, binomial, short, stored
):
    """A paper that says "human" means Homo sapiens, and either search term has to say so."""
    bare = common.capitalize() if stored else common
    repo = _organisms(long, bare)
    for term in (binomial, binomial.upper(), short, short.replace(".", "")):
        assert bare in repo.resolve_organism(term), term
    assert _organisms(bare).resolve_organism(binomial) == {bare}, "and with nothing else stored"


@pytest.mark.parametrize(
    "term", ["Homo sapiens", "Mus musculus", "Xenopus laevis", "Candida albicans"]
)
def test_the_list_reaches_only_its_own_species(term):
    names = ("yeast", "Yeast Candida albicans", "Mouse Mus musculus", "mouse", "human", "frog")
    reached = _organisms(*names).resolve_organism(term)
    assert "yeast" not in reached and "frog" not in reached
    assert ("human" in reached) == (term == "Homo sapiens")
    assert ("mouse" in reached) == (term == "Mus musculus")


def test_a_strain_of_a_laboratory_species_does_not_reach_the_bare_common_name():
    names = ("Mouse Mus musculus C57BL", "mouse")
    assert _organisms(*names).resolve_organism("C57BL") == {names[0]}


def test_the_laboratory_species_are_in_the_readable_index():
    assert _organisms("human").aliases()["homo sapiens"] == {"human"}
    assert "mus musculus" not in _organisms("human").aliases(), "only what is stored"


def test_a_virus_named_after_a_species_is_not_reached_by_its_common_name():
    """Beside the bare species, so it is the rule and not an absence that keeps it out."""
    names = ("Alga Micromonas pusilla", "Micromonas pusilla", "Micromonas pusilla virus MPv")
    assert _organisms(*names).resolve_organism("alga") == set(names[:2])


def test_a_species_never_stored_bare_is_not_in_the_index():
    assert "alga" not in _organisms("Alga Micromonas pusilla").aliases()


def test_a_species_stored_bare_in_two_cases_is_reached_in_both():
    names = ("Rhesus macaque Macaca mulatta", "Macaca mulatta", "macaca mulatta")
    assert _organisms(*names).resolve_organism("rhesus macaque") == set(names)


def test_a_species_stored_only_bare_has_no_common_name():
    assert _organisms("Schizosaccharomyces pombe").resolve_organism("fission yeast") == frozenset()


def test_the_common_names_are_in_the_readable_index():
    index = _organisms(*SPECIES).aliases()
    assert index["fission yeast"] == {"Schizosaccharomyces pombe"}
    assert "" not in index, "a bare species is not its own common name"
    assert index["s. pombe"] == set(SPECIES[:2])


def test_a_common_name_search_returns_the_entries_of_the_bare_species():
    repo = _organisms(*SPECIES)
    assert repo.search(organism="fission yeast").total_matched == 2


def test_a_strain_suffix_is_not_taken_for_the_common_name():
    """The part before the binomial is the name; what follows it is a strain."""
    repo = _organisms("Bacteria Escherichia coli K12", "Escherichia coli")
    assert repo.resolve_organism("K12") == {"Bacteria Escherichia coli K12"}
    assert repo.resolve_organism("bacteria") == {
        "Bacteria Escherichia coli K12",
        "Escherichia coli",
    }


def test_trace_records_are_emitted_without_explicit_configuration():
    import logging

    # An unconfigured logger would inherit the root's WARNING level and discard
    # every record silently -- the trail vanishing when nobody knows to look.
    assert logging.getLogger("numera_ask").getEffectiveLevel() == logging.INFO


@pytest.mark.parametrize("term", ["E. coli", "E.coli", "e.coli", "E coli", "e coli"])
def test_an_abbreviated_binomial_resolves_however_it_is_punctuated(repo, term):
    """Only the spaced-and-dotted form resolved. The others returned no entries at
    all -- and no entries is the answer that means "the corpus does not cover
    this", which is the one answer that has to be true."""
    assert repo.search(organism=term).total_matched == 4


def test_the_readable_alias_index_keeps_its_punctuation(repo):
    """The index is meant to be read and corrected by a person, so the key stays
    the form a person would write; the punctuation-insensitive lookup sits beside
    it rather than replacing it."""
    assert "e. coli" in repo.aliases()


# -- resolution, made public for the evaluation ---------------------------


def test_an_abbreviated_binomial_resolves_to_the_stored_organism(repo):
    """The reason this is public: the evaluation has to agree with `search` about
    what "E. coli" means, or it would report the alias index's success as the
    agent's failure."""
    assert repo.resolve_organism("E. coli") == repo.resolve_organism("Escherichia coli")
    assert "Bacteria Escherichia coli" in repo.resolve_organism("E. coli")


def test_an_organism_the_corpus_does_not_hold_resolves_to_nothing(repo):
    assert repo.resolve_organism("Planarian") == frozenset()


def test_a_property_term_resolves_to_the_stored_values_it_selects(repo):
    """Search matches a property by substring, and this is that rule read through
    the corpus: "volume" and "Cell volume" agree because both select the same
    stored value, where comparing the two strings would not."""
    assert repo.resolve_property("volume") & repo.resolve_property("Cell volume")


def test_a_property_the_corpus_does_not_hold_resolves_to_nothing(repo):
    assert repo.resolve_property("Number of neoblasts") == frozenset()


def test_resolution_is_what_search_uses_not_a_copy_of_it(repo):
    """A second implementation would drift from `search` silently, and the drift
    would look like the agent searching for the wrong thing."""
    for term in ("E. coli", "Escherichia"):
        found = repo.search(organism=term)
        stored = {row.organism for row in found.rows}
        assert stored <= repo.resolve_organism(term)


def test_an_identifier_sent_as_text_reaches_the_entry_it_names(repo):
    """The tool's argument is typed string-or-number so a label can be sent (ADR-1610); a model
    may then send a BNID as text, and a lookup keyed by the integer must still find it."""
    some = next(iter(repo.search(limit=1).rows)).entry_id
    assert isinstance(some, int)
    assert repo.get(str(some)).entry.entry_id == some
    assert repo.get(f" {some} ").entry.entry_id == some
    assert repo.get("PMC2652108-1") is None

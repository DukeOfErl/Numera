"""The curated tier: which BioNumbers entries may stand at the top of the trust order (ADR-1510).

Each refusal has a case that differs from an admitted entry in the one field the rule reads, built
from `an_entry` by replacing that field only -- a negative case that varied something else would
pass whether or not the rule held.
"""

from __future__ import annotations

import json

import pytest
from sqlalchemy import create_engine, func, select

from numera_validator import cli, curated, store
from numera_validator.curated import Refusal


def an_entry(**changes) -> dict:
    """An entry that is curated: yeast, measured, referenced, a value with a unit, no doubt."""
    raw = {
        "entry_id": 100267,
        "property": "Number of ribosomes",
        "organism": "Budding yeast Saccharomyces cerevisiae",
        "value": 187000.0,
        "range_low": None,
        "range_high": None,
        "units": "Ribosomes/cell",
        "range_fused": False,
        "range_one_sided": False,
        "range_approximate": False,
        "reference": "von der Haar T. BMC Syst Biol. 2008",
        "reference_pubmed_id": "19014594",
        "measurement_method": "Quantitative northern blot of rRNA",
        "comments": "Mean of three cultures.",
        "keywords": ["ribosome"],
    }
    return raw | changes


def test_an_entry_with_nothing_against_it_is_curated():
    assert curated.refusal(an_entry()) is None
    entry = curated.entry(an_entry())
    assert entry.value == 187000.0 and entry.units == "Ribosomes/cell"
    assert entry.url.endswith("id=100267")


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"organism": "Human Homo sapiens"}, Refusal.OUT_OF_SCOPE),
        ({"value": None}, Refusal.NO_VALUE),
        ({"value": None, "range_low": 3.0}, Refusal.NO_VALUE),
        ({"measurement_method": ""}, Refusal.NOT_MEASURED),
        ({"measurement_method": "Calculated from cell volume"}, Refusal.NOT_MEASURED),
        ({"reference_pubmed_id": None}, Refusal.NO_REFERENCE),
        ({"range_fused": True}, Refusal.FUSED_RANGE),
        ({"value": None, "range_low": 1.0, "range_high": 2e6}, Refusal.IMPLAUSIBLE_SPAN),
        ({"range_one_sided": True}, Refusal.ONE_SIDED),
        ({"units": "N/A"}, Refusal.NO_UNIT),
        ({"units": ""}, Refusal.NO_UNIT),
        ({"units": "μM^-1хsec^-1"}, Refusal.GARBLED_UNIT),
        ({"comments": "As a rule of thumb, the pH of the cytoplasm is 7.2"}, Refusal.DOUBT),
        ({"comments": "The authors note discrepancies among the ratios"}, Refusal.DOUBT),
        ({"keywords": ["order of magnitude"]}, Refusal.DOUBT),
    ],
)
def test_each_sign_of_doubt_keeps_an_entry_out(changes, reason):
    assert curated.refusal(an_entry(**changes)) is reason
    with pytest.raises(ValueError, match=reason.value):
        curated.entry(an_entry(**changes))


@pytest.mark.parametrize(
    "changes",
    [
        # The scope reads the organism or the property: either alone admits.
        {"organism": "Chicken Gallus gallus", "property": "Persistence length of actin"},
        {"organism": "Fission yeast Schizosaccharomyces pombe"},
        {"organism": "Mouse", "property": "Length", "keywords": ["microtubule"]},
        # A two-sided range is a value; so are bounds a millionfold apart exactly.
        {"value": None, "range_low": 1.0, "range_high": 1e6},
        # Units the slice really holds, written in characters the export keeps.
        {"units": "μm^2/sec"},
        {"units": "Å"},
        {"units": "N×m^2"},
        # Words that read as doubt and were not, in the slice.
        {"comments": "measured in crude cell extracts"},
        {"comments": "most probably results from internalization"},
        # The source's own hedge is kept and recorded, not refused.
        {"range_approximate": True},
    ],
)
def test_what_reads_like_doubt_and_is_not_still_admits(changes):
    assert curated.refusal(an_entry(**changes)) is None


ECOLI = {"organism": "Bacteria Escherichia coli"}
MOUSE = {"organism": "Mouse Mus musculus"}


def _sizes(organism, unit, *properties):
    return [organism | {"property": text, "units": unit} for text in properties]


@pytest.mark.parametrize(
    "changes",
    [
        # Worded as the corpus words them (ADR-2150), so that each alternative of the patterns is
        # the only thing letting some case in.
        ECOLI | {"property": "Number of ribosomes 4 hours into cell growth"},
        ECOLI | {"property": "Number of ribosomes in stationary phase", "units": "Copies/cell"},
        ECOLI | {"property": "No. of ribosomes per E. coli TG1 at OD550=3.3 on LB broth"},
        *_sizes(
            ECOLI,
            "μm^3",
            "Cell volume",
            "Cell total volume",
            "Cell volume in exponential culture",
            "Cell volume at μ=0.11h^-1",
            "Mean cell volume of E. coli ML30G in minimal medium",
            "Average cell volume",
            "Single cell volume when grown on complex medium",
            "Volume of cells, stationary phase",
            "Volume of cells (stationary phase)",
            "Cell volume; stationary phase",
        ),
        *_sizes(ECOLI, "um^3", "Cell volume"),
        *_sizes(ECOLI, "fL", "Cell volume"),
        *_sizes(ECOLI, "nm", "Cell radius"),
        *_sizes(
            ECOLI,
            "μm",
            "Cell length when grown on complex medium",
            "Cell diameter",
            "Width of cells with generation times of 22 and 72 minutes",
        ),
        *_sizes(
            MOUSE,
            "μm",
            "Size of mouse embryonic stem cell",
            "Diameter of NIH/3T3 embryonic fibroblast cell",
            "Diameter of J774A .1 blood cell",
        ),
        *_sizes(MOUSE, "pL", "Oocyte volume", "Volume of NIH 3T3 fibroblasts not expressing ras"),
        *_sizes(
            MOUSE,
            "μm^3",
            "Volume of reticulocyte",
            "Mean volume of freshly isolated T cells from spleen and lymph nodes",
        ),
    ],
)
def test_an_e_coli_or_mouse_cell_size_or_ribosome_count_is_in_the_slice(changes):
    assert curated.refusal(an_entry(**changes)) is None


@pytest.mark.parametrize(
    "changes",
    [
        # The organism.
        {"organism": "Human Homo sapiens", "property": "Cell volume", "units": "μm^3"},
        {"organism": "Canyon mouse Peronyscus", "property": "Cell volume", "units": "μm^3"},
        # A count that is not of ribosomes, and a ribosome quantity that is not a count.
        ECOLI | {"property": "Number of RNA polymerases", "units": "Copies/cell"},
        ECOLI | {"property": "Number of ribosome recycling factors", "units": "Copies/cell"},
        ECOLI | {"property": "Number of mRNAs per ribosome", "units": "Copies/cell"},
        ECOLI | {"property": "Fraction of the number of ribosomes", "units": "Copies/cell"},
        ECOLI | {"property": "Number of ribosomes", "units": "Ribosomes/μm^3"},
        # The unit.
        *_sizes(ECOLI, "μl/ml/OD", "Cell volume"),
        *_sizes(MOUSE, "days", "Cell length"),
        # Molar, which differs from a length by case alone.
        *_sizes(ECOLI, "μM", "Cell length"),
        *_sizes(ECOLI, "nM", "Cell length"),
        # Something in, on or about a cell, or no cell at all.
        *_sizes(
            ECOLI,
            "nm",
            "Size of 70s (intact) of ribosome",
            "Width of cell envelope of E. coli B",
            "Cell envelope width",
            "Diameter of plasmid DNA foci in cells",
        ),
        *_sizes(
            MOUSE,
            "μm",
            "Diameter of mitochondria in cardiomyocytes",
            "Diameter of secretory granules in beta cells",
            "Synapse diameter on neurons",
            "Average width of planar Purkinje cell dendritic tree",
            "Volume of mouse blastomere at two cell stage",
            "Length of whisker",
            "Length of cell cycle",
        ),
        *(
            change
            for preposition in "at between from in of on per with within".split()
            for change in _sizes(MOUSE, "μm", f"Diameter of vesicles {preposition} cells")
        ),
        # A statistic or a difference, not a size.
        *_sizes(
            ECOLI,
            "μm",
            "Standard deviation of cell length",
            "Average change in cell size from the ancestral state",
            "Cell length increase",
        ),
        # A cell four words on is too far to be what was measured.
        *_sizes(MOUSE, "μm", "Diameter of the very small round cell"),
    ],
)
def test_the_wider_slice_stops_at_the_cell_and_at_those_two_organisms(changes):
    assert curated.refusal(an_entry(**changes)) is Refusal.OUT_OF_SCOPE


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"measurement_method": ""}, Refusal.NOT_MEASURED),
        ({"reference_pubmed_id": None}, Refusal.NO_REFERENCE),
        ({"range_fused": True}, Refusal.FUSED_RANGE),
        ({"comments": "a rule of thumb"}, Refusal.DOUBT),
    ],
)
def test_the_wider_slice_relaxes_no_other_rule(changes, reason):
    raw = an_entry(**(ECOLI | {"property": "Number of ribosomes in stationary phase"} | changes))
    assert curated.refusal(raw) is reason


@pytest.mark.parametrize("entry_id", [108946, 114286, *range(109355, 109360)])
def test_an_entry_read_and_found_wrong_is_left_out_whoever_loads_it(entry_id):
    raw = an_entry(entry_id=entry_id)
    assert curated.refusal(raw) is Refusal.NOT_WHAT_IT_NAMES
    assert curated.refusal(raw | {"entry_id": str(entry_id)}) is Refusal.NOT_WHAT_IT_NAMES
    with pytest.raises(ValueError, match="read in full"):
        curated.entry(raw)


def test_the_approximate_hedge_travels_with_the_entry():
    assert curated.entry(an_entry(range_approximate=True)).approximate is True
    assert curated.entry(an_entry()).approximate is False


def test_select_keeps_the_curated_and_counts_the_rest_by_reason():
    kept, refused = curated.select(
        [an_entry(), an_entry(entry_id=2, range_fused=True), an_entry(entry_id=3, units="N/A")]
    )
    assert [entry.entry_id for entry in kept] == [100267]
    assert refused == {Refusal.FUSED_RANGE: 1, Refusal.NO_UNIT: 1}


def test_the_loader_refuses_by_itself_whatever_its_caller_passed(engine):
    """The refusal belongs to the operation: a caller handing the loader corpus lines directly,
    without the command's selection, still cannot put a doubted entry in the tier."""
    loaded, refused = store.load_curated(
        engine,
        [
            an_entry(),
            an_entry(entry_id=2, range_fused=True),
            an_entry(entry_id=3, comments="As a rule of thumb, about 7.2"),
        ],
    )
    assert loaded == 1
    assert refused == {Refusal.FUSED_RANGE: 1, Refusal.DOUBT: 1}
    with engine.connect() as conn:
        assert list(conn.scalars(select(store.curated_entry.c.entry_id))) == [100267]


# --- the table and the command -------------------------------------------------------------


@pytest.fixture
def engine(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'review.sqlite'}")
    store.create_all(engine)
    return engine


def test_a_load_replaces_the_tier_rather_than_adding_to_it(engine):
    assert store.load_curated(engine, [an_entry(), an_entry(entry_id=2)])[0] == 2
    assert store.load_curated(engine, [an_entry(entry_id=3)])[0] == 1

    with engine.connect() as conn:
        ids = list(conn.scalars(select(store.curated_entry.c.entry_id)))
    assert ids == [3]


def test_curate_loads_the_slice_and_says_what_it_left_out(tmp_path, engine, capsys):
    corpus = tmp_path / "bionumbers.jsonl"
    lines = [
        an_entry(),
        an_entry(entry_id=2, range_one_sided=True),
        an_entry(entry_id=3, organism="Human", property="Body temperature", keywords=[]),
    ]
    corpus.write_text("\n".join(json.dumps(line) for line in lines))

    code = cli.main(["curate", "--corpus", str(corpus), "--db-url", str(engine.url)])

    assert code == 0
    out = capsys.readouterr().out
    assert "1 curated entry of 2 in the slice" in out
    assert "1 left out: a bound, not a value" in out
    assert "outside" not in out
    with engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(store.curated_entry)) == 1


def test_curate_without_a_corpus_says_so(monkeypatch, engine, capsys):
    monkeypatch.delenv(cli.CORPUS_ENV, raising=False)
    assert cli.main(["curate", "--db-url", str(engine.url)]) == 2
    assert cli.CORPUS_ENV in capsys.readouterr().err

"""T-06: family splits have no overlap and are reproducible with the same seed."""
import collections

from codeverdict.data.splits import split_families

FAMS = {121: [f"CWE121_f{i}" for i in range(20)],
        476: [f"CWE476_f{i}" for i in range(5)]}


def test_T06_every_family_exactly_once():
    s = split_families(FAMS, seed=1)
    assert set(s) == set(FAMS[121]) | set(FAMS[476])   # one split per family = no overlap


def test_T06_each_class_in_each_split():
    s = split_families(FAMS, seed=1)
    for fams in FAMS.values():
        assert {s[f] for f in fams} == {"train", "val", "test"}


def test_T06_reproducible_with_same_seed():
    assert split_families(FAMS, seed=7) == split_families(FAMS, seed=7)


def test_ratios_60_20_20():
    s = split_families({1: [str(i) for i in range(100)]}, seed=0)
    c = collections.Counter(s.values())
    assert (c["train"], c["val"], c["test"]) == (60, 20, 20)
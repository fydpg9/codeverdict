"""Family-based splits (S11, pack 5.7): no test-case family appears in two sets."""
import random


def split_families(families_by_class, ratios=(0.6, 0.2, 0.2), seed=42):
    """Return {family: 'train'|'val'|'test'}.

    Each class is split on its own, so every class appears in every set.
    With 3+ families in a class, val and test get at least one family each.
    """
    assert abs(sum(ratios) - 1.0) < 1e-9
    rng = random.Random(seed)
    out = {}
    for cls in sorted(families_by_class):
        fams = sorted(set(families_by_class[cls]))
        rng.shuffle(fams)
        n = len(fams)
        n_train = round(n * ratios[0])
        n_val = round(n * ratios[1])
        if n >= 3:
            n_train = min(n_train, n - 2)
            n_val = max(1, min(n_val, n - n_train - 1))
        for i, fam in enumerate(fams):
            if i < n_train:
                out[fam] = "train"
            elif i < n_train + n_val:
                out[fam] = "val"
            else:
                out[fam] = "test"
    return out
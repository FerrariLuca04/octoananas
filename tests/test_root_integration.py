"""Verifiche su un file Octopus reale, facoltative durante lo sviluppo locale."""

import os
from pathlib import Path

import pytest


def test_user_sample_root():
    pytest.importorskip("uproot")
    path = os.environ.get("OCTOANANAS_SAMPLE_ROOT")
    if not path or not Path(path).is_file():
        pytest.skip("Impostare OCTOANANAS_SAMPLE_ROOT per usare un file ROOT reale")

    import octoananas as oa

    with oa.open(path) as root:
        trees = root.trees()
        assert len(trees) > 0
        assert set(trees["entries"]) == set(root.groups)
        for entries, names in root.groups.items():
            assert len(names) >= 1
            assert all(trees.loc[trees["tree"] == name, "entries"].iloc[0] == entries
                       for name in names)

        # Un gruppo non deve includere TTree appartenenti a gruppi diversi.
        main = root.dataset()
        assert len(main) == main.entries
        assert main.df.index.size == main.entries
        assert "file.entry" in main.df
        if "module.good" in main.df:
            assert main.cutflow.n == int(main.df["module.good"].astype(bool).sum())

        objs = root.objects()
        for kind, cls in (("hist1d", oa.Hist1D), ("hist2d", oa.Hist2D)):
            names = objs.loc[objs["kind"] == kind, "name"].tolist()
            if names:
                hist = root.hist(names[0])
                assert isinstance(hist, cls)
                assert hist.values.ndim == (1 if kind == "hist1d" else 2)

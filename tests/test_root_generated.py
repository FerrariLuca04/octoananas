"""Verifica I/O reale quando la dipendenza uproot è disponibile."""

import numpy as np
import pytest


def test_generate_and_read_root(tmp_path):
    uproot = pytest.importorskip("uproot")
    import octoananas as oa
    path = tmp_path / "synthetic.root"
    with uproot.recreate(path) as file:
        file.mktree("module", {"good": "bool", "issignal": "bool"})
        file["module"].extend({"good": np.array([True, False, True, True]),
                               "issignal": np.array([True, True, False, True])})
        file.mktree("baseline", {"RMS": "float64"})
        file["baseline"].extend({"RMS": np.array([.01, .02, .03, .04])})
        file.mktree("short", {"value": "int32"})
        file["short"].extend({"value": np.array([1, 2], dtype=np.int32)})
        file["TH1_test"] = np.histogram([.1, .5, .9], bins=5, range=(0, 1))
        file["TH2_test"] = np.histogram2d([.1, .5, .9], [.2, .6, .7], bins=(4, 4),
                                           range=((0, 1), (0, 1)))
    with oa.open(path) as root:
        assert set(root.groups) == {4, 2}
        assert set(root.datasets) == {4, 2}
        assert root.dataset().cutflow.n == 3
        assert np.isclose(root.dataset().df["baseline.RMS"].iloc[2], .03)
        assert root.hist("TH1_test").values.sum() == 3
        assert root.hist("TH2_test").values.sum() == 3

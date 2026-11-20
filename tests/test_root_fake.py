import sys
import types
from pathlib import Path

import numpy as np
import pytest
import octoananas as oa


class Branch:
    typename = "double"

    def __init__(self, arr):
        self.arr = np.asarray(arr)

    def array(self, library="np"):
        assert library == "np"
        return self.arr


class Tree:
    def __init__(self, columns):
        self.branches = {k: Branch(v) for k, v in columns.items()}
        self.num_entries = len(next(iter(columns.values())))

    def keys(self):
        return list(self.branches)

    def __getitem__(self, key):
        return self.branches[key]


class Histogram:
    def __init__(self, two=False):
        self.two = two

    def to_numpy(self, flow=False):
        if self.two:
            return np.ones((2, 3)), np.array([0, 1, 2]), np.array([0, 1, 2, 3])
        return np.array([1, 3]), np.array([0, 1, 2])

    def variances(self, flow=False):
        return None


class FakeGraph:
    def member(self, key):
        return {"fNpoints": 2, "fX": np.array([1, 2, 0]),
                "fY": np.array([3, 4, 0])}[key]


class FakeFile:
    def __init__(self):
        self._obj = {
            "module": Tree({"good": [1, 0, 1, 1], "issignal": [1, 1, 0, 1]}),
            "baseline": Tree({"RMS": [0.01, .02, .03, .04]}),
            "other": Tree({"value": [10, 20]}),
            "AP": Histogram(),
            "freq/map": Histogram(two=True),
            "graph": FakeGraph(),
        }
        self._classes = {"module": "TTree", "baseline": "TTree", "other": "TTree",
                         "AP": "TH1D", "freq/map": "TH2D", "graph": "TGraph"}
        self.file = self
        self.closed = False

    def classnames(self, recursive=True, cycle=False):
        return self._classes

    def __getitem__(self, name):
        return self._obj[name]

    def close(self):
        self.closed = True


@pytest.fixture
def root_mock(tmp_path, monkeypatch):
    fake = FakeFile()
    monkeypatch.setitem(sys.modules, "uproot", types.SimpleNamespace(open=lambda p: fake))
    path = tmp_path / "example.root"
    path.write_bytes(b"ROOT")
    return path, fake


def test_tree_groups_and_objects(root_mock):
    path, fake = root_mock
    with oa.open(path) as root:
        assert set(root.groups) == {4, 2}
        assert len(root.groups[4]) == 2
        assert root.trees().shape[0] == 3
        assert len(root.objects(kind="hist2d")) == 1
        assert len(root.branches(entries=4)) == 3
        main = root.dataset()
        assert main.entries == 4
        assert main.cutflow.n == 3
        assert main.df.shape == (4, 4)
        assert "baseline.RMS" in main.df
        assert "other.value" not in main.df
        assert root.dataset(2).df.shape == (2, 2)
        assert root.hist("AP").values.tolist() == [1, 3]
        assert root.hist("freq/map").values.shape == (2, 3)
        assert len(root.graph("graph").x) == 2
        assert "Gruppo 4 entries" in root.summary()
    assert fake.closed


def test_projection_and_disable_defaults(root_mock):
    path, fake = root_mock
    root = oa.open(path)
    data = root.dataset(4, columns=["baseline.RMS"], apply_defaults=False)
    assert data.df.columns.tolist() == ["file.entry", "baseline.RMS"]
    assert data.cutflow.n == 4
    with pytest.raises(KeyError):
        root.dataset(4, columns=["unknown"]).df
    root.close()


def test_cli_and_strict_settings(root_mock, tmp_path):
    from octoananas.cli import main
    path, fake = root_mock
    out = tmp_path / "plot.png"
    assert main(["inspect", str(path)]) == 0
    assert main(["plot", str(path), "baseline.RMS", "--save", str(out)]) == 0
    assert out.is_file() and out.stat().st_size > 100
    root = oa.open(path, settings=oa.Settings(default_cuts={"bad": "not_here"},
                                               strict_default_cuts=True))
    with pytest.raises(KeyError):
        root.dataset().cutflow.n
    root.close()


def test_cli_plot_existing_root_histograms(root_mock, tmp_path):
    from octoananas.cli import main

    path, fake = root_mock
    output1 = tmp_path / "hist1.png"
    output2 = tmp_path / "hist2.png"
    output3 = tmp_path / "graph.png"
    assert main(["hist", str(path), "AP", "--mode", "line", "--logy", "--save", str(output1)]) == 0
    assert main(["hist", str(path), "freq/map", "--logz", "--save", str(output2)]) == 0
    assert main(["hist", str(path), "graph", "--save", str(output3)]) == 0
    assert all(p.exists() and p.stat().st_size > 100 for p in (output1, output2, output3))

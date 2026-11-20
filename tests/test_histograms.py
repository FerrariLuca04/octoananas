import numpy as np
from octoananas import Hist1D, Hist2D, RootGraph


def test_hist1d():
    h = Hist1D("AP", np.array([1., 4.]), np.array([0., 1., 3.]))
    np.testing.assert_allclose(h.centers, [0.5, 2])
    np.testing.assert_allclose(h.widths, [1., 2.])
    np.testing.assert_allclose(h.errors, [1, 2])
    for mode in ("stairs", "line", "points"):
        result = h.plot(mode=mode, logy=True)
        assert result.ax.get_yscale() == "log"
        result.close()


def test_hist2d_graph(tmp_path):
    h = Hist2D("TH2", np.array([[0, 1], [2, 3]]),
               np.array([1., 2., 3.]), np.array([1., 2., 3.]))
    result = h.plot(logx=True, logy=True, logz=True)
    assert result.ax.get_xscale() == "log"
    file = result.save(tmp_path / "figura.png")
    assert file.is_file() and file.stat().st_size > 100
    result.close()
    g = RootGraph("graph", np.array([1, 2]), np.array([2, 3]))
    result = g.plot()
    assert len(result.ax.lines) == 1
    result.close()


def test_histogram_log_bins_and_custom_style():
    import octoananas as oa
    from octoananas.plotting import histogram
    orig = oa.STYLE.copy()
    try:
        oa.set_style(font_size=14, grid=False)
        plot = histogram({"campione": [1, 2, 3, 4]}, bins=3,
                         logx=True, norm=True, range=(1, 4))
        assert plot.ax.get_xscale() == "log"
        assert len(plot.edges) == 4
        assert plot.ax.xaxis.label.get_fontsize() == 14
        plot.close()
    finally:
        oa.STYLE.clear()
        oa.STYLE.update(orig)

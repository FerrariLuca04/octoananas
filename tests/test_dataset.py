import numpy as np
import pandas as pd
import pytest
import octoananas as oa


def make_data():
    return oa.EventDataset.from_dataframe(pd.DataFrame({
        "module.good": [True, False, True, True, True],
        "module.issignal": [True, True, False, True, False],
        "baseline.RMS": [0.2, 0.3, 0.4, 0.1, 0.8],
        "optimumfilter.amplitude": [10, 11, 12, 13, 14],
        "timestamp.timestamp": [1e9, 1e9+1, 1e9+2, 1e9+3, 1e9+4],
        "timestamp.timefromstartrun": [0, 1, 2, 3, 4],
    }), default_cuts={"valid": "module.good"})


def test_defaults_raw_and_selections():
    ds = make_data()
    assert len(ds) == 5
    assert ds.cutflow.n == 4
    assert len(ds.raw) == 5
    assert ds.select("module.issignal").count == 2
    assert ds.select("module.issignal", include_defaults=False).count == 3
    ds.add_cut("rms", "baseline.RMS < 0.5")
    assert ds.cutflow.n == 3
    ds.add_cut("rms", "baseline.RMS < 0.3")
    assert ds.cutflow.n == 2
    assert ds.cutflow.labels == ["valid", "rms"]
    assert ds.cutflow.table().iloc[-1]["eventi"] == 2
    ds.drop_cut("rms")
    assert ds.cutflow.n == 4


def test_select_no_copy_and_derived():
    ds = make_data()
    view = ds.select("baseline.RMS < 0.5")
    assert view.count == 3
    assert view.source is ds
    assert ds.df.shape == (5, 6)
    derived = ds.with_column("amp_scaled", "optimumfilter.amplitude*2")
    assert "amp_scaled" not in ds.df
    np.testing.assert_array_equal(derived.df.amp_scaled, [20, 22, 24, 26, 28])


def test_draw_hist_and_scatter():
    ds = make_data()
    plot = ds.draw("optimumfilter.amplitude", bins=7, logy=True)
    assert plot.ax.get_yscale() == "log"
    assert plot.counts.sum() == 4
    plot.close()
    scatter = ds.draw("baseline.RMS:optimumfilter.amplitude", click_fields=["module.good"])
    assert scatter.ax.get_xlabel() == "optimumfilter.amplitude"
    assert scatter.ax.get_ylabel() == "baseline.RMS"
    assert len(scatter._callbacks) == 1
    scatter.close()


def test_hist2d_profile_and_groups():
    ds = make_data()
    two = ds.draw("baseline.RMS:optimumfilter.amplitude", kind="hist2d", bins=(5, 4))
    assert two.counts.sum() == 4
    two.close()
    profile = ds.profile("optimumfilter.amplitude", "baseline.RMS", bins=2, min_events=1)
    profile.close()
    overlay = ds.hist("baseline.RMS", groups={"signal": "module.issignal",
                                          "not_signal": "!module.issignal"})
    assert isinstance(overlay.counts, dict)
    assert sum(c.sum() for c in overlay.counts.values()) == 4
    overlay.close()


def test_bad_plot_params():
    ds = make_data()
    with pytest.raises(ValueError):
        ds.draw("baseline.RMS", kind="profile")
    with pytest.raises(KeyError):
        ds.scatter("baseline.RMS", "optimumfilter.amplitude", click_fields=["unknown"])


def test_scatter_pick_identifies_original_event():
    from types import SimpleNamespace
    ds = make_data()
    result = ds.scatter("optimumfilter.amplitude", "baseline.RMS",
                        cut="module.issignal", click=True)
    assert len(result._callbacks) == 1
    callback = result._callbacks[0][1]
    annotation = result._callbacks[0][2]
    callback(SimpleNamespace(artist=result.artist, ind=[0],
                             mouseevent=SimpleNamespace(x=None, y=None)))
    text = annotation.get_text()
    assert "timestamp.timestamp" in text
    assert "timestamp.timefromstartrun" in text
    assert "1000000000" in text
    result.close()


def test_scatter_click_toggles_annotation_and_dismisses_on_empty_area():
    from matplotlib.backend_bases import MouseEvent

    ds = make_data()
    result = ds.scatter("optimumfilter.amplitude", "baseline.RMS", click=True)
    result.fig.canvas.draw()
    annotation = result._callbacks[0][2]

    def click_at(position):
        x, y = position
        event = MouseEvent("button_press_event", result.fig.canvas, x, y, button=1)
        result.fig.canvas.callbacks.process("button_press_event", event)

    point = result.ax.transData.transform(result.artist.get_offsets()[0])
    empty_area = result.ax.transAxes.transform((0.2, 0.9))

    assert not annotation.get_visible()
    click_at(point)
    assert annotation.get_visible()
    click_at(point)
    assert not annotation.get_visible()
    click_at(point)
    assert annotation.get_visible()
    click_at(empty_area)
    assert not annotation.get_visible()
    result.close()


def test_with_column_preserves_named_cuts():
    ds = make_data()
    ds.add_cut("only_signal", "module.issignal")
    derived = ds.with_column("new", "baseline.RMS * 100")
    assert derived.cutflow.labels == ["valid", "only_signal"]
    assert derived.cutflow.n == 2


def test_scatter_color_by_density_counts_events_per_cell():
    ds = oa.EventDataset.from_dataframe(pd.DataFrame({
        "x": [0.0, 0.0, 0.0, 10.0],
        "y": [0.0, 0.0, 0.0, 10.0],
    }))
    plot = ds.scatter("x", "y", color_by_density=True, density_bins=2, click=False)
    np.testing.assert_array_equal(np.asarray(plot.artist.get_array()), [3, 3, 3, 1])
    assert plot.counts.sum() == 4
    assert plot.counts.max() == 3
    assert len(plot.fig.axes) == 2  # Scatter e barra della densità.
    assert plot.fig.axes[1].get_ylabel().startswith("Eventi per bin (2×2)\n")
    assert "Δx=" in plot.fig.axes[1].get_ylabel()
    assert "Δy=" in plot.fig.axes[1].get_ylabel()
    plot.close()


def test_scatter_color_by_density_click_and_overlapping_groups():
    from types import SimpleNamespace

    df = pd.DataFrame({
        "x": [0.0, 0.1, 0.2, 10.0],
        "y": [0.0, 0.1, 0.2, 10.0],
        "timestamp.timestamp": [10, 11, 12, 13],
        "timestamp.timefromstartrun": [0.0, 1.0, 2.0, 3.0],
    })
    ds = oa.EventDataset.from_dataframe(df)
    plot = ds.scatter("x", "y", color_by_density=True, density_bins=(2, 2),
                      groups={"tutti": "", "positivi": "x > 0"}, click=True)
    assert plot.counts.sum() == len(df)  # Niente conteggio doppio degli eventi comuni.
    assert len(plot._callbacks) == 1
    pick = plot._callbacks[0][1]
    annotation = plot._callbacks[0][2]
    pick(SimpleNamespace(artist=plot.artist, ind=[0],
                         mouseevent=SimpleNamespace(x=None, y=None)))
    assert annotation.get_visible()
    assert "timestamp.timefromstartrun: 0" in annotation.get_text()
    pick(SimpleNamespace(artist=plot.artist, ind=[0],
                         mouseevent=SimpleNamespace(x=None, y=None)))
    assert not annotation.get_visible()
    plot.close()


def test_scatter_color_by_density_respects_log_axes_and_rest():
    ds = oa.EventDataset.from_dataframe(pd.DataFrame({
        "x": [1.0, 1.0, 10.0, 100.0, -1.0],
        "y": [1.0, 1.0, 10.0, 100.0, 1.0],
        "is_signal": [True, True, True, False, True],
    }))
    plot = ds.scatter("x", "y", cut="is_signal", show_rest=True,
                      logx=True, logy=True, color_by_density=True, density_bins=3)
    assert plot.ax.get_xscale() == "log"
    assert plot.ax.get_yscale() == "log"
    assert plot.counts.sum() == 3  # L'evento non positivo e il resto sono esclusi.
    assert len(plot.artist.get_offsets()) == 3
    assert len(plot.fig.axes) == 2
    label = plot.fig.axes[1].get_ylabel()
    assert label.startswith("Eventi per bin (3×3)\n")
    assert "x×" in label and "y×" in label
    plot.close()


def test_scatter_color_by_density_limit_and_parameters():
    ds = oa.EventDataset.from_dataframe(pd.DataFrame({
        "x": [0.0, 0.2, 0.4, 4.0, 8.0],
        "y": [0.0, 0.2, 0.4, 4.0, 8.0],
    }))
    plot = ds.scatter("x", "y", color_by_density=True, density_bins=2,
                      xlim=(-1, 1), ylim=(-1, 1), density_log=False, cmap="plasma")
    assert plot.counts.sum() == 3  # Solo i punti nel range indicato.
    assert plot.artist.norm.__class__.__name__ == "Normalize"
    assert plot.artist.get_cmap().name == "plasma"
    plot.close()

    with pytest.raises(ValueError, match="density_bins"):
        ds.scatter("x", "y", color_by_density=True, density_bins=1)
    with pytest.raises(ValueError, match="color_by_density"):
        ds.scatter("x", "y", color_by_density=True, color="red")

    empty = oa.EventDataset.from_dataframe(pd.DataFrame({"x": [], "y": []}))
    plot = empty.scatter("x", "y", color_by_density=True)
    assert plot.counts is None
    assert len(plot.fig.axes) == 1
    plot.close()

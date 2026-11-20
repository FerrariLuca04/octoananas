import numpy as np
import pandas as pd
import pytest
import octoananas as oa


def test_fit_gaussian():
    rng = np.random.default_rng(12)
    x = rng.normal(loc=4.0, scale=0.7, size=8000)
    fit = oa.fit_hist(x, model="gauss", bins=65, range=(0, 8))
    assert fit.success
    assert abs(fit["mu"]-4) < 0.05
    assert abs(fit["sigma"]-0.7) < 0.05
    assert 1.5 < fit.fwhm()[0] < 1.8
    assert fit.ndf == 62
    p = fit.plot()
    p.close()


def test_fit_calibration():
    a = np.array([1., 2., 3., 4., 5.])
    en = 2 * a + 0.1 * a*a
    fit = oa.fit_calibration(a, np.full(5, .01), en, model="quad0")
    np.testing.assert_allclose(fit(a), en, atol=1e-8)
    assert fit.ndf == 3
    fit.plot().close()


def test_stabilization_band():
    rng = np.random.default_rng(2)
    baseline = np.linspace(-1, 1, 500)
    amp = 10 + .2*baseline + rng.normal(0, .01, len(baseline))
    fit = oa.fit_stabilization(baseline, amp, np.ones(len(amp), bool))
    corrected = fit.apply(amp, baseline)
    assert abs(np.polyfit(baseline, corrected, 1)[0]) < .05
    time_fit = oa.fit_stabilization(np.arange(500), amp, np.ones(500, bool),
                                    method="time", events_per_node=25)
    assert len(time_fit.nodes_x) > 10
    bc = oa.fit_band(baseline, amp, np.ones(500, bool), (-1, 1), nbins=6,
                     deg_center=1, deg_width=0, min_per_bin=20)
    assert bc.mask(baseline, amp).sum() > 400


def test_pileup_and_live_time():
    df = pd.DataFrame({"module.triggersample": [10, 13, 40, 41]})
    out = oa.add_pileup_column(df, fs=10, window=1., pretrigger=.5)
    np.testing.assert_array_equal(out, [1, 1, 1, 1])
    assert oa.live_time(100, [(10, 30), (20, 40), (90, 105)]) == 60
    np.testing.assert_array_equal(oa.outside_intervals([0, 10, 20], [(5, 15)]), [1, 0, 1])


def test_pipeline(tmp_path):
    rng = np.random.default_rng(1)
    a = rng.normal(1., .02, 200)
    ref = np.linspace(-1, 1, 200)
    df = pd.DataFrame({"amplitude": a+.1*ref, "baseline": ref,
                       "module.good": np.ones(200, bool)})
    cal = oa.fit_calibration(np.array([1., 2., 3.]), np.full(3, .01),
                             np.array([2., 4., 6.]), model="lin0")
    flow = (oa.Analysis(df)
            .add_cut("valid", "module.good")
            .add_column("double", "amplitude*2")
            .add_stabilization("stable", amplitude="amplitude", reference="baseline",
                               select="amplitude > 0", deg=1)
            .add_calibration("energy", amplitude="stable", calibration=cal)
            .add_cut("energy_cut", "energy > 1.5"))
    result = flow.run()
    assert "energy" in result.selected
    assert len(result.selected) == 200
    assert "stable" not in df
    assert result.table().iloc[-1]["eventi"] == 200
    assert result.save_events(tmp_path / "events.csv").exists()
    assert result.save_summary(tmp_path / "summary.json").exists()
    assert flow.save_recipe(tmp_path / "recipe.json").exists()
    plot = result.draw("energy", bins=10)
    plot.close()


def test_cutflow_nminusone():
    df = pd.DataFrame({"v": [0, 1, 2, 3]})
    flow = oa.CutFlow(df).add("min", "v>=1").add("max", "v<=2")
    assert flow.n == 2
    assert flow.mask(exclude=["max"]).sum() == 3
    assert flow.mask(before="max").sum() == 3
    flow.add("max", "v<=3")
    assert flow.n == 3

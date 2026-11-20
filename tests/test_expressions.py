import numpy as np
import pandas as pd
import pytest
import octoananas as oa


@pytest.fixture
def df():
    return pd.DataFrame({"module.good": [True, True, False, True],
                         "module.issignal": [True, False, True, True],
                         "baseline.RMS": [0.001, 0.04, 0.003, 0.09],
                         "optimumfilter.amplitude": [2., 3., 4., 5.]})


def test_root_logic(df):
    m = oa.evaluate(df, "module.issignal && baseline.RMS < 0.01")
    np.testing.assert_array_equal(m, [True, False, True, False])
    np.testing.assert_array_equal(oa.evaluate(df, "!module.good"), [False, False, True, False])
    np.testing.assert_array_equal(oa.evaluate(df, "module.good || baseline.RMS < 0.01"),
                                  [True, True, True, True])


def test_math_chained_comparison(df):
    z = oa.evaluate(df, "TMath::Sqrt(optimumfilter.amplitude**2)+baseline.RMS")
    np.testing.assert_allclose(z, [2.001, 3.04, 4.003, 5.09])
    np.testing.assert_array_equal(oa.evaluate(df, "0.002 < baseline.RMS < 0.05"),
                                  [False, True, True, False])


def test_unknown_branch_hints(df):
    with pytest.raises(ValueError, match="Branch.*non trovato"):
        oa.evaluate(df, "baseline.RMSS > 0")


def test_no_arbitrary_execution(df):
    with pytest.raises(ValueError):
        oa.evaluate(df, "__import__('os').system('id')")
    with pytest.raises(ValueError):
        oa.evaluate(df, "module.good.__class__")
    with pytest.raises(ValueError):
        oa.evaluate(df, "(1).__class__")


def test_shape_and_refs(df):
    with pytest.raises(ValueError):
        oa.evaluate(df, np.ones(2))
    assert oa.referenced_branches("module.good && baseline.RMS < 0.2") == {
        "module.good", "baseline.RMS"}


def test_zero_nan_mask():
    np.testing.assert_array_equal(oa.as_mask([0., np.nan, 0.5, -2., np.inf]),
                                  [False, False, True, True, False])

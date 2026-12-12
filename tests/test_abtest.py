import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.proportion import proportions_ztest

from ecommerce.abtest import (
    analyse,
    bootstrap_diff_ci,
    minimum_detectable_effect,
    peeking_false_positive_rate,
    required_sample_size,
    srm_test,
    two_proportion_test,
)


def test_srm_passes_for_an_even_split_and_flags_a_skewed_one():
    assert srm_test(50_000, 50_000) == pytest.approx(1.0)
    assert srm_test(50_000, 51_000) < 0.01


def test_two_proportion_test_matches_statsmodels():
    rng = np.random.default_rng(0)
    a = rng.binomial(1, 0.20, 10_000)
    b = rng.binomial(1, 0.21, 10_000)
    result = two_proportion_test(a, b, metric="m")
    _, expected_p = proportions_ztest([b.sum(), a.sum()], [len(b), len(a)])
    assert result.p_value == pytest.approx(expected_p)
    assert result.ci_low < result.diff < result.ci_high
    assert result.diff == pytest.approx(b.mean() - a.mean())


def test_bootstrap_ci_agrees_with_normal_approximation_on_large_samples():
    rng = np.random.default_rng(1)
    a = rng.binomial(1, 0.19, 40_000)
    b = rng.binomial(1, 0.18, 40_000)
    wald = two_proportion_test(a, b, metric="m")
    low, high, _ = bootstrap_diff_ci(a, b, n_resamples=4_000)
    assert low == pytest.approx(wald.ci_low, abs=5e-4)
    assert high == pytest.approx(wald.ci_high, abs=5e-4)


def test_bootstrap_handles_continuous_metrics():
    rng = np.random.default_rng(2)
    a, b = rng.exponential(50, 2_000), rng.exponential(50, 2_000) + 10
    low, high, _ = bootstrap_diff_ci(a, b, n_resamples=500)
    assert low < 10 < high


def test_power_functions_are_consistent_with_each_other():
    mde = minimum_detectable_effect(0.19, 20_000)
    assert required_sample_size(0.19, mde) == pytest.approx(20_000, rel=0.01)


def test_more_peeking_means_more_false_positives():
    one = peeking_false_positive_rate(0.2, 20_000, looks=1, n_sims=4_000)
    many = peeking_false_positive_rate(0.2, 20_000, looks=10, n_sims=4_000)
    assert one == pytest.approx(0.05, abs=0.015)
    assert many > 2 * one


def test_analyse_detects_a_planted_effect():
    rng = np.random.default_rng(3)
    n = 20_000
    df = pd.DataFrame(
        {
            "version": ["gate_30"] * n + ["gate_40"] * n,
            "retention_1": rng.binomial(1, 0.45, 2 * n).astype(bool),
            "retention_7": np.r_[rng.binomial(1, 0.20, n), rng.binomial(1, 0.17, n)].astype(bool),
            "sum_gamerounds": rng.poisson(50, 2 * n),
        }
    )
    result = analyse(df)
    assert not result["srm"]["flagged"]
    retention_7 = result["tests"][0]
    assert retention_7["metric"] == "retention_7"
    assert retention_7["p_value"] < 0.001
    assert retention_7["ci_high"] < 0

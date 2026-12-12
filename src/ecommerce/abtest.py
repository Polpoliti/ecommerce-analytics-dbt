"""A/B test analysis of the Cookie Cats experiment.

Players were randomly given the first progress gate at level 30 (control) or
level 40 (treatment). The question: does moving the gate change retention?

The analysis follows the order a careful analyst would use:

1. **Sample ratio mismatch (SRM):** is the split the 50/50 it should be? If not,
   randomisation or logging may be broken and every other result is suspect.
2. **Primary metric:** 7-day retention, a two-proportion z-test with a 95% CI.
3. **Secondary metrics:** 1-day retention and game rounds (heavy-tailed, so a
   Mann-Whitney U test), with a Holm correction for testing several metrics.
4. **Bootstrap:** a distribution-free CI for the primary effect, as a check.
5. **Power:** the smallest effect this sample could reliably detect, and the
   sample size a planned test would have needed.
6. **Peeking:** a simulation of how checking results early inflates false positives.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "raw" / "cookie_cats.csv"
REPORT_PATH = ROOT / "reports" / "ab_results.json"

CONTROL, TREATMENT = "gate_30", "gate_40"
ALPHA = 0.05
SRM_ALPHA = 0.01  # stricter, as is common: an SRM alarm should rarely be a false one
SEED = 42


@dataclass
class ProportionTest:
    """Result of comparing a conversion rate between two groups."""

    metric: str
    rate_control: float
    rate_treatment: float
    diff: float  # treatment - control, in absolute terms (0.01 = 1 point)
    ci_low: float
    ci_high: float
    relative_lift: float
    p_value: float


def srm_test(n_control: int, n_treatment: int, expected_share: float = 0.5) -> float:
    """Chi-square goodness-of-fit p-value for the observed split."""
    total = n_control + n_treatment
    expected = [total * expected_share, total * (1 - expected_share)]
    return float(stats.chisquare([n_control, n_treatment], f_exp=expected).pvalue)


def two_proportion_test(
    control: np.ndarray, treatment: np.ndarray, metric: str, alpha: float = ALPHA
) -> ProportionTest:
    """Two-sided z-test with a pooled SE, and an unpooled Wald CI for the difference."""
    n1, n2 = len(control), len(treatment)
    p1, p2 = control.mean(), treatment.mean()
    pooled = (control.sum() + treatment.sum()) / (n1 + n2)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se_pooled
    p_value = 2 * stats.norm.sf(abs(z))

    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    diff = p2 - p1
    return ProportionTest(
        metric=metric,
        rate_control=float(p1),
        rate_treatment=float(p2),
        diff=float(diff),
        ci_low=float(diff - z_crit * se),
        ci_high=float(diff + z_crit * se),
        relative_lift=float(diff / p1),
        p_value=float(p_value),
    )


def bootstrap_diff_ci(
    control: np.ndarray,
    treatment: np.ndarray,
    n_resamples: int = 5_000,
    alpha: float = ALPHA,
    seed: int = SEED,
) -> tuple[float, float, np.ndarray]:
    """Percentile bootstrap CI for the difference in means (treatment - control).

    Binary metrics are resampled through their counts (binomial draws), which
    is exactly equivalent to resampling rows and thousands of times faster.
    """
    rng = np.random.default_rng(seed)
    if set(np.unique(np.concatenate([control, treatment]))) <= {0, 1}:
        b1 = rng.binomial(len(control), control.mean(), n_resamples) / len(control)
        b2 = rng.binomial(len(treatment), treatment.mean(), n_resamples) / len(treatment)
    else:
        idx1 = rng.integers(0, len(control), (n_resamples, len(control)))
        idx2 = rng.integers(0, len(treatment), (n_resamples, len(treatment)))
        b1, b2 = control[idx1].mean(axis=1), treatment[idx2].mean(axis=1)
    diffs = b2 - b1
    low, high = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high), diffs


def minimum_detectable_effect(
    baseline: float, n_per_group: int, alpha: float = ALPHA, power: float = 0.8
) -> float:
    """Smallest absolute drop from ``baseline`` detectable with the given power."""
    analysis = NormalIndPower()
    effect = analysis.solve_power(nobs1=n_per_group, alpha=alpha, power=power, ratio=1.0)
    # Invert Cohen's h = 2*asin(sqrt(p1)) - 2*asin(sqrt(p2)) for p2 below baseline.
    p2 = np.sin(np.arcsin(np.sqrt(baseline)) - effect / 2) ** 2
    return float(baseline - p2)


def required_sample_size(
    baseline: float, mde: float, alpha: float = ALPHA, power: float = 0.8
) -> int:
    """Players per group needed to detect an absolute change of ``mde``."""
    effect = abs(proportion_effectsize(baseline, baseline - mde))
    n = NormalIndPower().solve_power(effect_size=effect, alpha=alpha, power=power, ratio=1.0)
    return int(np.ceil(n))


def peeking_false_positive_rate(
    rate: float,
    n_per_group: int,
    looks: int,
    n_sims: int = 2_000,
    alpha: float = ALPHA,
    seed: int = SEED,
) -> float:
    """Share of A/A tests (no real effect) declared significant at *any* of ``looks``.

    Simulates checking the test at equally spaced points and stopping at the
    first p < alpha. With one look this is ~alpha; with more looks it grows,
    which is why "peeking" inflates false positives.
    """
    rng = np.random.default_rng(seed)
    step = n_per_group // looks
    # Conversions in each batch for both groups: shape (sims, looks).
    a = rng.binomial(step, rate, (n_sims, looks)).cumsum(axis=1)
    b = rng.binomial(step, rate, (n_sims, looks)).cumsum(axis=1)
    n = step * np.arange(1, looks + 1)
    pooled = (a + b) / (2 * n)
    se = np.sqrt(pooled * (1 - pooled) * 2 / n)
    z = (b - a) / n / se
    significant = 2 * stats.norm.sf(np.abs(z)) < alpha
    return float(significant.any(axis=1).mean())


def analyse(df: pd.DataFrame) -> dict:
    """Run the full analysis and return a JSON-serialisable summary."""
    ctrl, trt = df[df["version"] == CONTROL], df[df["version"] == TREATMENT]
    n_c, n_t = len(ctrl), len(trt)

    srm_p = srm_test(n_c, n_t)
    if srm_p < SRM_ALPHA:
        logger.warning("Sample ratio mismatch: %d vs %d (p=%.4f)", n_c, n_t, srm_p)

    tests = [
        two_proportion_test(ctrl[m].to_numpy(int), trt[m].to_numpy(int), metric=m)
        for m in ("retention_7", "retention_1")
    ]
    rounds_p = float(stats.mannwhitneyu(trt["sum_gamerounds"], ctrl["sum_gamerounds"]).pvalue)
    raw_p = [t.p_value for t in tests] + [rounds_p]
    _, holm_p, _, _ = multipletests(raw_p, alpha=ALPHA, method="holm")

    boot_low, boot_high, _ = bootstrap_diff_ci(
        ctrl["retention_7"].to_numpy(int), trt["retention_7"].to_numpy(int)
    )
    baseline7 = tests[0].rate_control

    return {
        "groups": {
            "control": CONTROL,
            "treatment": TREATMENT,
            "n_control": n_c,
            "n_treatment": n_t,
        },
        "srm": {"p_value": srm_p, "alpha": SRM_ALPHA, "flagged": srm_p < SRM_ALPHA},
        "tests": [asdict(t) for t in tests],
        "game_rounds": {
            "median_control": float(ctrl["sum_gamerounds"].median()),
            "median_treatment": float(trt["sum_gamerounds"].median()),
            "mean_control": float(ctrl["sum_gamerounds"].mean()),
            "mean_treatment": float(trt["sum_gamerounds"].mean()),
            "mann_whitney_p": rounds_p,
        },
        "holm_adjusted_p": dict(
            zip(["retention_7", "retention_1", "sum_gamerounds"], map(float, holm_p), strict=True)
        ),
        "bootstrap_retention_7_ci": [boot_low, boot_high],
        "power": {
            "mde_retention_7_at_80pct_power": minimum_detectable_effect(baseline7, min(n_c, n_t)),
            "n_per_group_for_1pt_drop": required_sample_size(baseline7, 0.01),
            "n_per_group_for_half_pt_drop": required_sample_size(baseline7, 0.005),
        },
        "peeking_false_positive_rate": {
            str(looks): peeking_false_positive_rate(baseline7, min(n_c, n_t), looks)
            for looks in (1, 5, 10, 20)
        },
    }


def main() -> None:
    """Analyse the experiment and write ``reports/ab_results.json``."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--out", type=Path, default=REPORT_PATH)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    results = analyse(pd.read_csv(args.data))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2))
    logger.info("Wrote %s", args.out)


if __name__ == "__main__":
    main()

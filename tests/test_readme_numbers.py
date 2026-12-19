"""The numbers quoted in the README and the dashboard match the committed results.

The README is written by hand, so these tests stop it from drifting away from the
exports in ``app/data`` and the A/B results in ``reports/ab_results.json``.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text()
APP = (ROOT / "app" / "streamlit_app.py").read_text()
AB = json.loads((ROOT / "reports" / "ab_results.json").read_text())


def test_ab_p_values_are_labelled_raw_and_holm_in_the_readme():
    raw = AB["tests"][0]["p_value"]
    holm = AB["holm_adjusted_p"]["retention_7"]
    assert f"p = {raw:.4f}" in README
    assert f"{holm:.3f} after Holm" in README


def test_dashboard_summary_card_names_the_holm_p_value():
    summary = APP[APP.index('<div class="tag">Experiment</div>') :]
    summary = summary[: summary.index("</div>\n</div>")]
    assert 'holm_adjusted_p"]["retention_7"]' in summary

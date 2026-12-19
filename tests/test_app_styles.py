"""The dashboard's CSS targets elements that Streamlit actually renders.

Streamlit renames its internal test ids between versions; a rule aimed at an old name
silently stops applying (this is how the chart cards once lost their white background).
"""

import re
from pathlib import Path

APP = (Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py").read_text()

RETIRED_SELECTORS = ["stVerticalBlockBorderWrapper", 'button[data-baseweb="tab"]']


def test_no_css_aimed_at_retired_streamlit_elements():
    used = [s for s in RETIRED_SELECTORS if s in APP]
    assert not used, f"selectors Streamlit no longer renders: {used}"


def test_every_card_uses_the_styled_card_helper():
    assert "st.container(border=True)" not in APP.replace(
        'st.container(border=True, key=f"card-', ""
    )
    assert re.search(r'key=f"card-\{', APP)
    assert 'div[class*="st-key-card-"]' in APP

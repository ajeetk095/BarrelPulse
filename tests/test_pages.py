"""Page smoke tests with Streamlit's AppTest (runs in CI where Streamlit is installed)."""
import os
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = lambda n: os.path.join(ROOT, "views", f"{n}.py")


def _at(path, **state):
    at = AppTest.from_file(path, default_timeout=600)
    for k, v in state.items():
        at.session_state[k] = v
    return at.run()


def test_full_app_renders_home_with_header_and_footer():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=600).run()
    assert not at.exception
    assert any("Overview" in m.value for m in at.markdown)


@pytest.mark.parametrize("page", ["settings", "legal"])
def test_simple_pages(page):
    assert not _at(V(page)).exception


def test_market_page_idle_shows_empty_state_and_no_exception():
    at = _at(V("market_simulation"), **{"mkt.source": "Demo (synthetic data)"})
    assert not at.exception and "mkt.result" not in at.session_state


def test_market_page_runs_demo_simulation_end_to_end():
    at = _at(V("market_simulation"), **{"mkt.source": "Demo (synthetic data)", "mkt.top_n": 8, "mkt.paths": 1000, "mkt.horizon": 60})
    at.button(key="mkt.run").click().run()
    assert not at.exception
    out = at.session_state["mkt.result"]
    assert out["res"].paths.shape == (1000, 61) and out["bundle"].is_synthetic
    # changing a setting afterwards flags the results as stale instead of crashing
    at.slider(key="mkt.horizon").set_value(90).run()
    assert not at.exception and any("Settings changed" in m.value for m in at.markdown)


def test_market_page_filters_country_and_empty_result():
    at = _at(V("market_simulation"), **{"mkt.countries": ["Japan"], "mkt.source": "Demo (synthetic data)"})
    assert not at.exception
    at = _at(V("market_simulation"), **{"mkt.countries": ["Japan"], "mkt.sectors": ["Energy"]})
    assert not at.exception and any("No companies match" in m.value for m in at.markdown)


def test_regime_lab_requires_run_button():
    at = _at(V("simulation_lab"))
    assert not at.exception and "lab.result" not in at.session_state
    at.button(key="lab.run").click().run()
    assert not at.exception and "lab.result" in at.session_state

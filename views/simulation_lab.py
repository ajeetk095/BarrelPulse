import pandas as pd
import streamlit as st

from core import gwp3_charts as X
from core import gwp3_config as G
from core import gwp3_pipeline as P
from ui import components as ui
from ui import controls as ctl
from ui import state

ui.page_header("Regime simulation lab", "Configure every parameter and time range, run the whole HMM + Bayesian-network pipeline, then inspect and export the results.", "Simulation")

# ---------------------------------------------------------------- 1 configuration
ui.section("1 · Configuration", "Data source, time range, splits, HMM, network and design settings.")
cfg = ctl.sim_controls("lab", "latest")
ctl.data_banner(cfg)

# ---------------------------------------------------------------- 2 run
ui.section("2 · Run simulation", "Checks run before every fit; the run button is disabled while an error remains.")
errors, warns, oks = [], [], []
try:
    n_months = len(P.load_panel(cfg))
except Exception as exc:  # noqa: BLE001
    n_months = 0
    errors.append(f"Data could not be prepared for this window ({type(exc).__name__}). Widen the time range or press Reset all.")
if n_months >= 60:
    oks.append(f"{n_months} usable months in the selected window (minimum 60).")
elif not errors:
    errors.append(f"Only {n_months} usable months in this window — at least 60 are required. Choose an earlier start month.")
test_share = 1 - cfg.train_frac - cfg.val_frac
if test_share < 0.05:
    errors.append("Training + validation shares leave less than 5% for testing.")
elif n_months and round(n_months * test_share) < 12:
    warns.append(f"Test block is only ~{round(n_months * test_share)} months — conclusions will be weak.")
else:
    oks.append(f"Chronological split {cfg.train_frac:.0%} / {cfg.val_frac:.0%} / {test_share:.0%}.")
if not cfg.scores:
    errors.append("Select at least one scoring function.")
for e in errors:
    ui.callout("err", "Fix before running", e)
for w in warns:
    ui.callout("warn", "Heads-up", w)
if oks and not errors:
    st.caption(" · ".join(f":material/check_circle: {o}" for o in oks))

run = st.button("Run simulation", type="primary", icon=":material/play_arrow:", disabled=bool(errors), key="lab.run")
if run:
    bar = st.progress(0.0, text="Validating configuration…")
    with st.status("Running simulation…", expanded=True) as status:
        try:
            st.write("Preparing the monthly panel and features")
            bar.progress(0.25, text="Fitting the HMM and Bayesian networks on the training block…")
            res_new = P.run_cached(cfg)
            bar.progress(0.9, text="Computing metrics…")
            st.session_state["lab.result"] = (cfg, res_new)
            state.log_activity("simulation", "Regime simulation", f"{len(res_new.prep.panel)} months · test acc {ui.pct(res_new.metrics['test']['accuracy'])}")
            bar.progress(1.0, text="Done")
            status.update(label="Simulation complete", state="complete", expanded=False)
        except Exception as exc:  # noqa: BLE001
            status.update(label="Simulation failed", state="error")
            ui.callout("err", "This parameter combination could not be fitted",
                       f"{type(exc).__name__}: {str(exc)[:200]}. Try widening the time range, using fewer states, or pressing Reset all.")
            state.notify("err", "Regime simulation failed for the chosen settings.")
            st.session_state.pop("lab.result", None)

# ---------------------------------------------------------------- 3 results
ui.section("3 · Results")
stored = st.session_state.get("lab.result")
if stored is None:
    ui.empty_state("No results yet", "Set your configuration above and press **Run simulation**.")
    ui.disclaimer()
    st.stop()
ran_cfg, res = stored
if ran_cfg != cfg:
    ui.callout("warn", "Settings changed since the last run", "The results below belong to the previous settings. Press **Run simulation** to refresh them.")
m_v, m_t = res.metrics["val"], res.metrics["test"]
ui.kpis([("Months used", str(len(res.prep.panel)), f"{res.prep.raw.index[0]:%b %Y} → {res.prep.raw.index[-1]:%b %Y}", ""),
         ("Selected score", res.selected.upper(), "chosen on validation", "acc"),
         ("Validation acc.", ui.pct(m_v["accuracy"]), f"majority {ui.pct(m_v['majority_acc'])}", ""),
         ("Test acc.", ui.pct(m_t["accuracy"]), f"majority {ui.pct(m_t['majority_acc'])}", "bear" if m_t["accuracy"] < m_t["majority_acc"] else "bull")])
if m_t["accuracy"] < m_t["majority_acc"]:
    ui.callout("warn", "Below the naive baseline", "With these settings the network does not beat always predicting the most common regime on the test block.")
t1, t2, t3, t4 = st.tabs(["3D regime space", "Regimes over time", "Network & scores", "Metrics & export"])
with t1:
    only = st.multiselect("Show regimes", list(G.REGIMES), default=list(G.REGIMES), key="lab.show")
    lab = res.prep.regimes_viterbi
    raw = res.prep.raw
    if only:
        st.plotly_chart(X.fig3d_feature_space(raw[lab.isin(only)], lab[lab.isin(only)]), width="stretch")
        st.caption("Drag to rotate, scroll to zoom. Features and labels as defined in Methodology.")
    else:
        ui.empty_state("No regime selected", "Pick at least one regime to draw the chart.")
with t2:
    st.plotly_chart(X.fig_filtered_probs(res.prep.probs_filtered, res.prep.split), width="stretch")
    blk = st.radio("Block", ["val", "test"], horizontal=True, key="lab.blk")
    y = res.prep.panel.loc[res.prep.split.reindex(res.prep.panel.index) == blk, "WTI_Regime"]
    st.plotly_chart(X.fig_actual_vs_pred(y, res.pred[blk], f"Actual vs predicted ({blk})"), width="stretch")
with t3:
    st.dataframe(res.candidates.style.format({"val_accuracy": "{:.1%}", "val_log_loss": "{:.3f}"}), width="stretch")
    st.plotly_chart(X.fig_dag(res.bn), width="stretch")
with t4:
    st.dataframe(pd.DataFrame(res.metrics).T.style.format(precision=3), width="stretch")
    out = pd.concat({"actual": res.prep.panel["WTI_Regime"], "predicted_val": res.pred["val"], "predicted_test": res.pred["test"]}, axis=1)
    st.download_button("Download labels & predictions (CSV)", out.to_csv().encode(), "barrelpulse_regime_simulation.csv", "text/csv",
                       icon=":material/download:", on_click=state.log_activity, args=("report", "Exported regime simulation CSV", "labels & predictions"))
ui.disclaimer()

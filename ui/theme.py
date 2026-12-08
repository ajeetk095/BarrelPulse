"""Design system: one set of tokens (``core.config.THEME``) → one stylesheet.

Scale: spacing 4/8/12/16/24/32 px, radius 8 (controls) / 12 (cards), one accent (cyan), gold = warning,
regime colours reserved for regimes. Body text contrast ≥ 7:1, focus rings always visible, motion respects the user's setting.
"""
from __future__ import annotations

import streamlit as st

from core import config as C

T = C.THEME

CSS = f"""
:root {{ --bg:{T['bg']}; --surface:{T['surface']}; --surface2:{T['surface2']}; --border:{T['border']}; --text:{T['text']};
  --muted:{T['muted']}; --accent:{T['accent']}; --gold:{T['gold']}; --bull:{T['bull']}; --bear:{T['bear']}; --stag:{T['stagnant']}; --info:{T['info']};
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:32px; --r-ctl:8px; --r-card:12px;
  --shadow:0 1px 2px rgba(0,0,0,.4), 0 4px 16px rgba(0,0,0,.25); --content-w:1280px; }}
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {{ font-family:{C.FONT_STACK} !important; }}
.stApp {{ background: radial-gradient(1100px 520px at 12% -8%, rgba(34,211,238,.10), transparent 60%), var(--bg); color: var(--text); }}
header[data-testid="stHeader"] {{ background: rgba(11,15,20,.85); backdrop-filter: blur(6px); }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ max-width: var(--content-w) !important; padding: 4.5rem var(--s5) var(--s6) var(--s5); }}
h1,h2,h3,h4 {{ letter-spacing:-.01em; font-weight:600; color:var(--text); }}
h1 {{ font-size:2rem; }} h2 {{ font-size:1.45rem; margin-top:var(--s5); }} h3 {{ font-size:1.15rem; }}
p, li {{ font-size:1rem; line-height:1.6; }}
a {{ color:var(--accent); }}
code {{ font-family:{C.MONO_STACK} !important; color:var(--gold); background:var(--surface2); border-radius:4px; padding:1px 5px; font-size:.9em; }}
:focus-visible {{ outline:2px solid var(--accent) !important; outline-offset:2px; }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation:none !important; transition:none !important; scroll-behavior:auto !important; }} }}

/* sidebar = navigation only */
section[data-testid="stSidebar"] {{ background:var(--surface); border-right:1px solid var(--border); }}
section[data-testid="stSidebar"] * {{ font-size:.95rem; }}

/* app header */
.bp-brand {{ display:flex; align-items:center; gap:var(--s3); min-height:44px; }}
.bp-brand svg {{ width:36px; height:36px; flex:none; }}
.bp-brand .name {{ font-size:1.25rem; font-weight:600; letter-spacing:.01em; line-height:1.1; }}
.bp-brand .name b {{ color:var(--accent); font-weight:600; }}
.bp-brand .tag {{ color:var(--muted); font-size:.8rem; }}
.bp-hr {{ border:0; border-top:1px solid var(--border); margin:var(--s2) 0 var(--s4) 0; }}

/* page header + breadcrumb */
.bp-crumb {{ color:var(--muted); font-size:.85rem; margin-bottom:var(--s1); }}
.bp-crumb b {{ color:var(--text); font-weight:500; }}
.bp-title {{ font-size:2rem; font-weight:600; line-height:1.15; margin:0 0 var(--s1) 0; }}
.bp-sub {{ color:var(--muted); font-size:1.05rem; max-width:62rem; margin-bottom:var(--s4); }}
.bp-sec {{ margin:var(--s5) 0 var(--s1) 0; padding-bottom:var(--s2); border-bottom:1px solid var(--border); font-size:1.25rem; font-weight:600; }}
.bp-secd {{ color:var(--muted); margin-bottom:var(--s3); }}

/* hero */
.bp-hero {{ background:linear-gradient(135deg, rgba(34,211,238,.12), rgba(17,24,32,.9) 55%); border:1px solid var(--border);
  border-radius:var(--r-card); padding:var(--s6); margin-bottom:var(--s4); box-shadow:var(--shadow); }}
.bp-hero .big {{ font-size:2.6rem; font-weight:700; letter-spacing:-.02em; line-height:1.05; }}
.bp-hero .big b {{ color:var(--accent); }}
.bp-hero .lead {{ font-size:1.1rem; color:var(--text); max-width:46rem; margin:var(--s3) 0 var(--s2) 0; }}

/* cards, KPIs, badges, callouts */
.bp-card {{ background:var(--surface); border:1px solid var(--border); border-radius:var(--r-card); padding:var(--s4); height:100%; box-shadow:var(--shadow); }}
.bp-card h4 {{ margin:0 0 var(--s2) 0; font-size:1.05rem; color:var(--accent); }}
.bp-card p, .bp-card div {{ color:var(--text); font-size:.97rem; }}
.bp-card .muted {{ color:var(--muted); }}
.bp-kpi {{ background:var(--surface); border:1px solid var(--border); border-top:3px solid var(--accent); border-radius:var(--r-card); padding:var(--s3) var(--s4); height:100%; }}
.bp-kpi .l {{ color:var(--muted); font-size:.8rem; letter-spacing:.05em; text-transform:uppercase; }}
.bp-kpi .v {{ font-size:1.6rem; font-weight:600; margin-top:2px; font-family:{C.MONO_STACK}; }}
.bp-kpi .s {{ color:var(--muted); font-size:.85rem; margin-top:2px; }}
.bp-kpi.bull .v {{ color:var(--bull); }} .bp-kpi.bear .v {{ color:var(--bear); }} .bp-kpi.stag .v {{ color:var(--stag); }} .bp-kpi.acc .v {{ color:var(--accent); }}
.bp-badge {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:.8rem; font-weight:500; border:1px solid var(--border); background:var(--surface2); color:var(--text); margin:0 6px 4px 0; }}
.bp-badge.ok {{ border-color:var(--bull); color:var(--bull); }} .bp-badge.warn {{ border-color:var(--gold); color:var(--gold); }}
.bp-badge.err {{ border-color:var(--bear); color:var(--bear); }} .bp-badge.info {{ border-color:var(--info); color:var(--info); }}
.bp-callout {{ border-radius:10px; padding:var(--s3) var(--s4); margin:var(--s2) 0 var(--s3) 0; border:1px solid var(--border); border-left-width:4px; background:var(--surface); }}
.bp-callout .t {{ font-weight:600; margin-bottom:var(--s1); }}
.bp-callout.plain {{ border-left-color:var(--info); }} .bp-callout.warn {{ border-left-color:var(--gold); }}
.bp-callout.note {{ border-left-color:var(--accent); }} .bp-callout.ok {{ border-left-color:var(--bull); }} .bp-callout.err {{ border-left-color:var(--bear); }}
.bp-empty {{ text-align:center; border:1px dashed var(--border); border-radius:var(--r-card); padding:var(--s5) var(--s4); color:var(--muted); background:var(--surface); }}
.bp-empty b {{ display:block; color:var(--text); font-size:1.05rem; margin-bottom:var(--s1); }}
.bp-feed {{ list-style:none; margin:0; padding:0; }} .bp-feed li {{ padding:var(--s2) 0; border-bottom:1px solid var(--border); font-size:.95rem; }}
.bp-feed li:last-child {{ border-bottom:0; }} .bp-feed .when {{ color:var(--muted); font-size:.8rem; display:block; }}

/* footer */
.bp-foot {{ color:var(--muted); font-size:.88rem; border-top:1px solid var(--border); margin-top:var(--s6); padding-top:var(--s4); }}
.bp-foot b {{ color:var(--text); }}
.bp-disc {{ color:var(--muted); font-size:.85rem; border-top:1px solid var(--border); margin-top:var(--s5); padding-top:var(--s3); }}

/* Streamlit widgets */
.stTabs [data-baseweb="tab-list"] {{ gap:var(--s1); border-bottom:1px solid var(--border); }}
.stTabs [data-baseweb="tab"] {{ height:44px; padding:0 var(--s4); color:var(--muted); font-size:.97rem; }}
.stTabs [aria-selected="true"] {{ color:var(--accent) !important; border-bottom-color:var(--accent) !important; }}
div[data-testid="stExpander"] {{ border:1px solid var(--border); border-radius:var(--r-card); background:var(--surface); }}
.stButton > button, .stDownloadButton > button, .stLinkButton > a {{ border-radius:var(--r-ctl); border:1px solid var(--border); background:var(--surface2); color:var(--text); font-weight:500; min-height:40px; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color:var(--accent); color:var(--accent); }}
.stButton > button[kind="primary"] {{ background:var(--accent); color:#06141A; border-color:var(--accent); font-weight:600; }}
.stButton > button[kind="primary"]:hover {{ background:#67E8F9; color:#06141A; }}
div[data-testid="stDataFrame"] {{ border:1px solid var(--border); border-radius:10px; overflow:hidden; }}
div[data-testid="stMetric"] {{ background:var(--surface); border:1px solid var(--border); border-radius:var(--r-card); padding:var(--s3) var(--s4); }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:var(--r-card); }}

/* responsive: laptop → tablet → phone */
@media (max-width: 1100px) {{ .block-container {{ padding:4.5rem var(--s4) var(--s4) var(--s4); }} .bp-hero .big {{ font-size:2.2rem; }} }}
@media (max-width: 760px) {{
  .block-container {{ padding:4.5rem var(--s3) var(--s3) var(--s3); }} .bp-hero {{ padding:var(--s4); }} .bp-hero .big {{ font-size:1.8rem; }}
  .bp-title {{ font-size:1.6rem; }} .bp-kpi .v {{ font-size:1.35rem; }}
}}
"""


def inject() -> None:
    """Inject the stylesheet once per rerun (called from ``app.py``)."""
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

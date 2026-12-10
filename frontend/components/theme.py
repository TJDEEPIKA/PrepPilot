"""Shared PrepPilot design system and light/dark theme control."""
import streamlit as st

_LIGHT = """
<style>
:root { --pp-primary:#4f46e5; --pp-primary-dark:#4338ca; --pp-ink:#182238; --pp-muted:#64748b; }
[data-testid="stAppViewContainer"] { background:linear-gradient(135deg,#f8f9ff 0%,#f2f5fb 55%,#eef2ff 100%); color:var(--pp-ink); }
[data-testid="stMainBlockContainer"] { max-width:1380px; padding:2rem 2.5rem 4rem; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#111a34 0%,#182346 58%,#202b57 100%); border-right:1px solid #29365e; }
[data-testid="stSidebarNav"] { display:none; }
[data-testid="stHeader"] { background:rgba(244,246,251,.92); }
html, body, [class*="st-"] { font-family:Inter,"Segoe UI",system-ui,sans-serif; }
body { font-size:15px; }
h1 { color:#17213a; font-size:2.28rem !important; font-weight:720 !important; letter-spacing:-.045em; }
h2 { color:#202c46; font-size:1.52rem !important; font-weight:680 !important; letter-spacing:-.025em; padding-bottom:.5rem; border-bottom:1px solid #e7eaf2; margin-top:1.35rem !important; }
h3 { color:#293650; font-size:1.15rem !important; font-weight:650 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:#475569 !important; opacity:1 !important; font-size:.88rem; font-weight:600; }
[data-testid="stMetric"] { background:#fff; border:1px solid #e6eaf2; border-radius:16px; padding:16px 18px; box-shadow:0 3px 12px rgba(22,34,58,.045); }
[data-testid="stMetricLabel"] { color:#64748b; font-size:.9rem; font-weight:550; }
[data-testid="stMetricValue"] { color:#202c46; font-weight:700; }
[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border:1px solid #e6eaf2; border-radius:18px; box-shadow:0 4px 16px rgba(22,34,58,.04); }
.st-key-pp-hero, .st-key-pp-page-hero { margin:0 0 1.5rem; padding:1.35rem 1.6rem 1.15rem; border:1px solid rgba(255,255,255,.16); border-radius:22px; background:radial-gradient(ellipse at 88% 0%,rgba(129,140,248,.55),transparent 38%),linear-gradient(120deg,#25285f 0%,#4338a8 58%,#4f46e5 100%); box-shadow:0 14px 32px rgba(49,46,129,.18); }
.st-key-pp-hero h1, .st-key-pp-page-hero h1 { color:#fff !important; margin:.15rem 0 .45rem; }
.st-key-pp-hero [data-testid="stCaptionContainer"], .st-key-pp-hero [data-testid="stCaptionContainer"] p, .st-key-pp-page-hero [data-testid="stCaptionContainer"], .st-key-pp-page-hero [data-testid="stCaptionContainer"] p { color:#dbe2ff !important; font-size:.85rem; font-weight:750; letter-spacing:.12em; }
.st-key-pp-hero p, .st-key-pp-page-hero p { color:#e1e7ff; }
.st-key-pp-stage-card { margin:.35rem 0 .9rem; padding:.9rem 1rem .55rem; border:1px solid #e1e6f1; border-radius:16px; background:rgba(255,255,255,.82); box-shadow:0 4px 14px rgba(26,38,66,.035); }
.st-key-pp-stage-card [data-testid="stCaptionContainer"] p { font-size:.9rem; }
.st-key-pp-mission { margin:.35rem 0 .7rem; padding:.55rem .85rem .7rem; border:1px solid #dfe3ff; border-radius:20px; background:radial-gradient(ellipse at 100% 0%,rgba(224,231,255,.65),transparent 38%),linear-gradient(135deg,#fff 0%,#f8f9ff 100%); box-shadow:0 8px 22px rgba(47,55,115,.065); }
.st-key-pp-mission h2 { padding-bottom:0; border:0; margin-top:.35rem !important; }
.st-key-pp-mission h4 { color:#3730a3; }
.st-key-pp-mission [data-testid="stMetric"] { border:1px solid #e7eaff; box-shadow:0 5px 16px rgba(47,55,115,.07); }
[data-testid="stAlert"] { border-radius:14px; border:1px solid #dfe6f3; }
[data-testid="stProgress"] [role="progressbar"] { overflow:hidden; border-radius:999px; background:#e3e8f2 !important; }
[data-testid="stProgress"] [role="progressbar"] > div { background:var(--pp-primary) !important; border-radius:999px; }
.stButton > button, [data-testid="stDownloadButton"] button, [data-testid="stPageLink"] a { border-radius:10px; font-weight:600; min-height:40px; transition:all .16s ease; }
.stButton > button[kind="primary"] { background:var(--pp-primary); border:1px solid var(--pp-primary); color:#fff; box-shadow:0 3px 8px rgba(79,70,229,.18); }
.stButton > button[kind="primary"]:hover { background:var(--pp-primary-dark); border-color:var(--pp-primary-dark); transform:translateY(-1px); }
.stButton > button:not([kind="primary"]):hover { border-color:var(--pp-primary); color:var(--pp-primary); }
input, textarea, [data-baseweb="select"] > div { border-radius:10px !important; font-size:.95rem !important; }
input, textarea, [data-baseweb="select"] > div { background:#fff !important; border-color:#dce2ee !important; }
input:focus, textarea:focus { border-color:var(--pp-primary) !important; box-shadow:0 0 0 1px var(--pp-primary) !important; }
[data-testid="stDataFrame"] { border:1px solid #e6eaf2; border-radius:14px; overflow:hidden; }
[data-testid="stJson"] { padding:1rem; border:1px solid #e6eaf2; border-radius:14px; background:#f8f9fd; }
.pp-eyebrow { display:block; overflow:visible; color:#4f46e5; font-size:.76rem !important; font-weight:750; line-height:1.6 !important; letter-spacing:.1em; text-transform:uppercase; margin:0 0 .45rem; padding:.12rem 0 .2rem; }
.pp-subtitle { color:#66738a; font-size:1.03rem; margin-top:-.55rem; margin-bottom:1.4rem; }
.pp-sidebar-brand { display:flex; align-items:center; gap:.7rem; padding:.65rem .35rem 1.2rem; color:#f8faff; font-size:1.12rem; letter-spacing:-.025em; }
.pp-sidebar-brand small { display:block; margin-top:.16rem; color:#aab6d0; font-size:.68rem; font-weight:700; letter-spacing:.12em; }
.pp-brand-mark { display:inline-flex; align-items:center; justify-content:center; width:2rem; height:2rem; border-radius:10px; background:#4f46e5; color:white; font-size:1rem; }
.pp-sidebar-section { margin:.3rem 0 .55rem .6rem; color:#9ba9c5; font-size:.76rem; font-weight:750; letter-spacing:.12em; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { color:#f8faff !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a { min-height:45px; margin:.16rem 0; padding:.55rem .75rem; border-radius:12px; color:#d2dbed; font-size:.93rem; font-weight:560; transition:background .16s ease,color .16s ease,transform .16s ease; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a, [data-testid="stSidebar"] [data-testid="stPageLink"] a * { color:#e4eaff !important; opacity:1 !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover { background:rgba(255,255,255,.09); color:#fff; transform:translateX(2px); }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover * { color:#fff !important; }
.pp-sidebar-active { display:flex; align-items:center; gap:.68rem; margin:.18rem 0; padding:.72rem .75rem; border-radius:12px; background:linear-gradient(100deg,#4f46e5,#6366f1); color:#fff; font-size:.93rem; font-weight:700; box-shadow:0 5px 14px rgba(79,70,229,.28); }
.pp-sidebar-active span { display:inline-flex; width:1.25rem; justify-content:center; font-size:1.1rem; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color:#bac6dc !important; }
[data-testid="stSidebar"] hr { border-color:rgba(207,218,240,.2); }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#e5eaf5 !important; }
hr { border-color:#e4e9f1; }
@media (max-width: 760px) {
  [data-testid="stMainBlockContainer"] { padding:1.25rem 1rem 3rem; }
  h1 { font-size:1.85rem !important; }
  [data-testid="stMetric"] { padding:12px; }
  .pp-subtitle { font-size:.96rem; }
  .st-key-pp-hero, .st-key-pp-page-hero { padding:1rem 1.1rem; border-radius:18px; }
}
</style>
"""

_DARK = """
<style>
:root { --pp-primary:#818cf8; --pp-primary-dark:#6366f1; --pp-ink:#eef2ff; --pp-muted:#aab5ca; }
[data-testid="stAppViewContainer"] { background:linear-gradient(135deg,#0f172a 0%,#111827 58%,#171a38 100%); color:var(--pp-ink); }
[data-testid="stMainBlockContainer"] { max-width:1380px; padding:2rem 2.5rem 4rem; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#111a34 0%,#182346 58%,#202b57 100%); border-right:1px solid #29365e; }
[data-testid="stSidebarNav"] { display:none; }
[data-testid="stHeader"] { background:rgba(17,24,39,.92); }
html, body, [class*="st-"] { font-family:Inter,"Segoe UI",system-ui,sans-serif; }
h1,h2,h3 { color:#f1f5ff; letter-spacing:-.035em; }
body { font-size:15px; }
h1 { font-size:2.28rem !important; font-weight:720 !important; }
h2 { font-size:1.52rem !important; font-weight:680 !important; padding-bottom:.5rem; border-bottom:1px solid #2b3850; margin-top:1.35rem !important; }
h3 { font-size:1.15rem !important; font-weight:650 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:#c2cde0 !important; opacity:1 !important; font-size:.88rem; font-weight:600; }
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] { background:#182338; border:1px solid #2b3850; border-radius:16px; padding:15px; }
.st-key-pp-hero, .st-key-pp-page-hero { margin:0 0 1.5rem; padding:1.35rem 1.6rem 1.15rem; border:1px solid #3c4580; border-radius:22px; background:radial-gradient(ellipse at 88% 0%,rgba(129,140,248,.35),transparent 38%),linear-gradient(120deg,#1e1b4b 0%,#312e81 58%,#3730a3 100%); box-shadow:0 14px 32px rgba(0,0,0,.2); }
.st-key-pp-hero h1, .st-key-pp-page-hero h1 { color:#fff !important; margin:.15rem 0 .45rem; }
.st-key-pp-hero [data-testid="stCaptionContainer"], .st-key-pp-hero [data-testid="stCaptionContainer"] p, .st-key-pp-page-hero [data-testid="stCaptionContainer"], .st-key-pp-page-hero [data-testid="stCaptionContainer"] p { color:#dbe2ff !important; font-size:.85rem; font-weight:750; letter-spacing:.12em; }
.st-key-pp-hero p, .st-key-pp-page-hero p { color:#e1e7ff; }
.st-key-pp-stage-card { margin:.35rem 0 .9rem; padding:.9rem 1rem .55rem; border:1px solid #2d3b56; border-radius:16px; background:rgba(24,35,56,.82); box-shadow:0 4px 14px rgba(0,0,0,.1); }
.st-key-pp-stage-card [data-testid="stCaptionContainer"] p { font-size:.9rem; }
.st-key-pp-mission { margin:.35rem 0 .7rem; padding:.55rem .85rem .7rem; border:1px solid #37436b; border-radius:20px; background:radial-gradient(ellipse at 100% 0%,rgba(67,56,202,.2),transparent 38%),linear-gradient(135deg,#182338 0%,#202747 100%); box-shadow:0 8px 22px rgba(0,0,0,.12); }
.st-key-pp-mission h2 { padding-bottom:0; border:0; margin-top:.35rem !important; }
.st-key-pp-mission h4 { color:#c7d2fe; }
.st-key-pp-mission [data-testid="stMetric"] { border:1px solid #34415e; box-shadow:0 5px 16px rgba(0,0,0,.12); }
[data-testid="stMetricLabel"] { color:#aab5ca; font-size:.9rem; }
[data-testid="stMetricValue"] { color:#f1f5ff; font-weight:700; }
[data-testid="stAlert"] { border-radius:14px; border:1px solid #33415b; background:#1a2940; }
[data-testid="stProgress"] [role="progressbar"] { overflow:hidden; border-radius:999px; background:#303b52 !important; }
[data-testid="stProgress"] [role="progressbar"] > div { background:var(--pp-primary) !important; border-radius:999px; }
.stButton > button, [data-testid="stDownloadButton"] button, [data-testid="stPageLink"] a { border-radius:10px; font-weight:600; min-height:40px; }
.stButton > button[kind="primary"] { background:#6366f1; border:1px solid #6366f1; color:#fff; }
.stButton > button[kind="primary"]:hover { background:#4f46e5; border-color:#4f46e5; }
input, textarea, [data-baseweb="select"] > div { border-radius:10px !important; font-size:.95rem !important; }
input, textarea, [data-baseweb="select"] > div { background:#1c2942 !important; border-color:#34425d !important; }
[data-testid="stDataFrame"] { border:1px solid #2b3850; border-radius:14px; overflow:hidden; }
[data-testid="stJson"] { padding:1rem; border:1px solid #2b3850; border-radius:14px; background:#172033; }
.pp-eyebrow { display:block; overflow:visible; color:#a5b4fc; font-size:.76rem !important; font-weight:750; line-height:1.6 !important; letter-spacing:.1em; text-transform:uppercase; margin:0 0 .45rem; padding:.12rem 0 .2rem; }
.pp-subtitle { color:#aab5ca; font-size:1.03rem; margin-top:-.55rem; margin-bottom:1.4rem; }
.pp-sidebar-brand { display:flex; align-items:center; gap:.7rem; padding:.65rem .35rem 1.2rem; color:#f8faff; font-size:1.12rem; letter-spacing:-.025em; }
.pp-sidebar-brand small { display:block; margin-top:.16rem; color:#aab6d0; font-size:.68rem; font-weight:700; letter-spacing:.12em; }
.pp-brand-mark { display:inline-flex; align-items:center; justify-content:center; width:2rem; height:2rem; border-radius:10px; background:#6366f1; color:white; font-size:1rem; }
.pp-sidebar-section { margin:.3rem 0 .55rem .6rem; color:#9ba9c5; font-size:.76rem; font-weight:750; letter-spacing:.12em; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { color:#f8faff !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a { min-height:45px; margin:.16rem 0; padding:.55rem .75rem; border-radius:12px; color:#d2dbed; font-size:.93rem; font-weight:560; transition:background .16s ease,color .16s ease,transform .16s ease; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a, [data-testid="stSidebar"] [data-testid="stPageLink"] a * { color:#e4eaff !important; opacity:1 !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover { background:rgba(255,255,255,.09); color:#fff; transform:translateX(2px); }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover * { color:#fff !important; }
.pp-sidebar-active { display:flex; align-items:center; gap:.68rem; margin:.18rem 0; padding:.72rem .75rem; border-radius:12px; background:linear-gradient(100deg,#4f46e5,#6366f1); color:#fff; font-size:.93rem; font-weight:700; box-shadow:0 5px 14px rgba(79,70,229,.28); }
.pp-sidebar-active span { display:inline-flex; width:1.25rem; justify-content:center; font-size:1.1rem; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color:#bac6dc !important; }
[data-testid="stSidebar"] hr { border-color:rgba(207,218,240,.2); }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#e5eaf5 !important; }
hr { border-color:#2b3850; }
@media (max-width: 760px) {
  [data-testid="stMainBlockContainer"] { padding:1.25rem 1rem 3rem; }
  h1 { font-size:1.85rem !important; }
  [data-testid="stMetric"] { padding:12px; }
  .pp-subtitle { font-size:.96rem; }
  .st-key-pp-hero, .st-key-pp-page-hero { padding:1rem 1.1rem; border-radius:18px; }
}
</style>
"""

def apply_theme() -> None:
    """Show the global theme control and apply consistent application styling."""
    if "preppilot_dark_mode" not in st.session_state:
        st.session_state.preppilot_dark_mode = False
    st.markdown(_DARK if st.session_state.preppilot_dark_mode else _LIGHT, unsafe_allow_html=True)

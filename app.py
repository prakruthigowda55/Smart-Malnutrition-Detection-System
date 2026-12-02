"""Smart Malnutrition App  -  Streamlit UI (gradient black & white theme).

Flow:  Landing  ->  Sign in / Create account  ->  Dashboard
Run :  streamlit run app.py
Default login:  admin / admin123
"""
from datetime import datetime, timedelta
from html import escape

import pandas as pd
import streamlit as st

import store
from ml_predict import predict as predict_ml
from nutrition import assess, calculate_bmi

st.set_page_config(page_title="Smart Malnutrition App", page_icon="◼", layout="wide",
                   initial_sidebar_state="expanded")

for k, v in (("auth", False), ("user", ""), ("name", ""), ("stage", "landing"),
             ("last", None), ("flash", ""), ("prefill", "")):
    st.session_state.setdefault(k, v)

CATS = ["Normal", "Undernutrition", "Overnutrition"]
SHADE = {"Normal": "#111111", "Undernutrition": "#8c8c8c", "Overnutrition": "#d2d2d2"}

# ============================================================================
# CSS
# ============================================================================
BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

:root { --ink:#000; --muted:#5c5c5c; --line:#000; }
html, body, [class*="css"], .stApp { font-family:'Inter',sans-serif; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { display:none !important; }
header[data-testid="stHeader"] { background:transparent; }
.block-container { padding:2rem 2.5rem 3rem; max-width:1240px; }

@keyframes drift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
@keyframes rise  { from{opacity:0; transform:translateY(18px)} to{opacity:1; transform:none} }

/* ---------- buttons ---------- */
.stButton > button, [data-testid="stFormSubmitButton"] > button, .stDownloadButton > button {
    background:linear-gradient(135deg,#000,#3b3b3b); color:#fff; border:1.5px solid #000;
    border-radius:12px; padding:.7rem 1.4rem; font-weight:600; width:100%;
    transition:all .2s ease; box-shadow:0 6px 18px rgba(0,0,0,.18);
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover, .stDownloadButton > button:hover {
    background:#fff; color:#000; transform:translateY(-1px);
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p, .stDownloadButton > button p { color:inherit !important; }

/* ---------- inputs ---------- */
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="base-input"] {
    border-radius:10px !important; border-color:var(--line) !important; background:#fff !important; }
div[data-baseweb="input"] input { color:#000 !important; }
[data-testid="stMain"] label p, .main label p { color:var(--ink) !important; font-weight:600; font-size:.85rem; }

/* ---------- headings ---------- */
.page-title { font-size:1.9rem; font-weight:800; letter-spacing:-.03em; margin:0; color:#000; }
.page-sub   { color:var(--muted); margin:.15rem 0 1.4rem; font-size:.95rem; }
.section    { font-size:.78rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; color:#000;
              margin:2rem 0 .9rem; display:flex; align-items:center; gap:.7rem; }
.section::after { content:""; flex:1; height:2px; background:linear-gradient(90deg,#000,transparent); }

/* ---------- forms ---------- */
[data-testid="stForm"] { border:1.5px solid #000; border-radius:18px; padding:1.6rem; background:linear-gradient(160deg,#fff,#f3f3f3);
                         box-shadow:0 10px 30px rgba(0,0,0,.07); }
</style>
"""

LIGHT_CSS = """
<style>
.stApp { background:linear-gradient(180deg,#ffffff 0%,#f0f0f0 100%); background-attachment:fixed;  color:#000; color-scheme:light; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p, [data-testid="stMain"] [data-testid="stCaptionContainer"] { color:#000; }

/* sidebar */
[data-testid="stSidebar"] { background:linear-gradient(185deg,#000 0%,#1b1b1b 55%,#3a3a3a 100%); }
[data-testid="stSidebar"] * { color:#fff !important; }
[data-testid="stSidebar"] .stButton > button { background:#fff; border-color:#fff; box-shadow:none; }
[data-testid="stSidebar"] .stButton > button p { color:#000 !important; }
[data-testid="stSidebar"] .stButton > button:hover { background:transparent; }
[data-testid="stSidebar"] .stButton > button:hover p { color:#fff !important; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:.3rem; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding:.65rem 1rem; border-radius:10px; width:100%; cursor:pointer; transition:background .15s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background:rgba(255,255,255,.12); }
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display:none; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:linear-gradient(135deg,#fff,#cfcfcf); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color:#000 !important; font-weight:700; }
.brand { font-size:1.15rem; font-weight:800; letter-spacing:-.02em; }
.brand-sub { color:#a0a0a0 !important; font-size:.75rem; margin-bottom:1.4rem; }
.userbox { border:1px solid rgba(255,255,255,.2); background:rgba(255,255,255,.06); border-radius:12px;
           padding:.75rem .95rem; margin-bottom:.8rem; font-size:.88rem; font-weight:600; }
.userbox span { color:#a0a0a0 !important; font-size:.7rem; display:block; font-weight:500; }

/* banner */
.banner { position:relative; overflow:hidden; border-radius:22px; padding:2rem 2.2rem; color:#fff; animation:rise .6s ease both;
          background:linear-gradient(120deg,#000 0%,#232323 50%,#5e5e5e 100%); box-shadow:0 18px 40px rgba(0,0,0,.25); }
.banner::before { content:""; position:absolute; right:-80px; top:-120px; width:360px; height:360px; border-radius:50%;
                  background:radial-gradient(circle,rgba(255,255,255,.28),transparent 65%); }
.banner::after  { content:""; position:absolute; left:35%; bottom:-160px; width:300px; height:300px; border-radius:50%;
                  background:radial-gradient(circle,rgba(255,255,255,.12),transparent 65%); }
.banner > * { position:relative; z-index:1; }
.banner .eyebrow { font-size:.72rem; letter-spacing:.18em; text-transform:uppercase; color:#bdbdbd; font-weight:700; }
.banner h2 { color:#fff; font-size:2rem; font-weight:800; letter-spacing:-.03em; margin:.3rem 0 .3rem; }
.banner p  { color:#d0d0d0; margin:0 0 1.3rem; font-size:.95rem; }
.chips { display:flex; flex-wrap:wrap; gap:.8rem; }
.chip { background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.22); backdrop-filter:blur(8px);
        border-radius:14px; padding:.7rem 1.1rem; min-width:130px; }
.chip b { display:block; font-size:1.35rem; font-weight:800; letter-spacing:-.02em; color:#fff; }
.chip span { font-size:.68rem; text-transform:uppercase; letter-spacing:.1em; color:#c4c4c4; }

/* kpi */
.kpi { border:1px solid #d5d5d5; border-radius:18px; padding:1.25rem 1.35rem; height:100%;
       background:linear-gradient(145deg,#ffffff,#e9e9e9); box-shadow:0 10px 26px rgba(0,0,0,.07);
       transition:transform .2s ease, box-shadow .2s ease; animation:rise .6s ease both; }
.kpi:hover { transform:translateY(-4px); box-shadow:0 16px 34px rgba(0,0,0,.14); }
.kpi .v { font-size:2.4rem; font-weight:800; letter-spacing:-.04em; line-height:1.1; color:#000; }
.kpi .l { font-size:.74rem; color:#5c5c5c; text-transform:uppercase; letter-spacing:.1em; font-weight:700; }
.kpi .s { font-size:.8rem; color:#6b6b6b; margin-top:.35rem; }
.kpi.dark { background:linear-gradient(145deg,#000,#3d3d3d); border-color:#000; }
.kpi.dark .v { color:#fff; } .kpi.dark .l, .kpi.dark .s { color:#bdbdbd; }

/* panels */
.panel { background:linear-gradient(160deg,#fff,#f4f4f4); border:1px solid #dcdcdc; border-radius:18px; padding:1.3rem 1.5rem;
         box-shadow:0 10px 26px rgba(0,0,0,.06); height:100%; }
.panel h4 { margin:0 0 1rem; font-size:.95rem; font-weight:800; letter-spacing:-.01em; color:#000; }
.donut { width:170px; height:170px; border-radius:50%; position:relative; margin:.2rem auto 1.1rem; box-shadow:0 8px 22px rgba(0,0,0,.18); }
.donut-c { position:absolute; inset:25px; background:#fff; border-radius:50%; display:flex; flex-direction:column;
           align-items:center; justify-content:center; box-shadow:inset 0 2px 8px rgba(0,0,0,.12); }
.donut-c b { font-size:1.7rem; font-weight:800; letter-spacing:-.03em; line-height:1; color:#000; }
.donut-c span { font-size:.62rem; text-transform:uppercase; letter-spacing:.1em; color:#666; margin-top:.2rem; }
.legend { display:flex; flex-wrap:wrap; gap:.5rem 1rem; justify-content:center; font-size:.8rem; color:#222; }
.legend i { display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:.4rem; border:1px solid #000; vertical-align:-1px; }
.srow { margin-bottom:1rem; }
.slabel { display:flex; justify-content:space-between; font-size:.82rem; font-weight:600; margin-bottom:.35rem; color:#000; }
.slabel span { color:#6b6b6b; font-weight:500; }
.sbar { display:flex; height:14px; border-radius:99px; overflow:hidden; border:1px solid #000; background:#fff; }
.sbar div { height:100%; }

/* tips */
.tip { border-radius:18px; padding:1.3rem 1.4rem; height:100%; color:#fff; box-shadow:0 10px 26px rgba(0,0,0,.14);
       background:linear-gradient(145deg,#000,#444); transition:transform .2s; }
.tip:hover { transform:translateY(-4px); }
.tip:nth-child(2) { background:linear-gradient(145deg,#1a1a1a,#666); }
.tip .n { font-size:.7rem; letter-spacing:.16em; color:#b5b5b5; font-weight:700; }
.tip h5 { color:#fff; font-size:1.02rem; margin:.35rem 0 .45rem; font-weight:700; }
.tip p { color:#d6d6d6; font-size:.86rem; line-height:1.55; margin:0; }

/* result card */
.result { border:2px solid #000; border-radius:22px; padding:1.7rem 2rem; margin:1.2rem 0; animation:rise .5s ease both;
          background:linear-gradient(135deg,#ffffff,#e6e6e6); box-shadow:0 14px 34px rgba(0,0,0,.12); }
.result.alert { background:linear-gradient(135deg,#d4d4d4,#a8a8a8); border-width:3px; }
.result, .result * { color:#000 !important; }
.flag, .flag * { color:#000 !important; }
.result .tag { font-size:.72rem; letter-spacing:.16em; text-transform:uppercase; font-weight:700; opacity:.65; }
.result .big { font-size:2.2rem; font-weight:800; letter-spacing:-.03em; margin:.25rem 0 .55rem; }
.result .adv { font-size:1rem; line-height:1.6; }
.flag { border-left:4px solid #000; padding:.45rem .9rem; margin:.45rem 0; background:linear-gradient(90deg,#e8e8e8,#f7f7f7); border-radius:0 10px 10px 0; font-size:.9rem; }

/* BMI scale */
.scale { position:relative; margin:2.4rem .4rem 3rem; }
.scale .bar { display:flex; height:16px; border-radius:99px; overflow:hidden; border:1.5px solid #000; }
.scale .marker { position:absolute; top:-30px; transform:translateX(-50%); text-align:center; font-weight:800; font-size:.8rem; }
.scale .marker b { display:block; background:#000; color:#fff; border-radius:8px; padding:.15rem .55rem; }
.scale .marker::after { content:""; display:block; margin:2px auto 0; width:0; height:0; border-left:6px solid transparent; border-right:6px solid transparent; border-top:8px solid #000; }
.scale .ticks { display:flex; font-size:.7rem; color:#444; margin-top:.4rem; }
.scale .ticks div { text-align:center; }

/* metrics, tables */
[data-testid="stMetric"] { border:1px solid #d5d5d5; border-radius:16px; padding:1rem 1.1rem; background:linear-gradient(145deg,#fff,#ececec); box-shadow:0 8px 20px rgba(0,0,0,.06); }
[data-testid="stMetricLabel"] p { color:#5c5c5c !important; font-size:.72rem; text-transform:uppercase; letter-spacing:.08em; }
[data-testid="stMetricValue"] { color:#000; font-weight:800; }
[data-testid="stDataFrame"] { border:1px solid #cfcfcf; border-radius:14px; overflow:hidden; box-shadow:0 8px 20px rgba(0,0,0,.05); }
.disclaimer { color:#666; font-size:.78rem; margin-top:2.5rem; border-top:1px solid #d6d6d6; padding-top:1rem; }

@media (max-width:900px) {
  .block-container { padding:1.2rem 1.1rem 2.5rem; }
  .banner { padding:1.5rem 1.3rem; } .banner h2 { font-size:1.55rem; }
  .page-title { font-size:1.5rem; } .kpi .v { font-size:1.9rem; }
}
@media (max-width:640px) {
  .chip { min-width:100%; } .result { padding:1.2rem; } .result .big { font-size:1.5rem; }
  [data-testid="stForm"] { padding:1rem; }
}
</style>
"""

DARK_CSS = """
<style>
:root { --ink:#fff; --muted:#bdbdbd; --line:transparent; }
.stApp { background:linear-gradient(135deg,#000000 0%,#171717 30%,#3d3d3d 55%,#0a0a0a 80%,#262626 100%);
         background-size:320% 320%; animation:drift 16s ease infinite; color:#fff; }
.stApp::before { content:""; position:fixed; inset:0; pointer-events:none;
   background:radial-gradient(circle at 15% 18%,rgba(255,255,255,.16),transparent 38%),
              radial-gradient(circle at 88% 82%,rgba(255,255,255,.12),transparent 42%); }
.stApp::after { content:""; position:fixed; width:520px; height:520px; border-radius:50%; right:-180px; top:-180px; pointer-events:none;
   border:1px solid rgba(255,255,255,.12); box-shadow:0 0 0 70px rgba(255,255,255,.025), 0 0 0 150px rgba(255,255,255,.02); }
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display:none; }
.block-container { position:relative; z-index:1; }

.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp span, .stApp li { color:#fff; }
[data-testid="stMain"] label p, .main label p { color:#fff !important; }

.stButton > button, [data-testid="stFormSubmitButton"] > button {
    background:linear-gradient(135deg,#ffffff,#cfcfcf); color:#000; border:1.5px solid #fff; box-shadow:0 10px 30px rgba(255,255,255,.12); }
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
    background:transparent; color:#fff; border-color:#fff; }

[data-testid="stForm"] { background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.22);
    backdrop-filter:blur(16px); box-shadow:0 20px 60px rgba(0,0,0,.45); }
[data-baseweb="tab-list"] { gap:.4rem; }
[data-baseweb="tab"] p { color:rgba(255,255,255,.55) !important; font-weight:700; }
[data-baseweb="tab"][aria-selected="true"] p { color:#fff !important; }
[data-baseweb="tab-highlight"] { background:#fff !important; height:3px; }
[data-baseweb="tab-border"] { background:rgba(255,255,255,.2) !important; }

.hero { text-align:center; padding-top:16vh; animation:rise .9s ease both; }
.hero .glyph { width:74px; height:74px; margin:0 auto 1.6rem; border-radius:22px; display:flex; align-items:center; justify-content:center;
    font-size:2rem; background:linear-gradient(145deg,#fff,#8d8d8d); color:#000; box-shadow:0 0 60px rgba(255,255,255,.35); }
.hero h1 { font-size:clamp(2.4rem,7vw,5rem); font-weight:900; letter-spacing:-.05em; line-height:1.02; margin:0 0 1.1rem;
    background:linear-gradient(180deg,#ffffff 20%,#8f8f8f 100%); -webkit-background-clip:text; background-clip:text;
    -webkit-text-fill-color:transparent; color:transparent !important; }
.hero p { font-size:clamp(1rem,2.2vw,1.3rem); color:#c9c9c9 !important; margin:0 auto 2.6rem; max-width:620px; }

.st-key-cta button { width:auto; min-width:220px; padding:.95rem 2.4rem; font-size:1.05rem; border-radius:99px; }
.st-key-cta { display:flex; justify-content:center; animation:rise 1.2s ease both; }
.st-key-back button { width:auto; background:transparent; color:#fff; border:1px solid rgba(255,255,255,.4); box-shadow:none; padding:.45rem 1.1rem; }
.st-key-back button:hover { background:rgba(255,255,255,.14); }

.auth-brand { text-align:center; margin:3vh 0 1.4rem; animation:rise .6s ease both; }
.auth-brand b { font-size:1.7rem; font-weight:800; letter-spacing:-.03em; display:block; color:#fff; }
.auth-brand span { color:#bdbdbd; font-size:.92rem; }
.default-box { margin-top:1rem; border:1px dashed rgba(255,255,255,.4); border-radius:14px; padding:.8rem 1rem; font-size:.85rem;
    color:#e6e6e6; background:rgba(255,255,255,.05); text-align:center; }
.default-box code { background:rgba(255,255,255,.15); color:#fff; padding:.1rem .5rem; border-radius:6px; font-weight:700; }

@media (max-width:640px) { .hero { padding-top:10vh; } .st-key-cta button { width:100%; } }
</style>
"""


def inject(dark):
    st.markdown(BASE_CSS + (DARK_CSS if dark else LIGHT_CSS), unsafe_allow_html=True)


# ============================================================================
# Landing + authentication
# ============================================================================
def go(stage):
    st.session_state.stage = stage


def landing():
    st.markdown(
        """<div class="hero">
             <div class="glyph">◼</div>
             <h1>Smart Malnutrition App</h1>
             <p>WHO-based child growth screening and adult BMI assessment.</p>
           </div>""",
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1, 1])
    with mid:
        with st.container(key="cta"):
            st.button("Sign in", on_click=go, args=("auth",))


def auth_page():
    with st.container(key="back"):
        st.button("← Back", on_click=go, args=("landing",))

    _, mid, _ = st.columns([1, 1.25, 1])
    with mid:
        st.markdown('<div class="auth-brand"><b>◼ Smart Malnutrition App</b>'
                    '<span>Welcome — sign in or create your account</span></div>', unsafe_allow_html=True)

        if st.session_state.flash:
            st.success(st.session_state.flash)
            st.session_state.flash = ""

        tab_in, tab_new = st.tabs(["Sign in", "Create account"])

        with tab_in:
            pre = st.session_state.prefill
            with st.form("login"):
                u = st.text_input("Username", value=pre or store.DEFAULT_USER)
                p = st.text_input("Password", type="password", value="" if pre else store.DEFAULT_PASS)
                ok = st.form_submit_button("Sign in")
            if ok:
                name = store.check_login(u, p)
                if name:
                    st.session_state.update(auth=True, user=u.strip().lower(), name=name, prefill="")
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")
            st.markdown(f'<div class="default-box">Default login &nbsp;·&nbsp; username <code>{store.DEFAULT_USER}</code>'
                        f' &nbsp; password <code>{store.DEFAULT_PASS}</code></div>', unsafe_allow_html=True)

        with tab_new:
            with st.form("signup"):
                full = st.text_input("Full name", placeholder="e.g. Priya Sharma")
                nu = st.text_input("Choose a username", placeholder="letters / numbers, 3-20 characters")
                c1, c2 = st.columns(2)
                np1 = c1.text_input("Password", type="password", key="np1")
                np2 = c2.text_input("Confirm password", type="password", key="np2")
                made = st.form_submit_button("Create account")
            if made:
                good, msg = store.create_user(nu, full, np1, np2)
                if good:
                    st.session_state.prefill = nu.strip().lower()
                    st.session_state.flash = "Account created ✔  Open the Sign in tab and enter your password."
                    st.rerun()
                else:
                    st.error(msg)


# ============================================================================
# Helpers for the dashboard
# ============================================================================
def header(title, sub):
    st.markdown(f'<p class="page-title">{title}</p><p class="page-sub">{sub}</p>', unsafe_allow_html=True)


def section(text):
    st.markdown(f'<div class="section">{text}</div>', unsafe_allow_html=True)


def kpi(col, value, label, sub="", dark=False, delay=0.0):
    col.markdown(f'<div class="kpi {"dark" if dark else ""}" style="animation-delay:{delay}s">'
                 f'<div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>',
                 unsafe_allow_html=True)


def to_df():
    recs = store.user_records(st.session_state.user)
    if not recs:
        return pd.DataFrame()
    df = pd.DataFrame(recs)
    df["ts"] = pd.to_datetime(df["ts"])
    df["group"] = pd.cut(df["age_months"], [-1, 59, 228, 10**6], labels=["Under 5", "5–19 yrs", "Adults"])
    return df.sort_values("ts")


def stack(label, sub_df):
    n = len(sub_df)
    segs = ""
    for c in CATS:
        w = (sub_df["category"] == c).sum() / n * 100 if n else 0
        segs += f'<div style="width:{w:.1f}%;background:{SHADE[c]}" title="{c}"></div>'
    return (f'<div class="srow"><div class="slabel">{label}<span>{n} assessed</span></div>'
            f'<div class="sbar">{segs}</div></div>')


def legend():
    return '<div class="legend">' + "".join(f'<span><i style="background:{SHADE[c]}"></i>{c}</span>' for c in CATS) + "</div>"


def bmi_scale(bmi, asian):
    over, obese = (23.0, 25.0) if asian else (25.0, 30.0)
    lo, hi = 12.0, 40.0
    cuts = [(lo, 18.5, "#8c8c8c", "Under"), (18.5, over, "#f4f4f4", "Normal"),
            (over, obese, "#6a6a6a", "Over"), (obese, hi, "#111111", "Obese")]
    segs = "".join(f'<div style="width:{(b - a) / (hi - lo) * 100:.2f}%;background:{c}"></div>' for a, b, c, _ in cuts)
    ticks = "".join(f'<div style="width:{(b - a) / (hi - lo) * 100:.2f}%">{t}<br><b>{b:g}</b></div>' for a, b, _, t in cuts[:-1]) \
        + f'<div style="width:{(hi - obese) / (hi - lo) * 100:.2f}%">Obese</div>'
    pos = (min(max(bmi, lo), hi) - lo) / (hi - lo) * 100
    return (f'<div class="scale"><div class="marker" style="left:{pos:.1f}%"><b>{bmi:.1f}</b></div>'
            f'<div class="bar">{segs}</div><div class="ticks">{ticks}</div></div>')


# ============================================================================
# Pages
# ============================================================================
def page_dashboard():
    df = to_df()
    total = len(df)
    first = escape(st.session_state.name.split()[0]) if st.session_state.name else "there"

    avg_bmi = f"{df['bmi'].mean():.1f}" if total else "–"
    common = df["category"].value_counts().idxmax() if total else "–"
    today = int((df["ts"].dt.date == datetime.now().date()).sum()) if total else 0
    st.markdown(
        f"""<div class="banner">
              <div class="eyebrow">Smart Malnutrition Dashboard · {datetime.now():%A, %d %B %Y}</div>
              <h2>Welcome back, {first}</h2>
              <p>Live overview of nutrition screening across all age groups.</p>
              <div class="chips">
                <div class="chip"><b>{total}</b><span>Assessments</span></div>
                <div class="chip"><b>{avg_bmi}</b><span>Average BMI</span></div>
                <div class="chip"><b>{common}</b><span>Most common</span></div>
                <div class="chip"><b>{today}</b><span>Today</span></div>
              </div></div>""",
        unsafe_allow_html=True)

    st.write("")
    b1, b2, b3 = st.columns([1, 1, 2])
    b1.button("＋ New assessment", on_click=lambda: st.session_state.update(page="New Assessment"))
    has_sample = bool(total and df["sample"].any())
    if has_sample:
        if b2.button("Remove sample data"):
            store.clear_records(st.session_state.user, only_sample=True)
            st.rerun()
        b3.caption("Sample data is loaded for demonstration. Remove it before real use.")
    else:
        if b2.button("Load sample data"):
            store.add_records(store.make_samples(st.session_state.user))
            st.rerun()
        b3.caption("Fills the dashboard with demo assessments for presentations.")

    if not total:
        st.info("No assessments yet — start a **New assessment** or load sample data to preview the dashboard.")
        return

    c = df["category"].value_counts()
    n = lambda k: int(c.get(k, 0))
    pct = lambda k: f"{n(k) / total * 100:.0f}% of total"
    st.write("")
    k1, k2, k3, k4 = st.columns(4)
    kpi(k1, total, "Total assessments", f"Across {df['group'].nunique()} age groups", dark=True)
    kpi(k2, n("Normal"), "Normal", pct("Normal"), delay=.08)
    kpi(k3, n("Undernutrition"), "Undernutrition", pct("Undernutrition"), delay=.16)
    kpi(k4, n("Overnutrition"), "Overnutrition", pct("Overnutrition"), delay=.24)

    section("Trends &amp; distribution")
    left, right = st.columns([2, 1], gap="large")
    with left:
        st.markdown("**Assessments per day · last 14 days**")
        d = df.assign(day=df["ts"].dt.normalize())
        piv = d.pivot_table(index="day", columns="category", values="bmi", aggfunc="count", fill_value=0)
        days = pd.date_range(end=pd.Timestamp.now().normalize(), periods=14)
        piv = piv.reindex(index=days, columns=CATS, fill_value=0)
        piv.index = piv.index.strftime("%d %b")
        st.bar_chart(piv, color=[SHADE[x] for x in CATS], height=300)
    with right:
        a = n("Normal") / total * 100
        b = a + n("Undernutrition") / total * 100
        grad = f"conic-gradient({SHADE['Normal']} 0 {a:.1f}%,{SHADE['Undernutrition']} {a:.1f}% {b:.1f}%,{SHADE['Overnutrition']} {b:.1f}% 100%)"
        st.markdown(f'<div class="panel"><h4>Status mix</h4><div class="donut" style="background:{grad}">'
                    f'<div class="donut-c"><b>{a:.0f}%</b><span>Normal</span></div></div>{legend()}</div>',
                    unsafe_allow_html=True)

    section("Who is being screened")
    g1, g2 = st.columns(2, gap="large")
    with g1:
        rows = "".join(stack(str(g), df[df["group"] == g]) for g in ["Under 5", "5–19 yrs", "Adults"])
        st.markdown(f'<div class="panel"><h4>By age group</h4>{rows}{legend()}</div>', unsafe_allow_html=True)
    with g2:
        rows = "".join(stack(g, df[df["gender"] == g]) for g in ["Male", "Female"])
        st.markdown(f'<div class="panel"><h4>By gender</h4>{rows}{legend()}</div>', unsafe_allow_html=True)

    section("Recent assessments")
    show = df.tail(6).iloc[::-1]
    out = pd.DataFrame({
        "When": show["ts"].dt.strftime("%d %b, %H:%M"), "Name / ID": show["name"], "Gender": show["gender"],
        "Age": show["age_months"].apply(lambda m: f"{m // 12}y {m % 12}m"),
        "BMI": show["bmi"], "Status": show["category"], "Severity": show["severity"]})
    st.dataframe(out, hide_index=True)

    section("Good practice")
    t1, t2, t3 = st.columns(3, gap="large")
    tips = [("01", "Balanced plate", "Combine staples, pulses or protein, vegetables and fruit, and healthy fats at most meals."),
            ("02", "Track growth", "Measure children regularly. A steady growth curve matters more than one single reading."),
            ("03", "Act early", "Severe undernutrition or obesity should be reviewed by a doctor or dietitian without delay.")]
    for col, (num, title, body) in zip((t1, t2, t3), tips):
        col.markdown(f'<div class="tip"><div class="n">{num}</div><h5>{title}</h5><p>{body}</p></div>', unsafe_allow_html=True)


def page_assess():
    header(
        "New Assessment",
        "WHO-based child growth screening and adult BMI assessment.",
    )

    def example(gender, years, months, weight, height):
        st.session_state.update(
            a_gender=gender,
            a_years=years,
            a_months=months,
            a_weight=weight,
            a_height=height,
        )

    st.caption("Quick examples (illustrative only; not clinical reference cases):")
    e1, e2, e3, e4 = st.columns(4)

    e1.button(
        "Child · 2 years",
        on_click=example,
        args=("Male", 2, 0, 12.0, 85.0),
    )
    e2.button(
        "Child · 8 years",
        on_click=example,
        args=("Female", 8, 0, 25.0, 125.0),
    )
    e3.button(
        "Adult · normal",
        on_click=example,
        args=("Male", 28, 0, 68.0, 170.0),
    )
    e4.button(
        "Adult · overweight",
        on_click=example,
        args=("Male", 28, 0, 98.0, 170.0),
    )

    with st.form("person"):
        name = st.text_input(
            "Child / Patient name or ID (optional)",
            placeholder="e.g. Patient 001",
        )

        c1, c2 = st.columns(2)
        gender = c1.selectbox(
            "Sex",
            ["Male", "Female"],
            key="a_gender",
        )
        asian = c2.checkbox(
            "Use Asian/Indian BMI cutoffs (adults only)",
            value=False,
        )

        c3, c4 = st.columns(2)
        years = c3.number_input(
            "Age: completed years",
            min_value=0,
            max_value=100,
            value=2,
            step=1,
            key="a_years",
        )
        months = c4.number_input(
            "Additional completed months",
            min_value=0,
            max_value=11,
            value=0,
            step=1,
            key="a_months",
        )

        c5, c6 = st.columns(2)
        weight = c5.number_input(
            "Weight (kg)",
            min_value=0.5,
            max_value=300.0,
            value=12.0,
            step=0.1,
            key="a_weight",
        )
        height = c6.number_input(
            "Length / height (cm)",
            min_value=40.0,
            max_value=230.0,
            value=85.0,
            step=0.1,
            key="a_height",
        )

        measure_choice = st.selectbox(
            "Measurement type (children under 5)",
            [
                "Automatic by age",
                "Recumbent length",
                "Standing height",
            ],
        )

        oedema = st.checkbox(
            "Bilateral pitting oedema observed/reported "
            "(requires prompt clinical assessment)",
            value=False,
        )

        go_btn = st.form_submit_button("Check nutrition status")

    st.caption(
        "For children under 24 months, measure recumbent length. "
        "From 24 months to under 5 years, measure standing height. "
        "For ages 5–19 years, use standing height."
    )

    if go_btn:
        age_months = int(years * 12 + months)
        sex = "boys" if gender == "Male" else "girls"

        # Resolve the measurement option to a WHO measurement code.
        if measure_choice == "Recumbent length":
            measure = "L"
        elif measure_choice == "Standing height":
            measure = "H"
        else:
            measure = "L" if age_months < 24 else "H"

        # AnthroPlus and adult BMI use standing height.
        if age_months >= 60:
            measure = "H"

        try:
            r = assess(
                sex=sex,
                age_months=age_months,
                weight_kg=weight,
                height_cm=height,
                asian_cutoffs=asian,
                measure=measure,
                oedema=oedema,
            )

            # Store BMI for history/dashboard use.
            r["bmi"] = round(calculate_bmi(weight, height), 2)

        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            st.error(str(exc))
            return

        # Save the completed assessment. ML is not shown in this compact view.
        st.session_state.last = {
            "r": r,
            "ml": None,
            "asian": asian,
            "age_months": age_months,
            "used": (
                f"{gender}, {years}y {months}m, "
                f"{weight:g} kg, {height:g} cm, "
                f"{'recumbent length' if measure == 'L' else 'standing height'}"
            ),
        }

        try:
            store.add_records(
                [
                    store.make_record(
                        st.session_state.user,
                        name,
                        gender,
                        age_months,
                        weight,
                        height,
                        r,
                    )
                ]
            )
        except Exception as exc:
            st.warning(
                "The assessment was calculated, but it could not be saved "
                f"to history: {exc}"
            )

    last = st.session_state.last
    if not last:
        return

    r = last["r"]
    age_months = last["age_months"]
    category = str(r.get("category", "Assessment complete"))
    severity = r.get("severity", "")

    if severity and category != "Normal":
        result_label = f"{category} · {severity}"
    else:
        result_label = category

    alert_class = "alert" if category != "Normal" else ""

    st.markdown(
        f'<div class="result {alert_class}">'
        '<div class="tag">Screening result</div>'
        f'<div class="big">{escape(result_label)}</div>'
        f'<div class="adv">{escape(str(r.get("advice", "")))}</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    # Display only the metric appropriate for the person's age group.
    metrics = r.get("metrics", {})

    if age_months < 60:
        metric_label = "Weight-for-length/height z-score (WHZ)"
        metric_value = metrics.get(metric_label)
    elif age_months <= 228:
        metric_label = "BMI-for-age z-score (BAZ)"
        metric_value = metrics.get(metric_label)
    else:
        metric_label = "BMI"
        metric_value = r.get("bmi")

    if metric_value is None:
        metric_display = "Not available"
    elif isinstance(metric_value, (int, float)):
        metric_display = f"{metric_value:.2f}"
    else:
        metric_display = str(metric_value)

    st.metric(metric_label, metric_display)

    # Show clinical flags only when any are present.
    for flag in r.get("flags", []):
        st.markdown(
            f'<div class="flag">{escape(str(flag))}</div>',
            unsafe_allow_html=True,
        )

def page_history():
    header("History", "Every assessment saved to your account.")
    df = to_df()
    if df.empty:
        st.info("No assessments yet.")
        return
    show = df.iloc[::-1]
    out = pd.DataFrame({
        "When": show["ts"].dt.strftime("%d %b %Y %H:%M"), "Name / ID": show["name"], "Gender": show["gender"],
        "Age": show["age_months"].apply(lambda m: f"{m // 12}y {m % 12}m"), "Weight (kg)": show["weight"],
        "Height (cm)": show["height"], "BMI": show["bmi"], "Status": show["category"],
        "Severity": show["severity"], "Sample": show["sample"].map({True: "yes", False: ""})})
    st.dataframe(out, hide_index=True)
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button("Download CSV", out.to_csv(index=False).encode(), "assessments.csv", "text/csv")
    if c2.button("Clear all history"):
        store.clear_records(st.session_state.user)
        st.session_state.last = None
        st.rerun()


def page_about():
    header("About", "How nutrition status is calculated.")
    a, b, c = st.columns(3, gap="large")
    cards = [("01", "0–5 years", "WHO Child Growth Standards: weight-for-age, length/height-for-age and weight-for-length/height."),
             ("02", "5–19 years", "WHO 2007 BMI-for-age z-score and height-for-age reference."),
             ("03", "Adults after 19 years", "Original adult BMI cutoffs, including optional Asian/Indian cutoffs.")]
    for col, (n_, t, body) in zip((a, b, c), cards):
        col.markdown(f'<div class="tip"><div class="n">{n_}</div><h5>{t}</h5><p>{body}</p></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown("An optional machine-learning model provides a supplementary prediction next to the WHO or adult rule-based result. "
                "This tool is a screening aid and never replaces a clinical assessment.")


def shell():
    st.session_state.setdefault("page", "Dashboard")
    with st.sidebar:
        st.markdown('<div class="brand">◼ Smart Malnutrition</div><div class="brand-sub">Nutrition screening suite</div>',
                    unsafe_allow_html=True)
        page = st.radio("Menu", ["Dashboard", "New Assessment", "History", "About"], key="page",
                        label_visibility="collapsed")
        st.markdown("<div style='height:2rem'></div>", unsafe_allow_html=True)
        st.markdown(f'<div class="userbox"><span>Signed in as</span>{escape(st.session_state.name)}</div>',
                    unsafe_allow_html=True)
        if st.button("Log out"):
            st.session_state.update(auth=False, user="", name="", stage="landing", last=None)
            st.rerun()

    {"Dashboard": page_dashboard, "New Assessment": page_assess, "History": page_history, "About": page_about}[page]()
    st.markdown('<div class="disclaimer">This is a screening aid, not a medical diagnosis. Pregnant women, athletes and '
                'people with medical conditions should be assessed by a health professional.</div>', unsafe_allow_html=True)


# ============================================================================
# Router
# ============================================================================
if st.session_state.auth:
    inject(dark=False)
    shell()
else:
    inject(dark=True)
    landing() if st.session_state.stage == "landing" else auth_page()
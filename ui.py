"""
Visual layer for FloodPredict AI: global CSS and small HTML components.

Palette ("Jakarta monsoon"):
  navy   #0E2A47  deep river water, main text
  teal   #0FA3B1  canal water, primary accent
  cyan   #5EE7F2  rain light, highlights on dark
  violet #7B61FF  storm dusk, gradient partner
  amber  #FFB547  caution
  coral  #FF5D73  danger
  mist   #F3F8FC  page background
"""

import html

import streamlit as st

LEVEL_STYLE = {
    "LOW":       {"from": "#20C997", "to": "#0FA3B1", "t1": "#0B8A6B", "t2": "#0A7C8F", "label": "Low"},
    "MEDIUM":    {"from": "#FFD166", "to": "#FFB547", "t1": "#D98E00", "t2": "#B85C00", "label": "Medium"},
    "HIGH":      {"from": "#FF9F43", "to": "#FF6B4A", "t1": "#E8650F", "t2": "#C7361A", "label": "High"},
    "VERY HIGH": {"from": "#FF5D73", "to": "#C2185B", "t1": "#E0284A", "t2": "#9C0F47", "label": "Very high"},
}

PRIORITY_CLASS = {
    "Do now": "p-now",
    "Within 24 hours": "p-today",
    "Good practice": "p-habit",
}


def esc(value):
    return html.escape(str(value)) if value is not None else ""


def render(markup):
    """Render HTML. Lines are stripped so Markdown never treats them as code."""
    st.markdown(
        "\n".join(line.strip() for line in markup.splitlines() if line.strip()),
        unsafe_allow_html=True,
    )


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
  --navy: #0E2A47; --teal: #0FA3B1; --cyan: #5EE7F2; --violet: #7B61FF;
  --amber: #FFB547; --coral: #FF5D73; --mist: #F3F8FC; --line: #DCE8F2;
  --muted: #5B7289;
  --grad-water: linear-gradient(100deg, #0FA3B1 0%, #3E7BFA 55%, #7B61FF 100%);
}

html, body, .stApp, .stMarkdown, p, li, label, input, button, textarea {
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}
[data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded' !important; }
.stApp { background: var(--mist); color: var(--navy); }
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 4.75rem !important; max-width: 1180px; }
/* Streamlit's top bar: blend into the page instead of covering the hero */
[data-testid="stHeader"] { background: rgba(243,248,252,0.85); backdrop-filter: blur(8px); }

h1, h2, h3, h4 { font-family: 'Bricolage Grotesque', sans-serif !important; color: var(--navy); letter-spacing: -0.01em; }

/* ---------- Sidebar: night-river gradient ---------- */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0E2A47 0%, #123E63 55%, #1C2F6B 100%);
}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] .side-coords,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #E6F4FA !important; }
[data-testid="stSidebar"] [data-testid="stIconMaterial"] { color: #B9F6FF; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { background: #ffffff; border: 2px solid #5EE7F2; border-radius: 12px; }
[data-testid="stSidebar"] [data-baseweb="select"] div { color: #0E2A47 !important; font-weight: 600; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.2); }
.side-brand { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.35rem; font-weight: 800;
  background: linear-gradient(90deg, #5EE7F2, #A99BFF); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; margin-bottom: .25rem; }
.side-coords { font-size: .82rem; opacity: .8; line-height: 1.6; }

/* ---------- Hero: storm sky over the city ---------- */
.hero {
  position: relative; overflow: hidden; border-radius: 28px; padding: 2.6rem 2.4rem 2.2rem;
  background:
    repeating-linear-gradient(105deg, rgba(255,255,255,0.05) 0 2px, transparent 2px 22px),
    radial-gradient(120% 140% at 100% 0%, #7B61FF 0%, transparent 55%),
    linear-gradient(135deg, #0E2A47 0%, #0B5C7A 55%, #0FA3B1 100%);
  color: #fff; margin-bottom: 1.4rem;
}
.hero h1 {
  font-size: clamp(2.3rem, 5vw, 3.6rem); font-weight: 800; line-height: 1.02; margin: 0 0 .6rem;
  background: linear-gradient(90deg, #FFFFFF 0%, #B9F6FF 45%, #C8BDFF 100%);
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
}
.hero p { max-width: 62ch; font-size: 1.05rem; line-height: 1.6; color: #D6EEF7; margin: 0; }
.hero .hero-place { margin-top: 1.4rem; display: inline-flex; gap: .6rem; align-items: center;
  background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25);
  padding: .45rem .9rem; border-radius: 999px; font-weight: 600; font-size: .92rem; }
.hero .hero-note { margin-top: .9rem; font-size: .8rem; color: #A9CFE0; }

/* ---------- Section titles ---------- */
.sec { margin: 2.2rem 0 .9rem; }
.sec h2 {
  font-size: 1.75rem; font-weight: 800; margin: 0;
  background: var(--grad-water); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; display: inline-block;
}
.sec p { color: var(--muted); margin: .25rem 0 0; font-size: .95rem; }

/* ---------- Data tiles ---------- */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: .8rem; }
.tile { background: #fff; border: 1px solid var(--line); border-radius: 18px; padding: 1rem 1.1rem;
  position: relative; overflow: hidden; }
.tile::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 5px; background: var(--accent, var(--teal)); }
.tile .t-label { font-size: .82rem; color: var(--muted); font-weight: 600; }
.tile .t-value { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.9rem; font-weight: 800; line-height: 1.15;
  background: var(--accent, var(--grad-water)); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; }
.tile .t-unit { font-size: .9rem; color: var(--muted); font-weight: 600; margin-left: .2rem; }
.tile .t-note { font-size: .78rem; color: var(--muted); margin-top: .2rem; }
.panel-title { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; flex-wrap: wrap;
  font-weight: 700; font-size: 1.05rem; margin: 1.2rem 0 .8rem; color: var(--navy); }
[class*="st-key-panel_"] .panel-title { margin-top: 0; }
.panel-aside { font-weight: 600; font-size: .82rem; color: var(--teal); background: #E3F6F8; padding: .2rem .7rem; border-radius: 999px; }
.tiles.cols-4 { grid-template-columns: repeat(4, 1fr); }
.tiles.cols-2 { grid-template-columns: repeat(2, 1fr); }
.tiles.cols-3 { grid-template-columns: repeat(3, 1fr); }
.tiles.tall .tile { min-height: 118px; }
/* Let the tall tile grid grow to fill its panel so side-by-side panels end level */
[class*="st-key-panel_"] > [data-testid="stElementContainer"]:has(.tiles.tall) { flex: 1 1 auto; }
[class*="st-key-panel_"] > [data-testid="stElementContainer"]:has(.tiles.tall) :is([data-testid="stMarkdown"], [data-testid="stMarkdown"] > div, [data-testid="stMarkdownContainer"]) { height: 100%; }
.tiles.tall { height: 100%; grid-auto-rows: 1fr; }
.tile { display: flex; flex-direction: column; }
.tile .t-note { margin-top: auto; padding-top: .25rem; }
/* Bordered panels (st.container with key "panel_*") */
[class*="st-key-panel_"] { background: #fff; border: 1px solid var(--line) !important; border-radius: 22px !important;
  padding: 1.2rem 1.3rem !important; height: 100%; }
[class*="st-key-panel_"] .tile { background: var(--mist); border-color: transparent; }
[class*="st-key-panel_"] .callout { margin-top: .2rem; }
[class*="st-key-panel_"] .stMarkdown h3 { font-size: 1.08rem; margin: .9rem 0 .3rem; padding: 0; }
.stHorizontalBlock:has([class*="st-key-panel_"]) { align-items: stretch; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > [class*="st-key-panel_"]) { height: 100%; }
[data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-panel_"]) { flex: 1 1 auto; display: flex; flex-direction: column; }
[data-testid="stColumn"] [data-testid="stLayoutWrapper"] > [class*="st-key-panel_"] { flex: 1 1 auto; }
.callout { border-radius: 14px; padding: .8rem 1rem; margin-top: .8rem; font-size: .92rem;
  background: linear-gradient(90deg, rgba(15,163,177,0.12), rgba(123,97,255,0.10)); border: 1px solid #C9E6EE; }
.callout.warn { background: linear-gradient(90deg, rgba(255,181,71,0.18), rgba(255,93,115,0.08)); border-color: #F6D9A8; }

/* ---------- Risk gauge: a water column filling up ---------- */
.risk-wrap { display: grid; grid-template-columns: 150px 1fr; gap: 1.8rem; align-items: center;
  background: #fff; border: 1px solid var(--line); border-radius: 26px; padding: 1.6rem 1.8rem; }
.gauge { position: relative; height: 230px; border-radius: 26px; overflow: hidden;
  background: linear-gradient(180deg, #EAF3FA, #D9E8F4); border: 2px solid #C7DBEA; }
.gauge .water { position: absolute; left: 0; right: 0; bottom: 0; height: var(--fill);
  background: linear-gradient(180deg, var(--c1), var(--c2)); }
.gauge .water::before { content: ""; position: absolute; left: -50%; top: -12px; width: 200%; height: 24px;
  background: radial-gradient(circle at 12px -4px, transparent 13px, var(--c1) 14px) repeat-x;
  background-size: 28px 24px; animation: wave 3.5s linear infinite; }
@keyframes wave { to { transform: translateX(28px); } }
@media (prefers-reduced-motion: reduce) { .gauge .water::before { animation: none; } }
.gauge .marks { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: space-between;
  padding: .5rem .6rem; font-size: .68rem; color: #6F8AA3; font-weight: 600; pointer-events: none; }
.gauge .score { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  font-family: 'Bricolage Grotesque', sans-serif; font-size: 2.4rem; font-weight: 800; color: #fff;
  text-shadow: 0 2px 10px rgba(14,42,71,0.45); }
.risk-level { font-family: 'Bricolage Grotesque', sans-serif; font-size: clamp(2rem, 4vw, 3rem); font-weight: 800; line-height: 1;
  background: linear-gradient(90deg, var(--t1), var(--t2)); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; margin: .15rem 0 .5rem; }
.risk-kicker { color: var(--muted); font-weight: 600; font-size: .9rem; }
.risk-summary { font-size: 1.02rem; line-height: 1.6; max-width: 60ch; }
.risk-meta { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .9rem; }
.chip { display: inline-block; padding: .3rem .75rem; border-radius: 999px; font-size: .8rem; font-weight: 600;
  background: #EEF5FB; color: var(--navy); border: 1px solid var(--line); }

/* ---------- Factor bars ---------- */
.factor { display: grid; grid-template-columns: 210px 1fr 60px; gap: .8rem; align-items: center; padding: .45rem 0; }
.factor .f-name { font-weight: 600; font-size: .92rem; }
.factor .f-track { height: 12px; background: #E3EEF7; border-radius: 999px; overflow: hidden; }
.factor .f-fill { height: 100%; border-radius: 999px; background: var(--grad-water); }
.factor .f-fill.hot { background: linear-gradient(90deg, #FFB547, #FF5D73); }
.factor .f-val { text-align: right; font-weight: 700; font-size: .9rem; color: var(--navy); }
.factor.na .f-name, .factor.na .f-val { color: #9AB0C3; }

/* ---------- Why-this-risk drivers ---------- */
.drivers { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: .7rem; }
.driver { border-radius: 16px; padding: .9rem 1rem; background: #fff; border: 1px solid var(--line); }
.driver b { display: block; margin-bottom: .2rem; color: var(--navy); }
.driver span { color: var(--muted); font-size: .88rem; line-height: 1.5; }

/* ---------- Action lists ---------- */
.action { display: grid; grid-template-columns: 42px 1fr auto; gap: .9rem; align-items: start;
  padding: .9rem 0; border-bottom: 1px solid var(--line); }
.action:last-child { border-bottom: none; }
.action .a-icon { width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center; font-size: 1.25rem;
  background: linear-gradient(135deg, rgba(15,163,177,0.16), rgba(123,97,255,0.16)); }
.action .a-title { font-weight: 700; color: var(--navy); }
.action .a-detail { color: #3E566E; font-size: .92rem; line-height: 1.55; margin-top: .15rem; max-width: 70ch; }
.pill { font-size: .74rem; font-weight: 700; padding: .25rem .6rem; border-radius: 999px; white-space: nowrap; }
.p-now { background: #FFE3E7; color: #B0123A; }
.p-today { background: #FFF1D6; color: #8A5300; }
.p-habit { background: #DDF5F7; color: #07707A; }

/* ---------- Activity board ---------- */
.board { display: grid; grid-template-columns: repeat(3, 1fr); gap: .9rem; }
.col { border-radius: 20px; padding: 1rem; background: #fff; border: 1px solid var(--line); }
.col h4 { margin: 0 0 .6rem; font-size: 1.1rem; }
.col.ok h4 { color: #0B8A6B; } .col.caution h4 { color: #B86E00; } .col.avoid h4 { color: #C2185B; }
.col.ok { border-top: 5px solid #20C997; } .col.caution { border-top: 5px solid #FFB547; } .col.avoid { border-top: 5px solid #FF5D73; }
.act { padding: .6rem 0; border-bottom: 1px dashed var(--line); }
.act:last-child { border-bottom: none; }
.act b { color: var(--navy); font-size: .93rem; }
.act p { margin: .2rem 0 0; color: #4A6178; font-size: .85rem; line-height: 1.5; }
.col .empty { color: #9AB0C3; font-size: .85rem; }

/* ---------- 24-hour timeline (a real sequence, so numbered) ---------- */
.timeline { position: relative; padding-left: 2.6rem; }
.timeline::before { content: ""; position: absolute; left: 15px; top: 6px; bottom: 6px; width: 3px; border-radius: 3px; background: var(--grad-water); }
.step { position: relative; padding: .2rem 0 1.1rem; }
.step .dot { position: absolute; left: -2.6rem; top: 0; width: 32px; height: 32px; border-radius: 50%;
  display: grid; place-items: center; color: #fff; font-weight: 800; font-size: .85rem; background: var(--grad-water);
  box-shadow: 0 0 0 4px var(--mist); }
.step b { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.05rem; color: var(--navy); }
.step p { margin: .15rem 0 0; color: #3E566E; font-size: .93rem; line-height: 1.55; }

/* ---------- Go-bag & contacts ---------- */
.bag li { margin: .35rem 0; line-height: 1.5; }
.contacts { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .6rem; }
.contact { border-radius: 16px; padding: .8rem 1rem; color: #fff; background: linear-gradient(135deg, #0E2A47, #0B5C7A); }
.contact:first-child { background: linear-gradient(135deg, #FF5D73, #C2185B); }
.contact .num { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.9rem; font-weight: 800; line-height: 1; }
.contact .who { font-size: .8rem; opacity: .9; margin-top: .3rem; }

/* ---------- Streamlit widgets ---------- */
.stTabs [role="tablist"] { gap: .4rem; background: #fff; padding: .35rem; border-radius: 16px; border: 1px solid var(--line); flex-wrap: wrap; border-bottom: 1px solid var(--line); }
.stTabs [role="tab"] { border-radius: 12px; padding: .45rem .9rem; height: auto; border: none; }
.stTabs [role="tab"] p { font-weight: 600; color: var(--muted); }
.stTabs [role="tab"][aria-selected="true"] { background: var(--grad-water) !important; }
.stTabs [role="tab"][aria-selected="true"] p { color: #fff !important; }
.stTabs [role="tab"]:focus-visible { outline: 3px solid var(--violet); outline-offset: 2px; }
.stTabs .react-aria-SelectionIndicator, .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }
.stTabs [role="tabpanel"] { padding-top: .6rem; }
.stButton > button[kind="primary"] { background: var(--grad-water); border: none; border-radius: 14px; font-weight: 700; padding: .6rem 1.2rem; }
.stButton > button[kind="primary"]:hover { filter: brightness(1.07); }
.stButton > button:focus-visible { outline: 3px solid var(--violet); outline-offset: 2px; }
[data-testid="stExpander"] { background: #fff; border-radius: 16px; border: 1px solid var(--line); }
iframe { border-radius: 20px; }
.footer { margin-top: 3rem; padding: 1.4rem 1.6rem; border-radius: 22px; color: #CFE6F1; font-size: .85rem; line-height: 1.7;
  background: linear-gradient(135deg, #0E2A47, #1C2F6B); }
.footer b { color: #fff; }

@media (max-width: 760px) {
  .risk-wrap { grid-template-columns: 1fr; }
  .gauge { height: 170px; }
  .board { grid-template-columns: 1fr; }
  .tiles.cols-4 { grid-template-columns: repeat(2, 1fr); }
  .tiles.cols-3 { grid-template-columns: 1fr; }
  .factor { grid-template-columns: 1fr 60px; }
  .factor .f-track { grid-column: 1 / -1; grid-row: 2; }
  .hero { padding: 1.8rem 1.4rem; }
}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(location):
    render(f"""
    <div class="hero">
      <h1>FloodPredict AI</h1>
      <p>Flood risk for Jakarta neighbourhoods, built from the rain forecast, terrain, nearby rivers and past flood reports,
      with a clear plan for what to do before, during and after a flood.</p>
      <div class="hero-place">📍 {esc(location)}</div>
      <div class="hero-note">Experimental assessment. Always follow official BMKG and BPBD warnings.</div>
    </div>
    """)


def section(title, subtitle=None):
    sub = f"<p>{esc(subtitle)}</p>" if subtitle else ""
    render(f'<div class="sec"><h2>{esc(title)}</h2>{sub}</div>')


def panel_title(text, aside=None):
    side = f'<span class="panel-aside">{esc(aside)}</span>' if aside else ""
    render(f'<div class="panel-title"><span>{esc(text)}</span>{side}</div>')


def tiles(items, columns=None, tall=False):
    """items: list of dicts with label, value, unit, note, accent."""
    cells = []
    for it in items:
        accent = it.get("accent")
        style = f' style="--accent:{accent}"' if accent else ""
        value = esc(it["value"]) if it.get("value") is not None else "N/A"
        unit = f'<span class="t-unit">{esc(it["unit"])}</span>' if it.get("unit") and it.get("value") is not None else ""
        note = f'<div class="t-note">{esc(it["note"])}</div>' if it.get("note") else ""
        cells.append(
            f'<div class="tile"{style}><div class="t-label">{esc(it["label"])}</div>'
            f'<div class="t-value">{value}{unit}</div>{note}</div>'
        )
    cls = "tiles" + (f" cols-{columns}" if columns else "") + (" tall" if tall else "")
    render(f'<div class="{cls}">' + "".join(cells) + "</div>")


def callout(text, warn=False):
    render(f'<div class="callout{" warn" if warn else ""}">{text}</div>')


def risk_gauge(score, level, headline, summary, coverage, ml_text=None):
    style = LEVEL_STYLE.get(level, LEVEL_STYLE["LOW"])
    fill = max(4, min(100, float(score)))
    chips = [f'<span class="chip">Data coverage {esc(coverage)}%</span>',
             '<span class="chip">Rule-based weighted score</span>']
    if ml_text:
        chips.append(f'<span class="chip">{esc(ml_text)}</span>')
    render(f"""
    <div class="risk-wrap" style="--c1:{style['from']};--c2:{style['to']};--t1:{style['t1']};--t2:{style['t2']}">
      <div class="gauge" role="img" aria-label="Flood risk score {esc(score)} out of 100">
        <div class="water" style="--fill:{fill}%"></div>
        <div class="marks"><span>100</span><span>75</span><span>50</span><span>25</span><span>0</span></div>
        <div class="score">{round(float(score))}</div>
      </div>
      <div>
        <div class="risk-kicker">{esc(style['label'])} risk, score {esc(score)}/100</div>
        <div class="risk-level">{esc(headline)}</div>
        <div class="risk-summary">{esc(summary)}</div>
        <div class="risk-meta">{''.join(chips)}</div>
      </div>
    </div>
    """)


def factor_bars(rows):
    """rows: list of (label, score or None)."""
    out = []
    for label, value in rows:
        if value is None:
            out.append(f'<div class="factor na"><div class="f-name">{esc(label)}</div>'
                       f'<div class="f-track"></div><div class="f-val">N/A</div></div>')
        else:
            v = max(0, min(100, float(value)))
            hot = " hot" if v >= 70 else ""
            out.append(f'<div class="factor"><div class="f-name">{esc(label)}</div>'
                       f'<div class="f-track"><div class="f-fill{hot}" style="width:{v}%"></div></div>'
                       f'<div class="f-val">{round(v)}</div></div>')
    render("".join(out))


def drivers(items):
    render('<div class="drivers">' + "".join(
        f'<div class="driver"><b>{esc(t)}</b><span>{esc(d)}</span></div>' for t, d in items
    ) + "</div>")


def action_list(items):
    rows = []
    for it in items:
        cls = PRIORITY_CLASS.get(it["priority"], "p-habit")
        rows.append(
            f'<div class="action"><div class="a-icon">{it["icon"]}</div>'
            f'<div><div class="a-title">{esc(it["title"])}</div><div class="a-detail">{esc(it["detail"])}</div></div>'
            f'<span class="pill {cls}">{esc(it["priority"])}</span></div>'
        )
    render("".join(rows))


def activity_board(activities):
    groups = [("ok", "Go ahead"), ("caution", "Take care"), ("avoid", "Avoid today")]
    cols = []
    for key, title in groups:
        acts = [a for a in activities if a["status"] == key]
        body = "".join(
            f'<div class="act"><b>{a["icon"]} {esc(a["activity"])}</b><p>{esc(a["advice"])}</p></div>'
            for a in acts
        ) or '<div class="empty">Nothing in this group today.</div>'
        cols.append(f'<div class="col {key}"><h4>{title}</h4>{body}</div>')
    render('<div class="board">' + "".join(cols) + "</div>")


def timeline(steps):
    render('<div class="timeline">' + "".join(
        f'<div class="step"><div class="dot">{i}</div><b>{esc(t)}</b><p>{esc(d)}</p></div>'
        for i, (t, d) in enumerate(steps, 1)
    ) + "</div>")


def go_bag(items):
    render('<ul class="bag">' + "".join(f"<li>☐ {esc(x)}</li>" for x in items) + "</ul>")


def contacts(items):
    render('<div class="contacts">' + "".join(
        f'<div class="contact"><div class="num">{esc(n)}</div><div class="who">{esc(w)}</div></div>'
        for n, w in items
    ) + "</div>")


def footer():
    render("""
    <div class="footer">
      <b>FloodPredict AI</b> · weather-based urban flood risk assessment<br>
      Weather and elevation: Open-Meteo. Waterways: OpenStreetMap. Hazard index: Flood Hazard Index 2023.
      Model: local Random Forest (scikit-learn).<br>
      This is an experimental prototype and does not replace official flood warnings from BMKG or BPBD.
    </div>
    """)
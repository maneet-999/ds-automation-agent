"""
DS Automation Agent — Streamlit Dashboard
Run: streamlit run streamlit_app.py
"""
import io, json, time, requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from collections import Counter
import streamlit as st
import streamlit.components.v1 as components

API_BASE = "http://localhost:8000"

# ── Palette ───────────────────────────────────────────────────────────────────
BG     = "#0a0a0a"; CARD   = "#111111"; CARD2  = "#161616"
BORDER = "#1e1e1e"; CORNER = "#686868"
TEXT   = "#ffffff"; MUTED  = "#555555"; MUTED2 = "#888888"
GREEN  = "#22c55e"; RED    = "#ef4444"; AMBER  = "#f59e0b"
GRAY2  = "#888888"; GRAY3  = "#444444"; GRAY4  = "#2a2a2a"

# ── Spacing scale (px) — 8-pt grid ────────────────────────────────────────────
SP1 = "8px"; SP2 = "16px"; SP3 = "24px"; SP4 = "32px"
RADIUS = "16px"   # global card border-radius token

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="DS Agent", page_icon="⬡",
                   layout="wide", initial_sidebar_state="collapsed")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.html(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Reset & base ── */
#MainMenu,header,footer{{visibility:hidden}}
*{{box-sizing:border-box}}
[data-testid="stApp"]{{
  background:{BG};color:{TEXT};
  font-family:'Inter',sans-serif;
  -webkit-font-smoothing:antialiased;
  -moz-osx-font-smoothing:grayscale
}}

/* ── Page container ── */
.block-container{{
  padding:32px 32px 56px!important;
  max-width:100%!important
}}

/* ── Column gutters — 24px gap, no touching cards ── */
[data-testid="column"]{{
  padding:0!important;
  min-width:0!important;
  overflow:hidden!important
}}
div[data-testid="stHorizontalBlock"]{{
  gap:24px!important;
  align-items:stretch!important;
  margin:0!important
}}

/* ── File uploader ── */
[data-testid="stFileUploader"] section{{
  background:{CARD}!important;
  border:1px dashed {GRAY3}!important;
  border-radius:{RADIUS}!important;
  padding:{SP3}!important
}}
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] small{{color:{MUTED2}!important;font-size:12px!important}}

/* ── Text input ── */
.stTextInput>label{{
  color:{MUTED2}!important;font-size:10px!important;
  letter-spacing:.1em!important;font-weight:500!important
}}
.stTextInput input{{
  background:{CARD2}!important;color:{TEXT}!important;
  border:1px solid {BORDER}!important;
  border-radius:8px!important;font-size:13px!important;
  padding:{SP1} {SP2}!important
}}
.stTextInput input::placeholder{{color:{GRAY3}!important}}
.stTextInput input:focus{{border-color:{GRAY3}!important;box-shadow:none!important}}

/* ── Primary button (upload page "Run Analysis") ── */
.stButton>button{{
  background:{TEXT}!important;color:#000!important;
  border:none!important;border-radius:8px!important;
  font-weight:600!important;font-size:12px!important;
  letter-spacing:.04em!important;
  padding:{SP1} 0!important;width:100%!important;
  height:36px!important;
  transition:background .15s ease
}}
.stButton>button:hover{{background:#d4d4d4!important}}

/* ── Download button (secondary style) ── */
.stDownloadButton>button{{
  background:{CARD2}!important;color:{TEXT}!important;
  border:1px solid {BORDER}!important;border-radius:8px!important;
  font-size:11px!important;font-weight:500!important;
  padding:{SP1} 0!important;width:100%!important;
  height:36px!important;
  transition:background .15s ease, border-color .15s ease
}}
.stDownloadButton>button:hover{{
  background:{CARD}!important;border-color:{GRAY3}!important
}}

/* ── Action bar: "New Analysis" button matches download buttons ── */
div[data-testid="stHorizontalBlock"]:has(.stDownloadButton) .stButton>button{{
  background:{CARD2}!important;color:{TEXT}!important;
  border:1px solid {BORDER}!important;
  font-size:11px!important;font-weight:500!important;
  height:36px!important
}}
div[data-testid="stHorizontalBlock"]:has(.stDownloadButton) .stButton>button:hover{{
  background:{CARD}!important;border-color:{GRAY3}!important
}}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab-list"]{{
  display:flex!important;background:{CARD}!important;
  border-bottom:1px solid {BORDER}!important;
  border-radius:{RADIUS} {RADIUS} 0 0!important;
  gap:0!important;padding:0!important
}}
[data-testid="stTabs"] [data-baseweb="tab"]{{
  flex:1!important;justify-content:center!important;
  background:transparent!important;color:{MUTED2}!important;
  border:none!important;border-bottom:2px solid transparent!important;
  font-size:11px!important;font-weight:500!important;
  letter-spacing:.08em!important;padding:14px 0!important;
  text-transform:uppercase!important
}}
[data-testid="stTabs"] [aria-selected="true"]{{
  color:{TEXT}!important;border-bottom:2px solid {TEXT}!important;
  background:transparent!important
}}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{{background:{TEXT}!important;height:2px!important}}
[data-testid="stTabs"] [data-baseweb="tab-border"]{{background:{BORDER}!important}}
[data-testid="stTabs"] [data-baseweb="tab-panel"]{{
  padding:{SP4} 0 0 0!important;background:{BG}!important
}}

/* ── Expander ── */
[data-testid="stExpander"]{{
  background:{CARD}!important;border:1px solid {BORDER}!important;
  border-radius:{RADIUS}!important;margin-bottom:{SP1}!important;
  overflow:hidden!important
}}
[data-testid="stExpander"] summary{{
  color:{MUTED2}!important;font-size:11px!important;
  padding:{SP2} {SP3}!important
}}
[data-testid="stExpander"]>div:last-child>div:first-child{{
  padding:0 {SP3} {SP3} {SP3}!important
}}
[data-testid="stExpander"] [data-testid="column"]{{
  padding:0!important;
  min-width:0!important
}}

/* ── Misc ── */
.modebar-container{{display:none!important}}
[data-testid="stAlert"]{{
  background:{CARD}!important;border:1px solid {BORDER}!important;
  border-radius:{RADIUS}!important
}}

/* ── Ensure equal-height card columns (stretch) ── */
div[data-testid="stHorizontalBlock"] > [data-testid="column"] > div:first-child {{
  height:100%!important;
}}
div[data-testid="stHorizontalBlock"] > [data-testid="column"] > div:first-child > div {{
  height:100%!important;
}}

/* ── Card inner HTML containers fill column height ── */
div[data-testid="stHtml"] {{
  width:100%!important;
  min-width:0!important;
}}

/* ── Prevent any stHtml content from overflowing its column ── */
div[data-testid="stHtml"] > div {{
  max-width:100%!important;
  overflow:hidden!important;
}}

/* ── Expander inner horizontal blocks: tighter gap ── */
[data-testid="stExpander"] div[data-testid="stHorizontalBlock"]{{
  gap:16px!important;
}}

</style>""")

# ── HTML helpers ──────────────────────────────────────────────────────────────
def card(content, padding=f"20px 24px", bg=CARD, mb=SP2, radius=RADIUS, min_h=None):
    """Modern rounded card tile — the primary surface component."""
    mh = f"min-height:{min_h};" if min_h else ""
    return (
        f'<div style="background:{bg};padding:{padding};border-radius:{radius};'
        f'border:1px solid {BORDER};{mh}margin-bottom:{mb};'
        f'box-sizing:border-box;overflow:hidden;word-break:break-word;'
        f'overflow-wrap:break-word;">'
        f'{content}</div>'
    )

# Legacy alias — all existing call-sites still work unchanged
def bracket(content, padding="18px 20px", bg=CARD):
    return card(content, padding=padding, bg=bg)

def lbl(text):
    return f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP1};font-weight:500">{text.upper()}</div>'

def pill(text, bg=GRAY4, fg=MUTED2):
    return f'<span style="background:{bg};color:{fg};font-size:9px;padding:3px 8px;border-radius:6px;margin:2px 4px 2px 0;display:inline-block;letter-spacing:.04em">{text}</span>'

def hdivider():
    return f'<div style="border-top:1px solid {BORDER};margin:{SP2} 0"></div>'

def stat_row(k, v, border=True):
    b = f"border-bottom:1px solid {BORDER};" if border else ""
    return (f'<tr><td style="color:{MUTED};padding:5px 0;{b}font-size:10px">{k}</td>'
            f'<td style="color:{TEXT};text-align:right;{b}font-size:10px">{v}</td></tr>')

# ── Plotly helpers ────────────────────────────────────────────────────────────
# All charts use plotly_white for maximum readability.
# Dark-theme helpers (BG_PLOT, _layout, _ax, _ax_y, _seg_bar) removed.

CHART_PALETTE = [
    "#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
    "#06B6D4", "#F97316", "#EC4899", "#84CC16", "#64748B",
]
CHART_H  = 400   # standard height
LARGE_H  = 540   # heatmap, scatter matrix, wide charts
SMALL_H  = 340   # pie, compact charts


def base_layout(h=CHART_H, wide=False, **kw):
    """Universal layout — white backgrounds and dark text set explicitly so
    Streamlit's dark app theme cannot bleed into chart interiors."""
    margin = dict(l=75, r=30, t=65, b=65) if not wide else dict(l=90, r=30, t=65, b=85)
    d = dict(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",   # outer chart background — overrides dark theme
        plot_bgcolor="#FFFFFF",    # inner plot area background
        height=h,
        margin=margin,
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, sans-serif",
            size=12,
            color="#374151",       # default text: dark slate for all labels/ticks
        ),
        title_font=dict(size=14, color="#111827", family="Inter, sans-serif"),
        title_x=0,
        legend=dict(
            bgcolor="rgba(255,255,255,0.97)",
            bordercolor="#E5E7EB",
            borderwidth=1,
            font=dict(size=11, color="#374151"),
        ),
        hoverlabel=dict(
            bgcolor="white",
            bordercolor="#E5E7EB",
            font_size=12,
            font_color="#111827",
            font_family="Inter, sans-serif",
        ),
    )
    d.update(kw)
    return d


def axis(title="", **kw):
    """Axis styling with explicit colors — never inherits from app theme."""
    d = dict(
        title=dict(text=title, font=dict(size=12, color="#374151")),
        tickfont=dict(size=11, color="#6B7280"),
        gridcolor="#F3F4F6",
        linecolor="#E5E7EB",
        zerolinecolor="#E5E7EB",
        showgrid=True,
    )
    d.update(kw)
    return d



def _empty(msg="No data", h=200):
    """Placeholder figure for empty states."""
    f = go.Figure()
    f.update_layout(**base_layout(h=h))
    f.add_annotation(text=msg, x=.5, y=.5, xref="paper", yref="paper",
                     showarrow=False, font=dict(size=12, color="#9CA3AF"))
    return f


STEPS = [
    ("ingestion",         "Loading Dataset"),
    ("profiling",         "Profiling Data"),
    ("planning",          "Generating Cleaning Plan"),
    ("cleaning",          "Executing Cleaning"),
    ("ml_recommendation", "ML Analysis"),
    ("reporting",         "Building Report"),
    ("complete",          "Complete"),
]

# ══════════════════════════════════════════════════════════════════════════════
# UPLOAD
# ══════════════════════════════════════════════════════════════════════════════
def page_upload():
    err = st.session_state.pop("_upload_error", None)

    _, col, _ = st.columns([1, 1.6, 1])

    # Everything — title AND form — lives inside one placeholder.
    # On click we call page_ph.empty() first, then render the uploading card
    # in its place, then do the POST — all in the same Python execution pass.
    # Streamlit batches the WebSocket deltas, so the browser paints
    # "uploading card" rather than ever seeing the form re-appear.
    page_ph = col.empty()

    clicked_file = None
    clicked_goal = ""

    with page_ph.container():
        st.html(f"<div style='height:{SP4}'></div>")
        st.html(f"""
          <div style="text-align:center;margin-bottom:{SP4}">
            <div style="color:{MUTED};font-size:10px;letter-spacing:.2em;
                        margin-bottom:{SP2}">DS AUTOMATION AGENT</div>
            <div style="color:{TEXT};font-size:38px;font-weight:700;
                        letter-spacing:-.03em;line-height:1.1;
                        margin-bottom:{SP1}">Drop your dataset.</div>
            <div style="color:{MUTED2};font-size:13px;font-weight:300;
                        line-height:1.6">
              Profiling · cleaning · ML recommendations · PDF report
            </div>
          </div>
        """)
        if err:
            st.error(f"Upload failed: {err}")
        uploaded = st.file_uploader("", type=["csv"], label_visibility="collapsed")
        st.html(f"<div style='height:{SP1}'></div>")
        goal = st.text_input("OBJECTIVE",
                             placeholder="e.g. Predict customer churn, analyse sales patterns...")
        st.html(f"<div style='height:{SP2}'></div>")
        if st.button("Run Analysis →", use_container_width=True):
            if not uploaded:
                st.error("Upload a CSV file first.")
            else:
                clicked_file = (uploaded.name, uploaded.getvalue(), "text/csv")
                clicked_goal = goal.strip()

    # ── button was clicked with a valid file ─────────────────────────────────
    if clicked_file:
        # 1. Wipe the form from the DOM immediately (same execution pass)
        page_ph.empty()

        # 2. Show the uploading card in its place
        with page_ph.container():
            st.html(f"<div style='height:{SP4}'></div>")
            st.html(card(
                f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;'
                f'margin-bottom:{SP1};font-weight:500">UPLOADING</div>'
                f'<div style="color:{TEXT};font-size:18px;font-weight:600;'
                f'margin-bottom:{SP1}">Sending your dataset</div>'
                f'<div style="color:{MUTED};font-size:11px">'
                f'Hang tight — this only takes a moment</div>',
                padding=f"{SP3} {SP3}",
            ))

        # 3. POST (blocking — user sees the card above while waiting)
        try:
            r = requests.post(f"{API_BASE}/upload",
                              files={"file": clicked_file},
                              data={"goal": clicked_goal},
                              timeout=30)
            r.raise_for_status()
            st.session_state.session_id = r.json()["session_id"]
            st.session_state.page = "processing"
            st.rerun()
        except Exception as e:
            st.session_state._upload_error = str(e)
            st.rerun()          # re-renders the form with the error above it

# ══════════════════════════════════════════════════════════════════════════════
# PROCESSING  — client-side-animated progress widget + invisible polling fragment
# ══════════════════════════════════════════════════════════════════════════════
#
# Architecture (why this is structured this way):
#
#   The old version drove the whole loading screen from Python: it polled the
#   backend, then called time.sleep(2.5) + st.rerun() in a loop. Every single
#   one of those reruns re-executes the ENTIRE script top to bottom, which
#   means Streamlit tears down and rebuilds every element on the page (CSS
#   block, card, bar, step list) every 2.5s. That full teardown/rebuild is
#   the root cause of the flicker/blink, the "two progress indicators" (the
#   custom bar plus Streamlit's own native rerun indicator firing every
#   2.5s), the jumpy motion (the bar can only ever show whatever fraction
#   the LAST poll returned — there's no concept of "in between"), and the
#   premature navigation (the instant status flips to "complete" the code
#   jumps to the results page without ever rendering the finished state).
#
#   Streamlit's rerun model fundamentally can't produce continuous 60fps
#   animation — there's no per-frame Python callback. So instead of fighting
#   that, the visual widget below is rendered ONCE as an HTML/JS component
#   (components.html). Because its arguments are identical on every Streamlit
#   rerun, Streamlit's frontend keeps the same iframe mounted instead of
#   replacing it — so the JS inside keeps running uninterrupted. That JS:
#     - polls the backend directly from the browser (no Python round-trip)
#     - tracks a step index that only ever moves forward (never regresses on
#       an unrecognized/late status)
#     - eases the bar toward its target every animation frame (requestAnimationFrame),
#       including a small "creep" toward the next step so it always feels like
#       it's moving, never stuck — and snaps cleanly to 100% on completion
#     - animates checkmarks in with CSS transitions, which actually work here
#       (unlike in the old version) because the DOM persists between updates
#       instead of being destroyed and recreated
#
#   Navigation (leaving the processing page) is handled separately by a tiny
#   st.fragment that polls on its own timer. A fragment reruns in isolation —
#   it does NOT re-render the rest of the page — so it can check for
#   completion/failure as often as needed without ever touching, and
#   therefore never flickering, the visual widget above it. It also holds for
#   a beat after first seeing "complete" so the widget visibly finishes (full
#   bar + every checkmark) before the app navigates to the results page.
#
def _render_progress_widget(sid):
    """Self-contained progress UI: one bar, one step list, animated at 60fps
    in the browser, fully decoupled from Streamlit's rerun cycle."""
    payload = {"apiBase": API_BASE, "sid": sid, "steps": STEPS}

    css = """
.dsa-wrap{font-family:'Inter',sans-serif}
.dsa-bar-track{position:relative;height:4px;border-radius:4px;background:__GRAY4__;overflow:hidden}
.dsa-bar-fill{position:absolute;top:0;left:0;height:100%;width:0%;background:linear-gradient(90deg,__MUTED2__,__TEXT__);border-radius:4px}
.dsa-pct{margin-top:6px;font-size:10px;color:__MUTED2__;letter-spacing:.05em;text-align:right;font-variant-numeric:tabular-nums}
.dsa-steps{margin-top:__SP2__;border:1px solid __BORDER__;border-radius:__RADIUS__;background:__CARD__;overflow:hidden}
.dsa-row{display:flex;align-items:center;gap:10px;padding:10px __SP2__;border-bottom:1px solid __BORDER__;transition:opacity .35s ease,background .35s ease}
.dsa-row:last-child{border-bottom:none}
.dsa-row.pending{opacity:.45}
.dsa-row.active{opacity:1;background:__CARD2__}
.dsa-row.done{opacity:.85}
.dsa-dot{position:relative;width:16px;height:16px;border-radius:50%;border:1.5px solid __GRAY3__;flex:none;display:flex;align-items:center;justify-content:center;transition:border-color .35s ease,background .35s ease}
.dsa-row.active .dsa-dot{border-color:__TEXT__;animation:dsaPulse 1.6s ease-in-out infinite}
.dsa-row.done .dsa-dot{border-color:__GREEN__;background:__GREEN__}
.dsa-check{width:9px;height:9px;fill:none;stroke:__BG__;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;opacity:0;transform:scale(.4);transition:opacity .25s ease,transform .35s cubic-bezier(.34,1.56,.64,1)}
.dsa-row.done .dsa-check{opacity:1;transform:scale(1)}
.dsa-label{font-size:11px;color:__MUTED2__;flex:1;transition:color .35s ease}
.dsa-row.active .dsa-label{color:__TEXT__;font-weight:500}
.dsa-row.done .dsa-label{color:__MUTED2__}
.dsa-tag{font-size:9px;color:__MUTED__;opacity:0;transition:opacity .35s ease}
.dsa-row.done .dsa-tag{opacity:1}
.dsa-status{margin-top:__SP1__;font-size:10px;color:__AMBER__;min-height:14px}
@keyframes dsaPulse{
  0%{box-shadow:0 0 0 0 rgba(255,255,255,.35)}
  70%{box-shadow:0 0 0 6px rgba(255,255,255,0)}
  100%{box-shadow:0 0 0 0 rgba(255,255,255,0)}
}
@media (prefers-reduced-motion: reduce){
  .dsa-row.active .dsa-dot{animation:none}
}
"""
    for token, val in [
        ("__CARD2__", CARD2), ("__GRAY4__", GRAY4), ("__GRAY3__", GRAY3),
        ("__MUTED2__", MUTED2), ("__MUTED__", MUTED), ("__TEXT__", TEXT),
        ("__BORDER__", BORDER), ("__RADIUS__", RADIUS), ("__CARD__", CARD),
        ("__GREEN__", GREEN), ("__BG__", BG), ("__SP2__", SP2),
        ("__SP1__", SP1), ("__AMBER__", AMBER),
    ]:
        css = css.replace(token, val)

    template = """
<div class="dsa-wrap">
  <div class="dsa-bar-track"><div class="dsa-bar-fill" id="dsa-fill"></div></div>
  <div class="dsa-pct" id="dsa-pct">0%</div>
  <div class="dsa-steps" id="dsa-steps"></div>
  <div class="dsa-status" id="dsa-status"></div>
</div>
<style>__CSS__</style>
<script>
(function(){
  var CONFIG = __CONFIG_JSON__;
  var STEPS = CONFIG.steps;
  var API_BASE = CONFIG.apiBase;
  var SID = CONFIG.sid;

  var stepsEl  = document.getElementById('dsa-steps');
  var fillEl   = document.getElementById('dsa-fill');
  var pctEl    = document.getElementById('dsa-pct');
  var statusEl = document.getElementById('dsa-status');

  STEPS.forEach(function(s){
    var row = document.createElement('div');
    row.className = 'dsa-row pending';
    row.innerHTML =
      '<span class="dsa-dot"><svg class="dsa-check" viewBox="0 0 24 24">' +
      '<polyline points="4,12 9,17 20,5"/></svg></span>' +
      '<span class="dsa-label">' + s[1] + '</span>' +
      '<span class="dsa-tag">done</span>';
    stepsEl.appendChild(row);
  });

  var confirmedIndex = 0;
  var stepEnteredAt = performance.now();
  var displayPct = 0;
  var errorShown = false;

  function applyRowStates(){
    var rows = stepsEl.children;
    for (var i = 0; i < rows.length; i++){
      var cls = (i < confirmedIndex || (i === confirmedIndex && i === STEPS.length - 1))
        ? 'done' : (i === confirmedIndex ? 'active' : 'pending');
      if (!rows[i].classList.contains(cls)){
        rows[i].classList.remove('pending','active','done');
        rows[i].classList.add(cls);
      }
    }
  }

  function basePct(i){ return (i / (STEPS.length - 1)) * 100; }

  function poll(){
    fetch(API_BASE + '/sessions/' + SID + '/status', { cache: 'no-store' })
      .then(function(res){
        if (!res.ok) throw new Error('status ' + res.status);
        return res.json();
      })
      .then(function(data){
        var idx = -1;
        for (var i = 0; i < STEPS.length; i++){ if (STEPS[i][0] === data.status) { idx = i; break; } }
        // Only ever move forward — an unrecognized or late status must
        // never regress the bar/checklist back toward zero.
        if (idx !== -1 && idx > confirmedIndex){
          confirmedIndex = idx;
          stepEnteredAt = performance.now();
          applyRowStates();
        }
        if (errorShown){ statusEl.textContent = ''; errorShown = false; }
      })
      .catch(function(){
        if (!errorShown){ statusEl.textContent = 'Reconnecting…'; errorShown = true; }
      });
  }

  function animate(){
    var isFinal = confirmedIndex >= STEPS.length - 1;
    var softTarget;
    if (isFinal){
      softTarget = 100;
    } else {
      var base = basePct(confirmedIndex);
      var next = basePct(confirmedIndex + 1);
      var elapsed = performance.now() - stepEnteredAt;
      // Creep up to 65% of the way toward the next step over ~9s even
      // without a fresh poll result, so the bar always feels alive —
      // it never fully claims a step is done until the backend confirms it.
      var creep = Math.min(elapsed / 9000, 1) * 0.65;
      softTarget = base + creep * (next - base);
    }
    displayPct += (softTarget - displayPct) * 0.07;
    if (Math.abs(softTarget - displayPct) < 0.05) displayPct = softTarget;
    fillEl.style.width = displayPct.toFixed(2) + '%';
    pctEl.textContent = Math.round(displayPct) + '%';
    requestAnimationFrame(animate);
  }

  applyRowStates();
  poll();
  setInterval(poll, 1000);
  requestAnimationFrame(animate);
})();
</script>
"""
    html_code = (template
                 .replace("__CSS__", css)
                 .replace("__CONFIG_JSON__", json.dumps(payload)))

    components.html(html_code, height=90 + len(STEPS) * 41, scrolling=False)


@st.fragment(run_every="1.5s")
def _poll_completion(sid):
    """Invisible polling fragment — owns navigation only.

    A fragment reruns on its own timer without re-rendering the rest of the
    page, so this can poll as often as needed without ever causing the
    visual widget above it to flicker. It renders nothing itself; its only
    job is deciding when the processing page should hand off to the next
    page, and holding briefly on completion so the widget can visibly catch
    up first.
    """
    try:
        r = requests.get(f"{API_BASE}/sessions/{sid}/status", timeout=6)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return  # transient hiccup — the widget already shows "Reconnecting…"

    status = data.get("status", "idle")

    if status == "failed":
        st.session_state.proc_error = data.get("error", "Unknown error")
        st.session_state.proc_failed = True
        st.rerun()
        return

    if status == "complete":
        first_seen = st.session_state.get("_complete_seen_at")
        if first_seen is None:
            st.session_state["_complete_seen_at"] = time.time()
            return
        if time.time() - first_seen >= 1.4:
            st.session_state.pop("_complete_seen_at", None)
            st.session_state.page = "results"
            st.rerun()


def page_processing():
    sid = st.session_state.session_id

    if st.session_state.get("proc_failed"):
        _, col, _ = st.columns([1, 1.6, 1])
        with col:
            st.html(f"<div style='height:{SP4}'></div>")
            st.error(f"Pipeline failed: {st.session_state.get('proc_error', 'Unknown error')}")
            if st.button("← Try Again"):
                st.session_state.proc_failed = False
                st.session_state.proc_error = ""
                st.session_state.page = "upload"
                st.rerun()
        return

    _, col, _ = st.columns([1, 1.6, 1])
    with col:
        st.html(f"<div style='height:{SP4}'></div>")
        st.html(card(f"""
          <div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">PROCESSING</div>
          <div style="color:{TEXT};font-size:20px;font-weight:700;letter-spacing:-.01em;margin-bottom:{SP1}">Analysing your dataset</div>
          <div style="color:{MUTED};font-size:11px;line-height:1.7">
            Profiling &nbsp;·&nbsp; Cleaning &nbsp;·&nbsp; ML Analysis &nbsp;·&nbsp; Report
          </div>
        """, padding=f"{SP3} {SP3}"))
        st.html(f"<div style='height:{SP1}'></div>")
        _render_progress_widget(sid)

    # Invisible — handles navigation only, never re-renders the widget above.
    _poll_completion(sid)

# ══════════════════════════════════════════════════════════════════════════════
# CHART ENGINE
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=600)
def fetch_cleaned_df(session_id):
    try:
        r = requests.get(f"{API_BASE}/sessions/{session_id}/cleaned-csv", timeout=15)
        if r.status_code == 200:
            return pd.read_csv(io.StringIO(r.text))
    except Exception:
        pass
    return None


def generate_charts(df, profile, ml):
    if df is None or df.empty:
        return []

    cols_meta = profile.get("columns", [])
    target    = ml.get("target_column") or profile.get("potential_target")
    task      = (ml.get("task_type") or "").lower()
    num_cols  = [c["name"] for c in cols_meta if c["inferred_type"] == "numerical"  and c["name"] in df.columns]
    cat_cols  = [c["name"] for c in cols_meta if c["inferred_type"] == "categorical" and c["name"] in df.columns]
    date_cols = [c["name"] for c in cols_meta if c["inferred_type"] == "datetime"    and c["name"] in df.columns]

    dfs    = df.sample(min(len(df), 5000), random_state=42) if len(df) > 5000 else df.copy()
    charts = []

    def add(title, fig, cat, wide=False):
        charts.append({"title": title, "fig": fig, "cat": cat, "wide": wide})

    # ── 1. TARGET ANALYSIS ────────────────────────────────────────────────────
    if target and target in df.columns:
        s = df[target].dropna()

        if s.nunique() <= 25 or "classif" in task:
            vc = s.value_counts().head(20).reset_index()
            vc.columns = [target, "Count"]
            vc["Share %"] = (vc["Count"] / vc["Count"].sum() * 100).round(1)

            fig = px.bar(vc, x=target, y="Count",
                         color=target, color_discrete_sequence=CHART_PALETTE,
                         text="Count",
                         title=f"Target Distribution — {target}",
                         labels={target: target, "Count": "Count"})
            fig.update_traces(
                textposition="outside",
                hovertemplate=f"<b>%{{x}}</b><br>Count: %{{y:,}}<br>Share: %{{customdata:.1f}}%<extra></extra>",
                customdata=vc["Share %"])
            fig.update_layout(**base_layout(showlegend=False, bargap=0.25,
                xaxis=axis(target, tickangle=-30), yaxis=axis("Count")))
            add("Target Distribution", fig, "Target Analysis")

            if 2 <= s.nunique() <= 12:
                fig2 = px.pie(vc, names=target, values="Count",
                              color_discrete_sequence=CHART_PALETTE,
                              title=f"Target Class Share — {target}", hole=0.4)
                fig2.update_traces(
                    textinfo="label+percent",
                    hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>")
                fig2.update_layout(**base_layout(h=SMALL_H, margin=dict(l=20, r=20, t=65, b=20)))
                add("Target Class Share", fig2, "Target Analysis")

        else:
            fig = px.histogram(dfs, x=target, nbins=50, marginal="box",
                               color_discrete_sequence=[CHART_PALETTE[0]],
                               title=f"Target Distribution — {target}",
                               labels={target: target, "count": "Frequency"},
                               opacity=0.85)
            mean_v, med_v = s.mean(), s.median()

            for val, color in [(mean_v, "#EF4444"), (med_v, "#10B981")]:
                fig.add_vline(x=val, line_dash="dash", line_color=color, line_width=2)

            for j, (val, label, color) in enumerate(
                [(mean_v, "Mean", "#EF4444"), (med_v, "Median", "#10B981")]
            ):
                fig.add_annotation(
                    x=val,
                    y=0.97 - j * 0.13,
                    xref="x", yref="y domain",
                    text=f"  {label}: {val:.2f}",
                    font=dict(size=10, color=color),
                    showarrow=False,
                    xanchor="left", yanchor="top",
                    bgcolor="rgba(255,255,255,0.82)",
                    borderpad=3,
                )
            fig.update_traces(hovertemplate=f"{target}: %{{x}}<br>Count: %{{y:,}}<extra></extra>")
            fig.update_layout(**base_layout(h=CHART_H + 60,
                xaxis=axis(target), yaxis=axis("Frequency")))
            add("Target Distribution", fig, "Target Analysis")

    # ── 2. MISSING DATA ───────────────────────────────────────────────────────
    miss = [(c["name"], c.get("missing_pct") or 0) for c in cols_meta
            if (c.get("missing_pct") or 0) > 0]
    if miss:
        miss.sort(key=lambda x: x[1], reverse=True)
        mdf = pd.DataFrame(miss, columns=["Column", "Missing %"])
        mdf["Severity"] = mdf["Missing %"].apply(
            lambda p: "High  (>10%)" if p > 10 else "Medium (3–10%)" if p > 3 else "Low (<3%)")
        color_map = {"High  (>10%)": "#EF4444", "Medium (3–10%)": "#F59E0B", "Low (<3%)": "#3B82F6"}
        fig = px.bar(mdf, x="Column", y="Missing %", color="Severity",
                     color_discrete_map=color_map,
                     title="Missing Values by Column",
                     text="Missing %",
                     labels={"Column": "Column", "Missing %": "Missing (%)"})
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                          hovertemplate="<b>%{x}</b><br>Missing: %{y:.1f}%<extra></extra>")
        fig.update_layout(**base_layout(
            xaxis=axis("Column", tickangle=-30), yaxis=axis("Missing (%)"),
            bargap=0.3, legend_title="Severity"))
        add("Missing Values", fig, "Missing Data")

    # ── 3. NUMERICAL ANALYSIS — Histograms ───────────────────────────────────
    for i, cname in enumerate(num_cols[:10]):
        s = dfs[cname].dropna()
        if len(s) < 5:
            continue
        try:
            fig = px.histogram(dfs, x=cname, nbins=40, marginal="violin",
                               color_discrete_sequence=[CHART_PALETTE[i % len(CHART_PALETTE)]],
                               title=f"Distribution — {cname}",
                               labels={cname: cname, "count": "Frequency"},
                               opacity=0.85)
            mean_v, med_v = s.mean(), s.median()

            # Draw lines across all subplots — no built-in annotation_text
            # (add_vline annotates every subplot, causing duplicate stacked labels)
            for val, color in [(mean_v, "#EF4444"), (med_v, "#10B981")]:
                fig.add_vline(x=val, line_dash="dash", line_color=color, line_width=1.5)

            # Single annotation per stat, scoped to the histogram subplot only
            # yref="y domain" targets the main histogram y-axis (0–1 = bottom–top of that subplot)
            # j * 0.13 staggers Mean (top) and Median (below) so they never overlap
            for j, (val, label, color) in enumerate(
                [(mean_v, "Mean", "#EF4444"), (med_v, "Median", "#10B981")]
            ):
                fig.add_annotation(
                    x=val,
                    y=0.97 - j * 0.13,
                    xref="x", yref="y domain",
                    text=f"  {label}: {val:.2f}",
                    font=dict(size=9, color=color),
                    showarrow=False,
                    xanchor="left", yanchor="top",
                    bgcolor="rgba(255,255,255,0.82)",
                    borderpad=3,
                )

            fig.update_traces(hovertemplate=f"{cname}: %{{x}}<br>Count: %{{y:,}}<extra></extra>")
            fig.update_layout(**base_layout(h=CHART_H + 50,
                xaxis=axis(cname), yaxis=axis("Frequency")))
            add(f"{cname} Distribution", fig, "Numerical Analysis")
        except Exception:
            pass

    # Normalised box plots — all numeric features
    if len(num_cols) >= 2:
        try:
            MAX_LBL  = 16
            trunc    = lambda s: s[:MAX_LBL] + "…" if len(s) > MAX_LBL else s
            norm_rows = []
            for col in num_cols[:12]:
                vals = dfs[col].dropna()
                std  = vals.std()
                if std == 0:
                    continue
                z = (vals - vals.mean()) / std
                norm_rows.extend({"Feature": trunc(col), "Z-Score": v} for v in z)
            if norm_rows:
                boxdf = pd.DataFrame(norm_rows)
                fig = px.box(boxdf, x="Feature", y="Z-Score",
                             color="Feature", color_discrete_sequence=CHART_PALETTE,
                             points="outliers",
                             title="Normalised Box Plots — All Numerical Features (Z-Score)",
                             labels={"Feature": "Feature", "Z-Score": "Z-Score (σ)"})
                fig.update_traces(
                    hovertemplate="<b>%{x}</b><br>Z-Score: %{y:.2f}<extra></extra>")
                fig.update_layout(**base_layout(h=CHART_H, showlegend=False, wide=True,
                    xaxis=axis("", tickangle=-35,
                               tickfont=dict(size=10, color="#374151")),
                    yaxis=axis("Z-Score (σ)")))
                add("Normalised Box Plots", fig, "Numerical Analysis", wide=True)
        except Exception:
            pass

    # Violin plots
    if len(num_cols) >= 2:
        try:
            MAX_LBL     = 16
            trunc       = lambda s: s[:MAX_LBL] + "…" if len(s) > MAX_LBL else s
            violin_cols = num_cols[:8]
            rename_map  = {c: trunc(c) for c in violin_cols}
            vdf = dfs[violin_cols].rename(columns=rename_map).melt(
                var_name="Feature", value_name="Value")
            fig = px.violin(vdf, x="Feature", y="Value",
                            color="Feature", color_discrete_sequence=CHART_PALETTE,
                            box=True, points=False,
                            title="Violin Plots — Value Distributions",
                            labels={"Feature": "Feature", "Value": "Value"})
            fig.update_traces(hovertemplate="<b>%{x}</b><br>Value: %{y:.3g}<extra></extra>")
            fig.update_layout(**base_layout(h=CHART_H, showlegend=False, wide=True,
                xaxis=axis("", tickangle=-35,
                           tickfont=dict(size=10, color="#374151")),
                yaxis=axis("Value")))
            add("Violin Plots", fig, "Numerical Analysis", wide=True)
        except Exception:
            pass


    # ── 4. CATEGORICAL ANALYSIS ───────────────────────────────────────────────
    for i, cname in enumerate(cat_cols[:10]):
        meta = next((c for c in cols_meta if c["name"] == cname), {})
        n = 10 if meta.get("is_high_cardinality") else 20
        vc = df[cname].value_counts().head(n).reset_index()
        vc.columns = [cname, "Count"]
        if len(vc) < 2:
            continue
        vc["Share %"] = (vc["Count"] / vc["Count"].sum() * 100).round(1)

        fig = px.bar(vc, x="Count", y=cname, orientation="h",
                     color="Count", color_continuous_scale="Blues",
                     title=f"Value Frequencies — {cname}",
                     text="Count",
                     labels={"Count": "Count", cname: cname})
        fig.update_traces(
            textposition="outside",
            hovertemplate=f"<b>%{{y}}</b><br>Count: %{{x:,}}<br>Share: %{{customdata:.1f}}%<extra></extra>",
            customdata=vc["Share %"])
        fig.update_layout(**base_layout(
            h=max(SMALL_H, len(vc) * 28 + 90),
            margin=dict(l=130, r=60, t=65, b=45),
            xaxis=axis("Count"),
            yaxis=axis(cname, autorange="reversed"),
            showlegend=False, coloraxis_showscale=False))
        add(f"{cname} Frequencies", fig, "Categorical Analysis")

        if 2 <= len(vc) <= 8:
            fig2 = px.pie(vc, names=cname, values="Count",
                          color_discrete_sequence=CHART_PALETTE,
                          title=f"{cname} — Proportions", hole=0.38)
            fig2.update_traces(
                textinfo="label+percent",
                hovertemplate=f"<b>%{{label}}</b><br>Count: %{{value:,}}<br>Share: %{{percent}}<extra></extra>")
            fig2.update_layout(**base_layout(h=SMALL_H, margin=dict(l=20, r=20, t=65, b=20)))
            add(f"{cname} Share", fig2, "Categorical Analysis")

    # ── 5. CORRELATION ANALYSIS ───────────────────────────────────────────────
    if len(num_cols) >= 2:
        try:
            MAX_LBL  = 18
            trunc    = lambda s: s[:MAX_LBL] + "…" if len(s) > MAX_LBL else s
            cc       = num_cols[:16]
            cc_trunc = [trunc(c) for c in cc]
            corr_df  = dfs[cc].corr()
            corr_df.index   = cc_trunc
            corr_df.columns = cc_trunc
            fig = px.imshow(corr_df,
                            color_continuous_scale="RdBu_r",
                            zmin=-1, zmax=1,
                            text_auto=".2f",
                            title="Correlation Matrix — Numerical Features",
                            labels=dict(color="Pearson r"),
                            aspect="auto")
            fig.update_traces(
                textfont_size=9,
                hovertemplate="<b>%{y}</b> × <b>%{x}</b><br>r = %{z:.3f}<extra></extra>")
            # Left/bottom margin = ~7px per char of longest label
            lbl_margin = min(160, max(90, len(max(cc_trunc, key=len)) * 7))
            fig.update_layout(**base_layout(
                h=max(LARGE_H, len(cc) * 40), wide=True,
                margin=dict(l=lbl_margin, r=30, t=70, b=lbl_margin),
                xaxis=axis("", tickangle=-40, tickfont=dict(size=10, color="#374151")),
                yaxis=axis("",              tickfont=dict(size=10, color="#374151")),
                coloraxis=dict(colorbar=dict(
                    title=dict(text="Pearson r", font=dict(size=11)),
                    thickness=14, len=0.8, tickfont=dict(size=10)))))
            add("Correlation Matrix", fig, "Correlation Analysis", wide=True)
        except Exception:
            pass


    # Feature correlation with target
    if target and target in num_cols and len(num_cols) >= 3:
        try:
            others = [c for c in num_cols if c != target]
            corr_rows = []
            for c in others:
                r = dfs[c].corr(dfs[target]) if not dfs[c].isna().all() else 0
                if not pd.isna(r):
                    corr_rows.append({"Feature": c, "Correlation": r, "Abs": abs(r)})
            if corr_rows:
                cdf_plot = pd.DataFrame(corr_rows).sort_values("Abs", ascending=True)
                cdf_plot["Direction"] = cdf_plot["Correlation"].apply(
                    lambda r: "Positive" if r >= 0 else "Negative")
                fig = px.bar(cdf_plot, y="Feature", x="Correlation", orientation="h",
                             color="Direction",
                             color_discrete_map={"Positive": "#3B82F6", "Negative": "#EF4444"},
                             title=f"Feature Correlations with Target — {target}",
                             labels={"Feature": "Feature", "Correlation": f"Pearson r with {target}"})
                fig.update_traces(
                    hovertemplate="<b>%{y}</b><br>r = %{x:.3f}<extra></extra>")
                fig.add_vline(x=0, line_color="#374151", line_width=1.5)
                fig.update_layout(**base_layout(
                    h=max(SMALL_H, len(cdf_plot) * 30 + 90),
                    margin=dict(l=150, r=50, t=65, b=65),
                    xaxis=axis(f"Pearson r with {target}", range=[-1, 1]),
                    yaxis=axis("Feature"),
                    legend_title="Direction"))
                add(f"Correlations with {target}", fig, "Correlation Analysis")
        except Exception:
            pass

    # Scatter matrix / pair plot
    if len(num_cols) >= 3:
        try:
            sc_cols = ([target] + [c for c in num_cols if c != target])[:4] \
                if target in num_cols else num_cols[:4]
            sdf = dfs[sc_cols].dropna()
            if len(sdf) >= 20:
                color_col = (target if target in sc_cols and "classif" in task
                             and df[target].nunique() <= 8 else None)

                # Truncate long names for axis labels so they don't overlap
                MAX_LBL = 18
                labels = {c: (c[:MAX_LBL] + "…" if len(c) > MAX_LBL else c)
                          for c in sc_cols}
                n_dims = len(sc_cols)
                # Each cell is ~160px; left/bottom margin sized to fit truncated labels
                cell_px  = 160
                side_px  = cell_px * n_dims
                fig = px.scatter_matrix(sdf, dimensions=sc_cols, color=color_col,
                                        color_discrete_sequence=CHART_PALETTE,
                                        title="Scatter Matrix — Numerical Features",
                                        labels=labels)
                fig.update_traces(
                    marker=dict(size=3, opacity=0.45, line=dict(width=0)),
                    diagonal_visible=True, showupperhalf=False)
                # Apply truncated labels and small tick font to every axis
                axis_patch = dict(
                    tickfont=dict(size=9, color="#6B7280"),
                    title_font=dict(size=10, color="#374151"),
                )
                fig.update_layout(**base_layout(
                    h=side_px + 100, wide=True,
                    margin=dict(l=130, r=30, t=70, b=130),
                    showlegend=bool(color_col)))
                # Update each individual axis in the splom grid
                for i_ax in range(1, n_dims + 1):
                    sfx = "" if i_ax == 1 else str(i_ax)
                    fig.update_layout(**{
                        f"xaxis{sfx}": axis_patch,
                        f"yaxis{sfx}": axis_patch,
                    })
                add("Scatter Matrix", fig, "Correlation Analysis", wide=True)
        except Exception:
            pass


    # Top correlated pairs — individual scatter + trendline
    if len(num_cols) >= 2:
        try:
            pairs = []
            for i2, a in enumerate(num_cols):
                for b in num_cols[i2 + 1:]:
                    r = abs(dfs[[a, b]].dropna().corr().iloc[0, 1])
                    if not pd.isna(r):
                        pairs.append((a, b, r))
            pairs.sort(key=lambda x: x[2], reverse=True)
            for pi, (a, b, r) in enumerate(pairs[:4]):
                sub = dfs[[a, b]].dropna()
                if len(sub) < 10:
                    continue
                color_col3 = (target if target in dfs.columns and "classif" in task
                              and dfs[target].nunique() <= 8 else None)
                plot_df = dfs[[a, b, color_col3]].dropna() if color_col3 else sub
                fig = px.scatter(plot_df, x=a, y=b,
                                 color=color_col3 if color_col3 else None,
                                 color_discrete_sequence=CHART_PALETTE,
                                 trendline="ols",
                                 title=f"{a} vs {b}   (r = {r:.3f})",
                                 opacity=0.55,
                                 labels={a: a, b: b})
                fig.update_traces(
                    selector=dict(mode="markers"),
                    hovertemplate=f"<b>{a}</b>: %{{x:.3g}}<br><b>{b}</b>: %{{y:.3g}}<extra></extra>")
                fig.update_layout(**base_layout(xaxis=axis(a), yaxis=axis(b),
                    showlegend=bool(color_col3)))
                add(f"{a} vs {b}", fig, "Correlation Analysis")
        except Exception:
            pass

    # ── 6. OUTLIER ANALYSIS ───────────────────────────────────────────────────
    outlier_cols = [c["name"] for c in cols_meta
                    if c["inferred_type"] == "numerical"
                    and (c.get("outlier_count") or 0) > 0
                    and c["name"] in df.columns]
    if outlier_cols:
        for oi, cname in enumerate(outlier_cols[:8]):
            s    = dfs[cname].dropna()
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr  = q3 - q1
            n_out = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
            fig  = px.box(dfs, y=cname,
                          color_discrete_sequence=[CHART_PALETTE[oi % len(CHART_PALETTE)]],
                          points="outliers",
                          title=f"Outlier Analysis — {cname}  ({n_out:,} outliers, {n_out/max(len(s),1)*100:.1f}%)",
                          labels={cname: cname})
            fig.update_traces(
                hovertemplate=f"<b>{cname}</b>: %{{y:.3g}}<extra></extra>",
                marker=dict(size=4, opacity=0.5))
            fig.update_layout(**base_layout(h=SMALL_H,
                yaxis=axis(cname), xaxis=axis("")))
            add(f"{cname} Outliers", fig, "Outlier Analysis")

    # ── 7. NUMERICAL vs TARGET ────────────────────────────────────────────────
    if target and target in df.columns and "classif" in task:
        classes = df[target].dropna().unique()
        if 2 <= len(classes) <= 10:
            for cname in [c for c in num_cols if c != target][:6]:
                try:
                    sub = dfs[[cname, target]].dropna()
                    fig = px.box(sub, x=target, y=cname,
                                 color=target, color_discrete_sequence=CHART_PALETTE,
                                 points="outliers",
                                 title=f"{cname} Distribution by {target}",
                                 labels={cname: cname, target: target})
                    fig.update_traces(
                        hovertemplate=f"<b>%{{x}}</b><br>{cname}: %{{y:.3g}}<extra></extra>",
                        marker=dict(size=3, opacity=0.4))
                    fig.update_layout(**base_layout(showlegend=False,
                        xaxis=axis(target, tickangle=-30), yaxis=axis(cname)))
                    add(f"{cname} by {target}", fig, "Numerical vs Target")
                except Exception:
                    pass

            try:
                agg_rows = []
                for cname in [c for c in num_cols if c != target][:8]:
                    sub  = dfs[[cname, target]].dropna()
                    means = sub.groupby(target)[cname].mean().reset_index()
                    means.columns = [target, "Mean"]
                    means["Feature"] = cname
                    agg_rows.append(means)
                if agg_rows:
                    agg_df = pd.concat(agg_rows, ignore_index=True)
                    fig = px.bar(agg_df, x="Feature", y="Mean", color=target,
                                 barmode="group", color_discrete_sequence=CHART_PALETTE,
                                 title=f"Mean Feature Values per {target} Class",
                                 labels={"Feature": "Feature", "Mean": "Mean Value", target: target})
                    fig.update_traces(
                        hovertemplate="<b>%{x}</b><br>Class: %{data.name}<br>Mean: %{y:.3g}<extra></extra>")
                    fig.update_layout(**base_layout(h=CHART_H, wide=True,
                        xaxis=axis("Feature", tickangle=-30), yaxis=axis("Mean Value"),
                        legend_title=target))
                    add("Mean Feature Values by Class", fig, "Numerical vs Target", wide=True)
            except Exception:
                pass

    if target and target in num_cols and "regress" in task:
        for ri, cname in enumerate([c for c in num_cols if c != target][:6]):
            try:
                sub = dfs[[cname, target]].dropna()
                if len(sub) < 10:
                    continue
                fig = px.scatter(sub, x=cname, y=target,
                                 color_discrete_sequence=[CHART_PALETTE[ri % len(CHART_PALETTE)]],
                                 trendline="ols",
                                 title=f"{cname} vs {target}",
                                 opacity=0.55,
                                 labels={cname: cname, target: target})
                fig.update_traces(
                    selector=dict(mode="markers"),
                    hovertemplate=f"<b>{cname}</b>: %{{x:.3g}}<br><b>{target}</b>: %{{y:.3g}}<extra></extra>")
                fig.update_layout(**base_layout(xaxis=axis(cname), yaxis=axis(target)))
                add(f"{cname} vs {target}", fig, "Numerical vs Target")
            except Exception:
                pass

    # ── 8. CATEGORICAL vs TARGET ──────────────────────────────────────────────
    if target and target in df.columns and "classif" in task:
        classes = df[target].dropna().unique()
        if 2 <= len(classes) <= 8:
            for cname in cat_cols[:5]:
                try:
                    cross     = df.groupby([cname, target]).size().unstack(fill_value=0)
                    cross_pct = cross.div(cross.sum(axis=1), axis=0) * 100
                    cross_top = cross_pct.loc[cross.sum(axis=1).nlargest(12).index]
                    melt      = cross_top.reset_index().melt(
                        id_vars=cname, var_name=target, value_name="Share %")
                    fig = px.bar(melt, x=cname, y="Share %", color=target,
                                 barmode="stack", color_discrete_sequence=CHART_PALETTE,
                                 title=f"{cname} — Class Distribution by Category",
                                 text_auto=".0f",
                                 labels={cname: cname, "Share %": "Share (%)", target: target})
                    fig.update_traces(
                        texttemplate="%{text}%", textposition="inside",
                        hovertemplate=f"<b>%{{x}}</b><br>Class: %{{data.name}}<br>Share: %{{y:.1f}}%<extra></extra>")
                    fig.update_layout(**base_layout(
                        xaxis=axis(cname, tickangle=-30), yaxis=axis("Share (%)"),
                        legend_title=target))
                    add(f"{cname} by {target}", fig, "Categorical vs Target")
                except Exception:
                    pass

    # ── 9. TIME SERIES ANALYSIS ───────────────────────────────────────────────
    for dcol in date_cols[:2]:
        try:
            tmp = dfs.copy()
            tmp[dcol] = pd.to_datetime(tmp[dcol], errors="coerce")
            tmp = tmp.dropna(subset=[dcol]).sort_values(dcol)
            if len(tmp) < 10:
                continue

            if target and target in tmp.columns and pd.api.types.is_numeric_dtype(tmp[target]):
                date_range = (tmp[dcol].max() - tmp[dcol].min()).days
                freq = "ME" if date_range > 90 else "W" if date_range > 20 else "D"
                ts   = tmp.set_index(dcol)[target].resample(freq).mean().dropna()
                roll = ts.rolling(3, min_periods=1).mean()
                if len(ts) >= 5:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=ts.index, y=ts.values, mode="lines+markers",
                        name="Actual", line=dict(color=CHART_PALETTE[0], width=2),
                        marker=dict(size=5, color=CHART_PALETTE[0]),
                        hovertemplate=f"Date: %{{x|%Y-%m-%d}}<br>{target}: %{{y:.3g}}<extra></extra>"))
                    fig.add_trace(go.Scatter(
                        x=roll.index, y=roll.values, mode="lines",
                        name="Rolling Avg (3-period)",
                        line=dict(color=CHART_PALETTE[1], width=2.5, dash="dot"),
                        hovertemplate=f"Date: %{{x|%Y-%m-%d}}<br>Rolling Avg: %{{y:.3g}}<extra></extra>"))
                    fig.update_layout(**base_layout(h=CHART_H, wide=True,
                        title=f"{target} over Time  ({dcol})",
                        xaxis=axis("Date"), yaxis=axis(target)))
                    add(f"{target} Trend", fig, "Time Series Analysis", wide=True)

            other_num = [c for c in num_cols if c != target][:4]
            if other_num:
                date_range = (tmp[dcol].max() - tmp[dcol].min()).days
                freq  = "ME" if date_range > 90 else "W" if date_range > 20 else "D"
                fig   = go.Figure()
                added = 0
                for ti, cname in enumerate(other_num):
                    ts2 = tmp.set_index(dcol)[cname].resample(freq).mean().dropna()
                    if len(ts2) >= 3:
                        fig.add_trace(go.Scatter(
                            x=ts2.index, y=ts2.values, mode="lines", name=cname,
                            line=dict(color=CHART_PALETTE[ti % len(CHART_PALETTE)], width=2),
                            hovertemplate=f"<b>{cname}</b><br>Date: %{{x|%Y-%m-%d}}<br>Avg: %{{y:.3g}}<extra></extra>"))
                        added += 1
                if added:
                    fig.update_layout(**base_layout(h=CHART_H, wide=True,
                        title=f"Numeric Feature Trends over Time  ({dcol})",
                        xaxis=axis("Date"), yaxis=axis("Mean Value"), legend_title="Feature"))
                    add("Numeric Trends over Time", fig, "Time Series Analysis", wide=True)

            month_names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
            mc  = tmp[dcol].dt.month.value_counts().sort_index()
            mdf = pd.DataFrame({"Month": [month_names[i-1] for i in mc.index], "Count": mc.values})
            fig2 = px.bar(mdf, x="Month", y="Count",
                          color="Count", color_continuous_scale="Blues",
                          title=f"Records by Month — {dcol}",
                          text="Count", labels={"Month": "Month", "Count": "Record Count"})
            fig2.update_traces(textposition="outside",
                               hovertemplate="<b>%{x}</b><br>Count: %{y:,}<extra></extra>")
            fig2.update_layout(**base_layout(
                xaxis=axis("Month"), yaxis=axis("Record Count"), coloraxis_showscale=False))
            add(f"{dcol} Monthly Distribution", fig2, "Time Series Analysis")

            dow_names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
            dc2  = tmp[dcol].dt.dayofweek.value_counts().sort_index()
            ddf2 = pd.DataFrame({
                "Day":   [dow_names[i] for i in dc2.index],
                "Count": dc2.values,
                "Type":  ["Weekend" if i >= 5 else "Weekday" for i in dc2.index]})
            fig3 = px.bar(ddf2, x="Day", y="Count", color="Type",
                          color_discrete_map={"Weekend": CHART_PALETTE[2], "Weekday": CHART_PALETTE[0]},
                          title=f"Records by Day of Week — {dcol}",
                          text="Count", labels={"Day": "Day of Week", "Count": "Count", "Type": ""})
            fig3.update_traces(textposition="outside",
                               hovertemplate="<b>%{x}</b><br>Count: %{y:,}<extra></extra>")
            fig3.update_layout(**base_layout(
                xaxis=axis("Day of Week"), yaxis=axis("Count"), legend_title="Day Type"))
            add(f"{dcol} Day of Week", fig3, "Time Series Analysis")
        except Exception:
            pass

    # ── 10. DISTRIBUTIONS — CDF ───────────────────────────────────────────────
    for ci, cname in enumerate(num_cols[:6]):
        s = dfs[cname].dropna().sort_values()
        if len(s) < 10:
            continue
        try:
            cdf_y = pd.Series(range(1, len(s) + 1)) / len(s)
            p5, p25, p50, p75, p95 = s.quantile([.05, .25, .50, .75, .95])
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=s.values, y=cdf_y.values, mode="lines",
                name="CDF",
                line=dict(color=CHART_PALETTE[ci % len(CHART_PALETTE)], width=2.5),
                hovertemplate=f"{cname}: %{{x:.3g}}<br>Percentile: %{{y:.0%}}<extra></extra>"))
            for pct_val, label in [(p5,"P5"),(p25,"Q1"),(p50,"Median"),(p75,"Q3"),(p95,"P95")]:
                fig.add_vline(x=pct_val, line_dash="dot", line_color="#9CA3AF", line_width=1,
                              annotation_text=label, annotation_font_size=9,
                              annotation_font_color="#6B7280",
                              annotation_position="top right")
            fig.update_layout(**base_layout(h=SMALL_H, showlegend=False,
                title=f"Cumulative Distribution — {cname}",
                xaxis=axis(cname), yaxis=axis("Cumulative Probability", range=[0, 1])))
            add(f"{cname} CDF", fig, "Distributions")
        except Exception:
            pass

    return charts


# ══════════════════════════════════════════════════════════════════════════════
# DATA QUALITY & TRANSFORM VERIFICATION  — single source of truth
# ══════════════════════════════════════════════════════════════════════════════
#
# Why this exists: the backend's audit log marks a step "ok" the moment it
# runs without raising an error — it does NOT mean the step found anything to
# fix. A "fill missing median" step executed against a column that already
# has zero missing values still reports "ok", because nothing about running
# it failed. Trusting status=="ok" alone (the old behaviour) is exactly what
# produced "7x fill missing median" badges, "missing values" listed as an
# issue, and a Transforms tab that contradicted a Summary tab reporting 0%
# missing on the very same dataset.
#
# Two rules fix that:
#  1. profile (the dataset's CURRENT, post-pipeline state) is the only
#     source every tab reads dataset-wide numbers from. compute_data_quality()
#     is called once in page_results() and the result is threaded into every
#     tab — nobody recomputes avg missing / duplicate rate / outlier rate
#     locally anymore, so they cannot drift apart.
#  2. An audit entry is only allowed to claim it changed the dataset when
#     there's actual evidence of that — an explicit affected-value count if
#     the backend provides one, or a real row-count delta for operations
#     that are supposed to remove rows. Without either, it's reported as
#     Skipped with the specific reason, never counted in "applied" badges,
#     and never used to justify a "missing values" / "outliers" insight.
#
# Backend follow-up (can't be fixed from this file): the cleaning planner
# should skip generating a fill/cap/normalize step at all when the issue it
# targets isn't present, and each audit_log entry should carry a real
# before/after count (e.g. values_filled, or null_count_before/after) so
# Case 2 below can show exact impact instead of falling back to "Skipped —
# no evidence reported."

_ROW_DELTA_ACTIONS = {"drop_duplicates", "drop_missing_rows", "drop_outlier_rows"}

# Actions whose entire job is "fix issue X if issue X is present" — the
# exact class of action that can silently no-op while still reporting "ok".
_EVIDENCE_REQUIRED_ACTIONS = {
    "fill_missing_mean", "fill_missing_median", "fill_missing_mode", "fill_missing_constant",
    "cap_outliers_iqr", "normalize_category",
    "convert_to_numeric", "convert_to_datetime", "convert_to_category",
}

# Any of these field names, if the backend ever sends one, are trusted as an
# authoritative "this many values/cells were actually touched" count.
_AFFECTED_COUNT_KEYS = (
    "values_changed",    # primary field from updated cleaner
    "values_filled",     # legacy alias
    "cells_affected",    # legacy alias
    "affected_count",    # legacy alias
    "rows_modified",     # legacy alias
    "null_filled",       # legacy alias
)


def _affected_count(e):
    for k in _AFFECTED_COUNT_KEYS:
        v = e.get(k)
        if v is not None:
            try:
                return int(v)
            except (TypeError, ValueError):
                continue
    return None


def classify_audit(audit):
    """Split the raw audit log into transforms with real evidence of impact
    vs ones that don't. Every returned entry carries `_real` (bool) and,
    when `_real` is False, `_skip_reason` explaining why; when an explicit
    affected-value count was available, `_affected` holds it."""
    verified, skipped = [], []
    for raw in audit:
        e = dict(raw)
        action = e.get("action", "")

        if e.get("status") != "ok":
            e["_real"] = False
            e["_skip_reason"] = e.get("detail") or "This step did not complete successfully."
            skipped.append(e)
            continue

        affected = _affected_count(e)
        if affected is not None:
            e["_affected"] = affected
            if affected > 0:
                e["_real"] = True
                verified.append(e)
            else:
                e["_real"] = False
                e["_skip_reason"] = "No matching values were found, so nothing was changed."
                skipped.append(e)
            continue

        if action in _ROW_DELTA_ACTIONS:
            delta = (e.get("rows_after", 0) or 0) - (e.get("rows_before", 0) or 0)
            if delta != 0:
                e["_real"] = True
                verified.append(e)
            else:
                e["_real"] = False
                e["_skip_reason"] = "Row count is identical before and after — nothing was removed."
                skipped.append(e)
            continue

        if action in _EVIDENCE_REQUIRED_ACTIONS:
            e["_real"] = False
            e["_skip_reason"] = ("Backend didn't report how many values this step affected, "
                                  "so it can't be confirmed to have changed the dataset.")
            skipped.append(e)
            continue

        # Structural, binary actions (drop_column, rename_column, ...): "ok"
        # already implies the change happened, there's no partial/no-op state.
        e["_real"] = True
        verified.append(e)

    return verified, skipped


def compute_data_quality(profile):
    """The one place dataset-wide quality numbers get computed. Every tab
    that shows a missing/duplicate/outlier figure reads it from here."""
    cm   = profile.get("columns", [])
    nrow = profile.get("n_rows", 0)
    ndup = profile.get("n_duplicates", 0)

    avg_miss  = sum((c.get("missing_pct") or 0) for c in cm) / max(len(cm), 1)
    dup_pct   = ndup / max(nrow, 1) * 100
    out_cols  = [c["name"] for c in cm if (c.get("outlier_count") or 0) > 0]
    out_pct   = len(out_cols) / max(len(cm), 1) * 100
    hc_cols   = [c["name"] for c in cm if c.get("is_high_cardinality")]
    miss_cols = [c["name"] for c in cm if (c.get("missing_pct") or 0) > 0]

    health = max(0, min(100, round(100 - avg_miss * 1.5 - dup_pct * 2 - out_pct * 0.8)))

    return {
        "avg_miss": avg_miss, "dup_pct": dup_pct, "out_pct": out_pct, "ndup": ndup,
        "out_cols": out_cols, "hc_cols": hc_cols, "miss_cols": miss_cols,
        "health_score": health,
    }


# ══════════════════════════════════════════════════════════════════════════════
# TAB: SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
def tab_summary(data, profile, ml, quality, verified_audit, skipped_audit):
    cm   = profile.get("columns", [])
    nrow = profile.get("n_rows",  0)
    ncol = profile.get("n_cols",  0)
    ndup = quality["ndup"]
    mem  = profile.get("memory_mb",  0.0)
    task = (ml.get("task_type") or "—").replace("_", " ").title()
    nc   = sum(1 for c in cm if c["inferred_type"] == "numerical")
    n_charts_est = nc * 2 + len([c for c in cm if c["inferred_type"] == "categorical"]) + 4

    # ── Metric cards ──────────────────────────────────────────────────────────
    # Each card: label / big value / small subtext — matches Image 1 proportions
    def metric_card(label, value, sub, sub_color=None):
        sc = sub_color or MUTED
        return card(
            f'<div style="color:{MUTED2};font-size:11px;font-weight:400;'
            f'letter-spacing:.01em;margin-bottom:10px;white-space:nowrap;'
            f'overflow:hidden;text-overflow:ellipsis">{label}</div>'
            f'<div style="color:{TEXT};font-size:26px;font-weight:700;'
            f'letter-spacing:-.03em;line-height:1.2;margin-bottom:10px;'
            f'word-break:break-word;overflow-wrap:anywhere;min-width:0;'
            f'max-width:100%;overflow:hidden">{value}</div>'
            f'<div style="color:{sc};font-size:11px;font-weight:400;'
            f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{sub}</div>',
            padding="20px 20px",
            min_h="108px",
            mb="0px",
        )

    metrics = [
        ("Rows",       f"{nrow:,}",       "records in dataset",   None),
        ("Columns",    str(ncol),         "features",             None),
        ("Duplicates", f"{ndup:,}",       f"{ndup/max(nrow,1)*100:.1f}% of rows",
                                          GREEN if ndup == 0 else AMBER),
        ("Memory",     f"{mem:.1f} MB",   "in memory",            None),
        ("Charts",     f"~{n_charts_est}", "generated",           None),
        ("Problem",    task,              "detected",             None),
    ]

    cols = st.columns(6, gap="small")
    for col, (lbl_text, val, sub, sc) in zip(cols, metrics):
        with col:
            st.html(metric_card(lbl_text, val, sub, sc))

    st.html("<div style='height:28px'></div>")

    # ── Health score + Key insights ───────────────────────────────────────────
    left, right = st.columns(2, gap="large")

    with left:
        score = quality["health_score"]
        sc    = GREEN if score >= 80 else AMBER if score >= 60 else RED

        def hbar(label, pct, good=5):
            c = GREEN if pct < good else AMBER if pct < 15 else RED
            w = min(pct * 3, 100)   # scale: 33% missing = full bar
            return (
                f'<div style="margin-bottom:14px">'
                f'<div style="display:flex;justify-content:space-between;'
                f'align-items:center;margin-bottom:6px">'
                f'<span style="color:{MUTED2};font-size:11px">{label}</span>'
                f'<span style="color:{c};font-size:11px;font-weight:600">{pct:.1f}%</span></div>'
                f'<div style="background:{GRAY4};height:4px;border-radius:2px">'
                f'<div style="background:{c};height:4px;width:{w:.0f}%;'
                f'border-radius:2px;transition:width .4s ease"></div>'
                f'</div></div>'
            )

        st.html(card(
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:16px">DATASET HEALTH SCORE</div>'
            f'<div style="display:flex;align-items:baseline;gap:4px;margin-bottom:24px">'
            f'<span style="color:{sc};font-size:52px;font-weight:700;'
            f'letter-spacing:-.04em;line-height:1">{score}</span>'
            f'<span style="color:{MUTED};font-size:18px;font-weight:400">/100</span>'
            f'</div>'
            + hbar("Missing values",  quality["avg_miss"], 5)
            + hbar("Duplicate rate",  quality["dup_pct"],  1)
            + hbar("Outlier exposure", quality["out_pct"], 10),
            padding="24px",
        ))

    with right:
        insights = []
        if quality["ndup"] > 0:
            insights.append((AMBER, f"{quality['ndup']:,} duplicate rows remain in the dataset"))
        removed_dupes = next((e for e in verified_audit if e.get("action") == "drop_duplicates"), None)
        if removed_dupes:
            n_removed = (removed_dupes.get("rows_before", 0) or 0) - (removed_dupes.get("rows_after", 0) or 0)
            insights.append((GREEN, f"{n_removed:,} duplicate rows removed during cleaning"))
        if quality["avg_miss"] > 0:
            insights.append((AMBER, f"Average {quality['avg_miss']:.1f}% missing values across dataset"))
        if quality["miss_cols"]:
            insights.append((MUTED2, f"{len(quality['miss_cols'])} columns with missing data: "
                             f"{', '.join(quality['miss_cols'][:4])}"))
        if quality["out_cols"]:
            insights.append((MUTED2, f"{len(quality['out_cols'])} numerical columns contain outliers"))
        if quality["hc_cols"]:
            insights.append((MUTED2, f"High-cardinality columns: {', '.join(quality['hc_cols'][:3])}"))
        const = profile.get("constant_cols", [])
        if const:
            insights.append((MUTED2, f"Constant columns dropped: {', '.join(const[:3])}"))
        if ml.get("target_column"):
            insights.append((GREEN, f"Target column identified: {ml['target_column']} → {task}"))
        if not insights:
            insights.append((GREEN, "Dataset looks clean — no major issues detected"))

        items = "".join(
            f'<div style="display:flex;align-items:flex-start;gap:12px;'
            f'padding:10px 0;border-bottom:1px solid {BORDER}">'
            f'<div style="width:6px;height:6px;border-radius:50%;background:{dot_color};'
            f'flex:none;margin-top:5px"></div>'
            f'<span style="color:{MUTED2};font-size:12px;line-height:1.55">{text}</span></div>'
            for dot_color, text in insights[:8]
        )
        st.html(card(
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:4px">KEY INSIGHTS</div>'
            + items,
            padding="24px",
        ))

    # ── Cleaning summary ──────────────────────────────────────────────────────
    st.html("<div style='height:12px'></div>")
    if verified_audit:
        by_type    = Counter(e.get("action", "") for e in verified_audit)
        pills_str  = "".join(
            pill(f"{v}× {k.replace('_', ' ')}", GRAY4, MUTED2)
            for k, v in by_type.most_common(10))
        rows_removed = sum(
            max(0, (e.get("rows_before", 0) or 0) - (e.get("rows_after", 0) or 0))
            for e in verified_audit if e.get("action") in _ROW_DELTA_ACTIONS
        )
        st.html(card(
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:12px">CLEANING ACTIONS APPLIED</div>'
            f'<div style="margin-bottom:12px">{pills_str}</div>'
            f'<div style="color:{MUTED};font-size:11px">'
            f'{len(verified_audit)} actions executed'
            f'&nbsp;·&nbsp;{rows_removed:,} rows removed'
            f'&nbsp;·&nbsp;dataset ready for modelling</div>',
            padding="20px 24px",
        ))
    elif skipped_audit:
        st.html(card(
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:12px">CLEANING ACTIONS APPLIED</div>'
            f'<div style="color:{MUTED};font-size:12px">No cleaning actions were needed — '
            f'the dataset already met quality thresholds on ingestion.</div>',
            padding="20px 24px",
        ))

    # ── Insights narrative ────────────────────────────────────────────────────
    insights_text = data.get("insights", "")
    if insights_text:
        st.html("<div style='height:12px'></div>")
        feats    = ml.get("suggested_features", [])
        feat_str = ", ".join(feats[:8]) + ("…" if len(feats) > 8 else "") if feats else "—"
        pre      = ml.get("preprocessing_notes", "—")
        st.html(card(
            f'<div style="display:flex;gap:40px;flex-wrap:wrap">'
            f'<div style="flex:2;min-width:240px">'
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:12px">KEY INSIGHTS</div>'
            f'<div style="color:{TEXT};font-size:13px;line-height:1.8;'
            f'font-weight:300">{insights_text}</div>'
            f'</div>'
            f'<div style="flex:1;min-width:180px">'
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:12px">SUGGESTED FEATURES</div>'
            f'<div style="color:{MUTED2};font-size:12px;line-height:1.8;'
            f'margin-bottom:20px">{feat_str}</div>'
            f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.12em;'
            f'font-weight:500;margin-bottom:12px">PREPROCESSING</div>'
            f'<div style="color:{MUTED2};font-size:12px;line-height:1.7">{pre}</div>'
            f'</div></div>',
            padding="24px",
        ))


# ── Inline spark helpers (SVG, no JS) ────────────────────────────────────────
def _spark_bar(pct, color=TEXT, h=8, w=80):
    """Tiny horizontal bar — inline SVG."""
    fill = min(max(pct, 0), 100) / 100 * w
    return (f'<svg width="{w}" height="{h}" style="vertical-align:middle">'
            f'<rect width="{w}" height="{h}" fill="{GRAY4}" rx="1"/>'
            f'<rect width="{fill:.1f}" height="{h}" fill="{color}" rx="1"/>'
            f'</svg>')

def _skew_badge(skew):
    if skew is None:
        return ""
    v = abs(skew)
    if v < 0.5:
        return pill("symmetric", GRAY4, MUTED2)
    if v < 1:
        return pill(f"{'right' if skew>0 else 'left'}-skewed", GRAY4, MUTED2)
    return pill(f"heavily {'right' if skew>0 else 'left'}-skewed", GRAY4, AMBER)

def _corr_badge(r):
    if r is None:
        return "—"
    ac = abs(r)
    c = GREEN if ac > .5 else AMBER if ac > .2 else MUTED2
    return f'<span style="color:{c};font-weight:600">{r:+.2f}</span>'

# ══════════════════════════════════════════════════════════════════════════════
# TAB: DATA PROFILE
# ══════════════════════════════════════════════════════════════════════════════
def tab_data_profile(profile, target_col=None, df=None):
    cm = profile.get("columns", [])
    if not cm:
        st.info("No profile data available.")
        return

    # ── Pre-compute target correlations if df available ───────────────────────
    target_corrs = {}
    if df is not None and target_col and target_col in df.columns:
        tgt = df[target_col]
        if pd.api.types.is_numeric_dtype(tgt):
            for c in cm:
                cname = c["name"]
                if cname != target_col and cname in df.columns:
                    try:
                        target_corrs[cname] = df[cname].corr(tgt)
                    except Exception:
                        pass

    # ── Date columns summary ──────────────────────────────────────────────────
    date_metas = [c for c in cm if c.get("inferred_type") == "datetime"]
    if date_metas:
        date_items = ""
        for c in date_metas:
            dr = c.get("date_range") or {}
            mn = dr.get("min") or c.get("min_val") or "—"
            mx = dr.get("max") or c.get("max_val") or "—"
            freq = c.get("inferred_frequency") or "—"
            date_items += (
                f'<div style="display:flex;justify-content:space-between;align-items:center;'
                f'padding:6px 0;border-bottom:1px solid {BORDER}">'
                f'<span style="color:{TEXT};font-size:11px;font-weight:500">{c["name"]}</span>'
                f'<span style="color:{MUTED2};font-size:10px">{mn} → {mx}</span>'
                f'<span style="color:{MUTED};font-size:10px">{freq}</span>'
                f'</div>'
            )
        st.html(card(
            lbl("Date / Time Columns") +
            f'<div style="display:grid;grid-template-columns:1fr 1fr 80px;'
            f'color:{MUTED};font-size:9px;letter-spacing:.06em;margin-bottom:{SP1}">'
            f'<span>COLUMN</span><span>RANGE</span><span>FREQ</span></div>'
            + date_items,
            padding=f"{SP2} {SP3}"
        ))
        st.html(f"<div style='height:{SP2}'></div>")

    # ── Summary table with inline spark bars ─────────────────────────────────
    rows = []
    for c in cm:
        flags = []
        if (c.get("missing_pct") or 0) > 0:    flags.append("Missing")
        if (c.get("outlier_count") or 0) > 0:   flags.append("Outliers")
        if c.get("is_high_cardinality"):          flags.append("High Card")
        if (c.get("unique_count") or 0) <= 1:    flags.append("Constant")
        if abs(c.get("skewness") or 0) > 2:     flags.append("Skewed")
        if not flags:                             flags.append("Clean")
        miss_pct = c.get("missing_pct") or 0
        corr_val = target_corrs.get(c["name"])
        rows.append({
            "Column":       c["name"],
            "Type":         c["inferred_type"],
            "Non-null":     f'{100 - miss_pct:.0f}%',
            "Null %":       miss_pct,
            "Unique":       c.get("unique_count") or 0,
            "Corr w/ target": round(corr_val, 3) if corr_val is not None else None,
            "Flags":        " · ".join(flags),
        })

    # Custom HTML table — full dark theme control
    has_corr = bool(target_corrs)
    header_cols = ["Column", "Type", "Non-null", "Null %", "Unique"]
    if has_corr: header_cols.append("Corr w/ target")
    header_cols.append("Flags")

    def _flag_html(flags_list):
        colors = {"Clean":"#1a3a1a,#22c55e","Missing":"#3a1a1a,#ef4444",
                  "Outliers":"#2a2a1a,#f59e0b","High Card":"#1a1a3a,#6b8aff",
                  "Constant":"#2a2a2a,#888888","Skewed":"#2a1a2a,#c084fc"}
        out = ""
        for f in flags_list:
            bg, fg = colors.get(f, "#2a2a2a,#888888").split(",")
            out += f'<span style="background:{bg};color:{fg};font-size:9px;padding:2px 7px;border-radius:6px;margin-right:4px;white-space:nowrap">{f}</span>'
        return out

    def _null_bar(pct):
        w = min(pct * 2, 100)
        c = "#ef4444" if pct > 15 else "#f59e0b" if pct > 5 else "#444"
        return (f'<div style="display:flex;align-items:center;gap:6px">'
                f'<div style="flex:1;background:#1a1a1a;height:4px;border-radius:2px;min-width:60px">'
                f'<div style="background:{c};height:4px;width:{w:.0f}%;border-radius:2px"></div>'
                f'</div><span style="color:#888;font-size:10px;white-space:nowrap">{pct:.1f}%</span></div>')

    th_style = f'padding:10px 14px;text-align:left;color:#555;font-size:9px;letter-spacing:.1em;font-weight:500;border-bottom:1px solid #1f1f1f;white-space:nowrap;background:#0f0f0f'
    th_r = f'padding:10px 14px;text-align:right;color:#555;font-size:9px;letter-spacing:.1em;font-weight:500;border-bottom:1px solid #1f1f1f;white-space:nowrap;background:#0f0f0f'
    thead = "<tr>" + "".join(f'<th style="{th_style}">{h.upper()}</th>' for h in header_cols) + "</tr>"

    tbody = ""
    for i, r in enumerate(rows):
        bg = "#111111" if i % 2 == 0 else "#0e0e0e"
        td = f'background:{bg};border-bottom:1px solid #161616;padding:9px 14px;vertical-align:middle'
        td_r = f'background:{bg};border-bottom:1px solid #161616;padding:9px 14px;text-align:right;vertical-align:middle'
        corr_val = target_corrs.get(r["Column"])
        if corr_val is not None:
            ac = abs(corr_val)
            cc = "#22c55e" if ac > .5 else "#f59e0b" if ac > .2 else "#555"
            corr_cell = f'<span style="color:{cc};font-weight:600;font-size:11px">{corr_val:+.3f}</span>'
        else:
            corr_cell = f'<span style="color:#333">None</span>'

        cells = (
            f'<td style="{td}"><span style="color:#fff;font-size:11px;font-weight:500">{r["Column"]}</span></td>'
            f'<td style="{td}"><span style="color:#666;font-size:10px">{r["Type"]}</span></td>'
            f'<td style="{td_r}"><span style="color:#888;font-size:10px">{r["Non-null"]}</span></td>'
            f'<td style="{td}">{_null_bar(r["Null %"])}</td>'
            f'<td style="{td_r}"><span style="color:#888;font-size:10px">{r["Unique"]:,}</span></td>'
        )
        if has_corr: cells += f'<td style="{td_r}">{corr_cell}</td>'
        cells += f'<td style="{td}">{_flag_html(r["Flags"].split(" · "))}</td>'
        tbody += f'<tr>{cells}</tr>'

    table_html = (
        f'<div style="overflow-x:auto;border:1px solid {BORDER};border-radius:{RADIUS};overflow:hidden">'
        f'<table style="width:100%;border-collapse:collapse;background:{CARD}">'
        f'<thead>{thead}</thead><tbody>{tbody}</tbody></table></div>'
    )
    st.html(table_html)

    st.html(f"<div style='height:{SP2}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP1};font-weight:500">COLUMN DETAILS</div>')

    for c in cm:
        itype = c.get("inferred_type", "unknown")
        miss  = c.get("missing_pct") or 0
        corr_str = _corr_badge(target_corrs.get(c["name"])) if target_corrs else ""
        corr_label = f' · corr {corr_str}' if corr_str else ""
        with st.expander(f"{c['name']}  ·  {itype}  ·  {miss:.1f}% null{corr_label.replace('<span','<span') if not corr_str else ''}"):
            dc1, dc2, dc3 = st.columns([1, 1, 1], gap="large")
            with dc1:
                iqr = (c.get("q75") or 0) - (c.get("q25") or 0)
                st.html(
                    lbl("Metadata") +
                    f'<table style="width:100%;border-collapse:collapse">'
                    + stat_row("Data type",    c.get("dtype", "—"))
                    + stat_row("Null count",   c.get("missing_count") or 0)
                    + stat_row("Null %",       f"{miss:.2f}%")
                    + stat_row("Unique values",c.get("unique_count") or 0, border=False)
                    + "</table>"
                )
            with dc2:
                if itype == "numerical":
                    skew = c.get("skewness")
                    miss_bar = _spark_bar(miss, RED if miss > 10 else AMBER if miss > 0 else GREEN)
                    st.html(
                        lbl("Statistics") +
                        f'<table style="width:100%;border-collapse:collapse">'
                        + stat_row("Mean",    f"{c.get('mean',0):.4f}"    if c.get("mean")    is not None else "—")
                        + stat_row("Median",  f"{c.get('median',0):.4f}"  if c.get("median")  is not None else "—")
                        + stat_row("Std Dev", f"{c.get('std',0):.4f}"     if c.get("std")     is not None else "—")
                        + stat_row("Min",     f"{c.get('min_val',0):.4f}" if c.get("min_val") is not None else "—")
                        + stat_row("Max",     f"{c.get('max_val',0):.4f}" if c.get("max_val") is not None else "—")
                        + stat_row("Q25 / Q75", f"{c.get('q25',0):.3f} / {c.get('q75',0):.3f}")
                        + stat_row("IQR",     f"{iqr:.4f}")
                        + stat_row("Skewness",f"{skew:.3f}" if skew is not None else "—")
                        + stat_row("Outliers",str(c.get("outlier_count") or 0), border=False)
                        + "</table>"
                        + f'<div style="margin-top:8px">{_skew_badge(skew)}</div>'
                        + f'<div style="margin-top:6px;color:{MUTED};font-size:9px">Null coverage</div>'
                        + f'<div style="margin-top:4px">{miss_bar}</div>'
                    )
                elif itype == "categorical":
                    top = c.get("top_values") or {}
                    total = sum(top.values()) or 1
                    rows_html = "".join(
                        f'<div style="margin-bottom:5px">'
                        f'<div style="display:flex;justify-content:space-between;font-size:10px;margin-bottom:2px">'
                        f'<span style="color:{MUTED2}">{str(k)[:28]}</span>'
                        f'<span style="color:{TEXT}">{v} ({v/total*100:.0f}%)</span></div>'
                        + _spark_bar(v / total * 100, GRAY3, 5, 100)
                        + "</div>"
                        for k, v in list(top.items())[:6]
                    )
                    st.html(
                        lbl("Top Values") +
                        f'<div style="color:{MUTED};font-size:10px;margin-bottom:8px">'
                        f'Cardinality: {c.get("cardinality", 0)}</div>'
                        + rows_html
                    )
                elif itype == "datetime":
                    dr = c.get("date_range") or {}
                    mn = dr.get("min") or c.get("min_val") or "—"
                    mx = dr.get("max") or c.get("max_val") or "—"
                    freq = c.get("inferred_frequency") or "—"
                    st.html(
                        lbl("Date Info") +
                        f'<table style="width:100%;border-collapse:collapse">'
                        + stat_row("Earliest",  str(mn))
                        + stat_row("Latest",    str(mx))
                        + stat_row("Frequency", str(freq), border=False)
                        + "</table>"
                    )
            with dc3:
                # Sample values
                samples = c.get("sample_values") or c.get("top_values") or {}
                if samples:
                    if isinstance(samples, dict):
                        sample_list = [str(k) for k in list(samples.keys())[:8]]
                    else:
                        sample_list = [str(v) for v in list(samples)[:8]]
                    pills_html = "".join(
                        f'<span style="background:{GRAY4};color:{MUTED2};font-size:9px;'
                        f'padding:2px 7px;border-radius:1px;margin:2px 2px 2px 0;'
                        f'display:inline-block">{v[:20]}</span>'
                        for v in sample_list
                    )
                    st.html(lbl("Sample Values") + f'<div style="line-height:1.8">{pills_html}</div>')
                if target_corrs.get(c["name"]) is not None:
                    r = target_corrs[c["name"]]
                    ac = abs(r)
                    bar_color = GREEN if ac > .5 else AMBER if ac > .2 else GRAY3
                    st.html(
                        f'<div style="margin-top:10px">'
                        + lbl(f"Corr w/ {target_col}") +
                        f'<div style="font-size:28px;font-weight:700;color:{bar_color};letter-spacing:-.03em;margin:8px 0">'
                        f'{r:+.3f}</div>'
                        + f'<div style="margin-top:6px">{_spark_bar(ac * 100, bar_color, 8, 100)}</div>'
                        f'</div>'
                    )


# ══════════════════════════════════════════════════════════════════════════════
# TAB: TRANSFORMS
# ══════════════════════════════════════════════════════════════════════════════
def _issue(action):
    m = {
        "fill_missing_mean":"missing values", "fill_missing_median":"missing values",
        "fill_missing_mode":"missing values",  "fill_missing_constant":"missing values",
        "drop_missing_rows":"missing values",  "drop_duplicates":"duplicates",
        "cap_outliers_iqr":"outliers",         "drop_outlier_rows":"outliers",
        "drop_column":"redundant column",      "normalize_category":"category inconsistency",
        "convert_to_numeric":"wrong dtype",    "convert_to_datetime":"wrong dtype",
        "convert_to_category":"wrong dtype",   "rename_column":"column name",
    }
    return m.get(action, "data quality")


def tab_transforms(verified_audit, skipped_audit, cleaning_plan):
    audit = verified_audit + skipped_audit
    if not audit:
        st.info("No transformations were evaluated for this dataset.")
        return

    strategy = (cleaning_plan or {}).get("overall_strategy", "")
    outcome  = (cleaning_plan or {}).get("expected_outcome", "")
    if strategy:
        st.html(card(
            lbl("Cleaning Strategy") +
            f'<div style="color:{TEXT};font-size:12px;line-height:1.6;margin-bottom:{SP1}">{strategy}</div>'
            f'<div style="color:{MUTED};font-size:11px">{outcome}</div>'
        ))
        st.html(f"<div style='height:{SP2}'></div>")

    if skipped_audit:
        st.html(
            f'<div style="color:{MUTED};font-size:10px;margin-bottom:{SP2}">'
            f'{len(verified_audit)} of {len(audit)} planned actions made a measurable change to the data — '
            f'the rest are listed below as Skipped, with the reason.</div>'
        )

    # ── Build row data ────────────────────────────────────────────────────────
    tbl = []
    for e in audit:
        delta    = (e.get("rows_after", 0) or 0) - (e.get("rows_before", 0) or 0)
        affected = e.get("_affected")
        if delta != 0:
            change = f"{delta:+,d} rows"
        elif affected is not None:
            change = f"{affected:,} values"
        else:
            change = "—"
        tbl.append({
            "column":    e.get("column") or "dataset",
            "operation": e.get("action", "").replace("_", " "),
            "issue":     _issue(e.get("action", "")) if e.get("_real") else "no issue found",
            "real":      e.get("_real", False),
            "change":    change,
        })

    # ── Status badge helper ───────────────────────────────────────────────────
    def _status_badge(real):
        if real:
            return (f'<span style="background:#0d2b1a;color:{GREEN};font-size:9px;'
                    f'padding:3px 9px;border-radius:6px;font-weight:600;'
                    f'letter-spacing:.04em">✓ Applied</span>')
        return (f'<span style="background:#2b1f0a;color:{AMBER};font-size:9px;'
                f'padding:3px 9px;border-radius:6px;font-weight:600;'
                f'letter-spacing:.04em">⚠ Skipped</span>')

    def _issue_pill(issue_text):
        color_map = {
            "outliers":              ("#2b1f0a", AMBER),
            "missing values":        ("#2b1212", RED),
            "duplicates":            ("#1a1a2b", "#6b8aff"),
            "wrong dtype":           ("#1a2b1a", MUTED2),
            "redundant column":      ("#222",    MUTED2),
            "category inconsistency":("#1a1a2b", MUTED2),
            "column name":           ("#222",    MUTED2),
            "data quality":          ("#222",    MUTED2),
            "no issue found":        ("#1a1a1a", "#444"),
        }
        bg, fg = color_map.get(issue_text, ("#1e1e1e", MUTED2))
        return (f'<span style="background:{bg};color:{fg};font-size:9px;'
                f'padding:3px 9px;border-radius:6px;font-weight:500">{issue_text}</span>')

    # ── HTML table — mirrors Data Profile table styling exactly ───────────────
    th = (f'padding:11px 16px;text-align:left;color:#555;font-size:9px;'
          f'letter-spacing:.1em;font-weight:500;border-bottom:1px solid #1f1f1f;'
          f'white-space:nowrap;background:#0f0f0f')
    th_r = (f'padding:11px 16px;text-align:right;color:#555;font-size:9px;'
            f'letter-spacing:.1em;font-weight:500;border-bottom:1px solid #1f1f1f;'
            f'white-space:nowrap;background:#0f0f0f')

    thead = (
        f'<tr>'
        f'<th style="{th}">COLUMN</th>'
        f'<th style="{th}">OPERATION</th>'
        f'<th style="{th}">ISSUE</th>'
        f'<th style="{th}">STATUS</th>'
        f'<th style="{th_r}">CHANGE</th>'
        f'</tr>'
    )

    tbody = ""
    for i, r in enumerate(tbl):
        bg  = "#111111" if i % 2 == 0 else "#0e0e0e"
        td  = (f'background:{bg};border-bottom:1px solid #161616;'
               f'padding:11px 16px;vertical-align:middle')
        td_r = (f'background:{bg};border-bottom:1px solid #161616;'
                f'padding:11px 16px;text-align:right;vertical-align:middle')
        tbody += (
            f'<tr>'
            f'<td style="{td}"><span style="color:{TEXT};font-size:11px;font-weight:600">'
            f'{r["column"]}</span></td>'
            f'<td style="{td}"><span style="color:{MUTED2};font-size:11px">'
            f'{r["operation"]}</span></td>'
            f'<td style="{td}">{_issue_pill(r["issue"])}</td>'
            f'<td style="{td}">{_status_badge(r["real"])}</td>'
            f'<td style="{td_r}"><span style="color:{MUTED2};font-size:11px">'
            f'{r["change"]}</span></td>'
            f'</tr>'
        )

    st.html(
        f'<div style="overflow-x:auto;border:1px solid {BORDER};'
        f'border-radius:{RADIUS};overflow:hidden">'
        f'<table style="width:100%;border-collapse:collapse;background:{CARD}">'
        f'<thead>{thead}</thead><tbody>{tbody}</tbody>'
        f'</table></div>'
    )

    st.html(f"<div style='height:{SP2}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP1};font-weight:500">DETAILED LOG</div>')

    for e in audit:
        action   = e.get("action", "").replace("_", " ")
        col      = e.get("column") or "dataset"
        real     = e.get("_real", False)
        sc       = GREEN if real else MUTED
        icon     = "✓" if real else "⚠"
        delta    = (e.get("rows_after", 0) or 0) - (e.get("rows_before", 0) or 0)
        affected = e.get("_affected")

        with st.expander(f"{icon}  {action}  ·  {col}"):
            ec1, ec2 = st.columns([1, 2], gap="large")
            with ec1:
                rows_html = (
                    lbl("Details") +
                    f'<table style="width:100%;border-collapse:collapse;table-layout:fixed">'
                    + stat_row("Action",  f'<span style="word-break:break-word">{action}</span>')
                    + stat_row("Column",  f'<code style="color:{MUTED2};font-size:10px">{col}</code>')
                    + stat_row("Status",  f'<span style="color:{sc}">{"Applied" if real else "Skipped"}</span>')
                )
                if affected is not None:
                    aff_color = GREEN if affected > 0 else MUTED
                    rows_html += stat_row("Values changed",
                        f'<span style="color:{aff_color};font-weight:600">{affected:,}</span>')
                if e.get("null_before") is not None:
                    rows_html += stat_row("Nulls before", f"{e['null_before']:,}")
                if e.get("null_after") is not None:
                    rows_html += stat_row("Nulls after",  f"{e['null_after']:,}")
                if e.get("outliers_before") is not None:
                    rows_html += stat_row("Outliers before", f"{e['outliers_before']:,}")
                if e.get("outliers_after") is not None:
                    rows_html += stat_row("Outliers after",  f"{e['outliers_after']:,}")
                rows_html += (
                    stat_row("Rows before", f"{e.get('rows_before',0):,}")
                    + stat_row("Rows after", f"{e.get('rows_after',0):,}")
                    + stat_row("Row change", f"{delta:+,d}" if delta != 0 else "—", border=False)
                    + "</table>"
                )
                st.html(rows_html)
            with ec2:
                detail = e.get("detail", "")
                reason_label = "Reasoning" if real else "Why it was skipped"
                reason_text  = e.get("reason", "—") if real else e.get("_skip_reason", "—")
                border_color = BORDER if real else AMBER
                st.html(
                    lbl(reason_label) +
                    f'<div style="color:{TEXT if real else MUTED2};font-size:11px;line-height:1.7;'
                    f'padding-left:{SP2};border-left:2px solid {border_color}">'
                    f'{reason_text}</div>'
                    + (f'<div style="color:{RED};font-size:10px;margin-top:{SP1};'
                       f'padding-left:{SP2};border-left:2px solid {RED}22;'
                       f'font-family:monospace;line-height:1.5">{detail}</div>' if detail else "")
                )


# ══════════════════════════════════════════════════════════════════════════════
# TAB: CHARTS
# ══════════════════════════════════════════════════════════════════════════════
def tab_charts(session_id, profile, ml):
    with st.spinner("Loading cleaned data and generating charts..."):
        df = fetch_cleaned_df(session_id)

    if df is None:
        st.warning("Cleaned dataset not available yet.")
        return

    charts = generate_charts(df, profile, ml)

    if not charts:
        st.info("No charts could be generated from this dataset.")
        return

    # Chart card + section heading CSS
    st.html(f"""
    <style>
    /* Force white chart backgrounds — overrides Streamlit dark theme at DOM level */
    div[data-testid="stPlotlyChart"] > div {{
        background: #ffffff !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(0,0,0,.07), 0 4px 12px rgba(0,0,0,.07) !important;
        border: 1px solid #E5E7EB !important;
        padding: 8px 8px 4px 8px !important;
        margin-bottom: 8px !important;
    }}
    /* Also target the inner Plotly iframe/div in case of nesting */
    div[data-testid="stPlotlyChart"] iframe,
    div[data-testid="stPlotlyChart"] .js-plotly-plot,
    div[data-testid="stPlotlyChart"] .plot-container {{
        background: #ffffff !important;
    }}
    .chart-summary {{
        font-size:12px; color:{MUTED2}; margin-bottom:8px;
        font-family: Inter, -apple-system, sans-serif;
    }}
    .chart-summary b {{ color:{TEXT}; }}
    </style>
    """)

    categories = list(dict.fromkeys(c["cat"] for c in charts))

    st.html(
        f'<div class="chart-summary">'
        f'<b>{len(charts)}</b> charts across <b>{len(categories)}</b> sections — '
        f'hover for details &nbsp;·&nbsp; drag to zoom &nbsp;·&nbsp; double-click to reset'
        f'</div>'
    )

    PLOT_CFG = {
        "displayModeBar": True,
        "displaylogo": False,
        "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
        "toImageButtonOptions": {"format": "png", "scale": 2},
    }

    for idx, cat in enumerate(categories):
        cat_charts = [c for c in charts if c["cat"] == cat]
        n    = len(cat_charts)
        noun = "chart" if n == 1 else "charts"

        # First heading: tight margin to summary text; subsequent: breathing room above
        top_m = "4px" if idx == 0 else "36px"
        st.html(
            f'<div style="display:flex;align-items:center;gap:14px;'
            f'margin:{top_m} 0 18px 0">'
            f'<span style="color:{MUTED2};font-size:10px;font-weight:600;'
            f'letter-spacing:.12em;text-transform:uppercase;white-space:nowrap;'
            f'font-family:Inter,sans-serif">{cat}</span>'
            f'<div style="flex:1;height:1px;background:{BORDER}"></div>'
            f'<span style="font-size:10px;color:{MUTED};white-space:nowrap;'
            f'font-family:Inter,sans-serif">{n} {noun}</span>'
            f'</div>'
        )

        i = 0
        while i < len(cat_charts):
            chart = cat_charts[i]
            if chart.get("wide"):
                st.plotly_chart(chart["fig"], use_container_width=True, config=PLOT_CFG)
                i += 1
            else:
                nxt = cat_charts[i + 1] if i + 1 < len(cat_charts) else None
                if nxt and not nxt.get("wide"):
                    col_a, col_b = st.columns(2, gap="large")
                    with col_a:
                        st.plotly_chart(chart["fig"], use_container_width=True, config=PLOT_CFG)
                    with col_b:
                        st.plotly_chart(nxt["fig"], use_container_width=True, config=PLOT_CFG)
                    i += 2
                else:
                    st.plotly_chart(chart["fig"], use_container_width=True, config=PLOT_CFG)
                    i += 1

        st.html("<div style='height:8px'></div>")



# ══════════════════════════════════════════════════════════════════════════════
# TAB: ML GUIDANCE
# ══════════════════════════════════════════════════════════════════════════════
def tab_ml_guidance(ml, profile, quality):
    if not ml:
        st.info("ML analysis not available.")
        return

    cm     = profile.get("columns", [])
    nrow   = profile.get("n_rows", 0)
    task   = (ml.get("task_type") or "—").replace("_", " ").title()
    target = ml.get("target_column") or "—"

    # Same underlying numbers as the Summary tab's Health Score — only the
    # composite formula differs here, because ML readiness reasonably also
    # penalises high-cardinality columns, which general data health doesn't.
    avg_miss  = quality["avg_miss"]
    dup_pct   = quality["dup_pct"]
    hc_count  = len(quality["hc_cols"])
    out_count = len(quality["out_cols"])
    readiness = max(0, min(100, round(100 - avg_miss * 1.5 - dup_pct * 2 - hc_count * 4 - out_count * 2)))
    rc        = GREEN if readiness >= 80 else AMBER if readiness >= 60 else RED
    rlabel    = "Ready for modelling" if readiness >= 70 else "Needs improvement" if readiness >= 50 else "Data quality issues"

    mc1, mc2 = st.columns([1, 2], gap="large")
    with mc1:
        st.html(card(
            lbl("Problem Type") +
            f'<div style="color:{TEXT};font-size:26px;font-weight:700;letter-spacing:-.02em;'
            f'margin-bottom:{SP1};word-break:break-word;overflow-wrap:anywhere;line-height:1.2">{task}</div>'
            f'<div style="color:{MUTED2};font-size:11px;margin-bottom:{SP2}">Target: '
            f'<span style="color:{TEXT}">{target}</span></div>'
            + hdivider() +
            lbl("Model Readiness Score") +
            f'<div style="color:{rc};font-size:36px;font-weight:700;letter-spacing:-.03em">'
            f'{readiness}<span style="font-size:14px;color:{MUTED2}">/100</span></div>'
            f'<div style="color:{MUTED};font-size:10px;margin-top:{SP1}">{rlabel}</div>'
        ))
    with mc2:
        st.html(card(
            lbl("Reasoning") +
            f'<div style="color:{TEXT};font-size:12px;line-height:1.7;margin-bottom:{SP2}">{ml.get("reasoning","—")}</div>'
            + hdivider() +
            lbl("Preprocessing Notes") +
            f'<div style="color:{MUTED2};font-size:11px;line-height:1.6">{ml.get("preprocessing_notes","—")}</div>'
        ))

    st.html(f"<div style='height:{SP3}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">RECOMMENDED MODELS</div>')

    models = sorted(ml.get("recommended_models", []), key=lambda x: x.get("priority", 99))
    if models:
        mcols = st.columns(min(len(models), 3), gap="large")
        badges = ["◈ Best fit", "◇ Good fit", "○ Alternative"]
        for mcol, m in zip(mcols, models[:3]):
            with mcol:
                pri  = m.get("priority", 1)
                badge = badges[min(pri - 1, 2)]
                adv  = "".join(f'<div style="color:{GREEN};font-size:11px;padding:3px 0">+ {a}</div>'
                               for a in m.get("advantages", []))
                lims = "".join(f'<div style="color:{MUTED};font-size:11px;padding:3px 0">− {l}</div>'
                               for l in m.get("limitations", []))
                st.html(card(
                    f'<div style="color:{MUTED};font-size:9px;letter-spacing:.08em;margin-bottom:{SP1}">{badge}</div>'
                    f'<div style="color:{TEXT};font-size:15px;font-weight:700;margin-bottom:{SP1}">{m.get("name","")}</div>'
                    f'<div style="color:{MUTED2};font-size:11px;line-height:1.6;margin-bottom:{SP2}">{m.get("why_it_fits","")}</div>'
                    + hdivider() + adv +
                    f'<div style="margin-top:{SP1}">{lims}</div>'
                ))

    # Suggested features
    feats = ml.get("suggested_features", [])
    if feats:
        st.html(f"<div style='height:{SP1}'></div>")
        pills_str = "".join(pill(f, GRAY4, MUTED2) for f in feats[:15])
        st.html(card(lbl("Suggested Features") + pills_str))

    # ── Hyperparameter starters ──────────────────────────────────────────────
    _HPARAMS = {
        "Random Forest": [
            ("n_estimators", "100–500", "More trees = more stable, diminishing returns after 300"),
            ("max_depth", "None or 5–20", "None grows full trees; limit to reduce overfitting"),
            ("min_samples_leaf", "1–10", "Higher values smooth the model"),
            ("max_features", "sqrt / log2", "sqrt for classification, 1/3 of features for regression"),
        ],
        "Gradient Boosting": [
            ("n_estimators", "100–1000", "Use early stopping to find the sweet spot"),
            ("learning_rate", "0.01–0.3", "Lower LR needs more trees; pair with high n_estimators"),
            ("max_depth", "3–8", "Shallow trees preferred; deeper = more overfit risk"),
            ("subsample", "0.6–0.9", "Row subsampling adds regularisation"),
            ("colsample_bytree", "0.6–1.0", "XGBoost/LightGBM: feature subsampling per tree"),
        ],
        "XGBoost": [
            ("n_estimators", "100–1000", "Use early_stopping_rounds=50 on eval set"),
            ("learning_rate", "0.01–0.2", "Alias: eta"),
            ("max_depth", "3–10", "Deeper = more powerful but overfits; start at 6"),
            ("reg_alpha / reg_lambda", "0–10", "L1/L2 regularisation; increase to reduce overfitting"),
        ],
        "LightGBM": [
            ("num_leaves", "20–300", "Main complexity control; keep < 2^max_depth"),
            ("learning_rate", "0.01–0.1", "Pair with n_estimators via early stopping"),
            ("min_child_samples", "5–100", "Prevents fitting tiny leaves"),
            ("feature_fraction", "0.6–1.0", "Subsample features per tree"),
        ],
        "Logistic Regression": [
            ("C", "0.001–100", "Inverse of regularisation strength; try log-scale"),
            ("penalty", "l1 / l2 / elasticnet", "l2 default; l1 for sparse solutions"),
            ("solver", "lbfgs / saga", "saga supports l1 and elasticnet"),
            ("max_iter", "100–1000", "Increase if convergence warning appears"),
        ],
        "SVM": [
            ("C", "0.1–100", "Larger C = tighter margin, higher variance"),
            ("kernel", "rbf / linear / poly", "rbf is a strong default for non-linear data"),
            ("gamma", "scale / auto / 0.001–1", "scale = 1/(n_features*X.var()); smaller = smoother"),
        ],
        "Neural Network": [
            ("hidden_layer_sizes", "(100,) or (64,64)", "Start small; add layers for complex problems"),
            ("activation", "relu / tanh", "relu is default and usually best"),
            ("learning_rate_init", "0.001–0.01", "Adam optimiser default is 0.001"),
            ("alpha", "0.0001–0.1", "L2 regularisation term"),
            ("batch_size", "32–256", "Smaller = noisier but often generalises better"),
        ],
        "Ridge / Lasso": [
            ("alpha", "0.01–100", "Ridge: L2 shrinkage; Lasso: L1 sparsity"),
            ("fit_intercept", "True", "Almost always True"),
            ("normalize", "Use StandardScaler", "Standardise features before fitting"),
        ],
        "K-Nearest Neighbors": [
            ("n_neighbors", "3–21 (odd)", "Odd values avoid ties; use CV to find optimum"),
            ("weights", "uniform / distance", "distance weights closer neighbours higher"),
            ("metric", "euclidean / manhattan", "Standardise features first"),
        ],
    }

    st.html(f"<div style='height:{SP3}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">HYPERPARAMETER STARTING POINTS</div>')

    if models:
        for m in models[:3]:
            mname = m.get("name", "")
            hparams = None
            for key, params in _HPARAMS.items():
                if key.lower() in mname.lower() or mname.lower() in key.lower():
                    hparams = params
                    break
            if not hparams:
                # Try partial match
                for key, params in _HPARAMS.items():
                    words = key.lower().split()
                    if any(w in mname.lower() for w in words if len(w) > 3):
                        hparams = params
                        break
            if hparams:
                rows_html = "".join(
                    f'<tr>'
                    f'<td style="color:{TEXT};font-size:10px;padding:5px 0;border-bottom:1px solid {BORDER};font-family:monospace;white-space:nowrap">{p[0]}</td>'
                    f'<td style="color:{AMBER};font-size:10px;padding:5px 8px;border-bottom:1px solid {BORDER};font-family:monospace;white-space:nowrap">{p[1]}</td>'
                    f'<td style="color:{MUTED};font-size:10px;padding:5px 0;border-bottom:1px solid {BORDER};line-height:1.4">{p[2]}</td>'
                    f'</tr>'
                    for p in hparams
                )
                st.html(card(
                    f'<div style="color:{MUTED};font-size:9px;letter-spacing:.08em;margin-bottom:{SP1}">HYPERPARAMETERS — {mname.upper()}</div>'
                    f'<table style="width:100%;border-collapse:collapse">{rows_html}</table>'
                ))

    # ── Evaluation metrics ────────────────────────────────────────────────────
    task_raw = (ml.get("task_type") or "").lower()
    _METRICS = {
        "classification": [
            ("ROC-AUC",        "Primary",   "Threshold-independent; excellent for imbalanced classes"),
            ("F1 Score",       "Primary",   "Harmonic mean of precision/recall; use macro for multi-class"),
            ("Precision",      "Secondary", "Minimise false positives when FP cost is high"),
            ("Recall",         "Secondary", "Minimise false negatives when FN cost is high"),
            ("Log Loss",       "Tuning",    "Good for probability calibration assessment"),
            ("Matthews Corr",  "Balanced",  "Best single metric for severely imbalanced binary problems"),
        ],
        "regression": [
            ("RMSE",      "Primary",   "Penalises large errors heavily; same units as target"),
            ("MAE",       "Primary",   "Robust to outliers; interpretable average error"),
            ("R²",        "Context",   "Variance explained; avoid as sole metric"),
            ("MAPE",      "Relative",  "Percentage error; undefined when target = 0"),
            ("Huber Loss","Robust",    "Blends MAE and RMSE; set delta to outlier threshold"),
        ],
        "time_series": [
            ("RMSE",      "Primary",   "Standard for point forecasts"),
            ("MASE",      "Relative",  "Scale-independent; better than MAPE for seasonal data"),
            ("Coverage",  "Intervals", "% of actuals inside prediction intervals"),
            ("Winkler",   "Intervals", "Penalises wide or miscalibrated intervals"),
        ],
        "clustering": [
            ("Silhouette",       "Internal", "Cohesion vs separation; range –1 to 1, higher = better"),
            ("Davies-Bouldin",   "Internal", "Lower is better; ratio of within/between cluster distances"),
            ("Calinski-Harabasz","Internal", "Higher = denser, well-separated clusters"),
            ("Inertia",          "Elbow",    "Use elbow plot to choose k in K-Means"),
        ],
    }
    metric_key = next((k for k in _METRICS if k in task_raw), None)
    if not metric_key and "classif" in task_raw:
        metric_key = "classification"
    elif not metric_key and "regress" in task_raw:
        metric_key = "regression"

    if metric_key:
        st.html(f"<div style='height:{SP2}'></div>")
        st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">EVALUATION METRICS</div>')
        mrows = "".join(
            f'<tr>'
            f'<td style="color:{TEXT};font-size:10px;padding:5px 0;border-bottom:1px solid {BORDER};font-weight:500;white-space:nowrap">{mr[0]}</td>'
            f'<td style="padding:5px 8px;border-bottom:1px solid {BORDER}">{pill(mr[1], GRAY4, MUTED2)}</td>'
            f'<td style="color:{MUTED2};font-size:10px;padding:5px 0;border-bottom:1px solid {BORDER};line-height:1.4">{mr[2]}</td>'
            f'</tr>'
            for mr in _METRICS[metric_key]
        )
        st.html(card(f'<table style="width:100%;border-collapse:collapse">{mrows}</table>'))

    # ── Cross-validation strategy ─────────────────────────────────────────────
    date_cols_count = sum(1 for c in cm if c.get("inferred_type") == "datetime")
    is_small = nrow < 5000
    is_imbalanced = ml.get("class_imbalance") or False

    cv_recs = []
    if date_cols_count > 0 or "time" in task_raw or "forecast" in task_raw:
        cv_recs.append(("TimeSeriesSplit", "Mandatory for temporal data — prevents data leakage across time",
                         f"from sklearn.model_selection import TimeSeriesSplit\ncv = TimeSeriesSplit(n_splits=5)"))
    elif is_small:
        cv_recs.append(("Stratified K-Fold (k=10)", "Small dataset — use 10 folds to maximise training signal",
                         f"from sklearn.model_selection import StratifiedKFold\ncv = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)"))
    elif is_imbalanced:
        cv_recs.append(("Stratified K-Fold (k=5)", "Imbalanced classes — stratification preserves class ratios per fold",
                         f"from sklearn.model_selection import StratifiedKFold\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)"))
    else:
        cv_recs.append(("K-Fold (k=5)", "Standard choice for large balanced datasets",
                         f"from sklearn.model_selection import KFold\ncv = KFold(n_splits=5, shuffle=True, random_state=42)"))
    if nrow > 50000:
        cv_recs.append(("Holdout (80/20)", "Large dataset — simple split is fast and reliable",
                         f"from sklearn.model_selection import train_test_split\nX_train, X_test, y_train, y_test = train_test_split(\n    X, y, test_size=0.2, random_state=42, stratify=y)"))

    st.html(f"<div style='height:{SP3}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">CROSS-VALIDATION STRATEGY</div>')
    cv_html = ""
    for cv_name, cv_why, cv_code in cv_recs:
        cv_html += (
            f'<div style="margin-bottom:{SP2}">'
            f'<div style="color:{TEXT};font-size:12px;font-weight:600;margin-bottom:{SP1}">{cv_name}</div>'
            f'<div style="color:{MUTED2};font-size:11px;margin-bottom:{SP1}">{cv_why}</div>'
            f'<div style="background:{CARD2};border:1px solid {BORDER};border-radius:8px;padding:{SP1} {SP2};'
            f'font-family:monospace;font-size:10px;color:{MUTED2};white-space:pre">{cv_code}</div>'
            f'</div>'
        )
    st.html(card(cv_html))

    # ── Class imbalance block ─────────────────────────────────────────────────
    target_col_meta = next((c for c in cm if c["name"] == target), None)
    imb_info = ml.get("class_imbalance_info") or {}
    show_imbalance = (
        "classif" in task_raw and (
            imb_info or
            is_imbalanced or
            (target_col_meta and target_col_meta.get("inferred_type") in ("categorical", "binary"))
        )
    )
    if show_imbalance:
        ratio_txt = imb_info.get("ratio") or "unknown"
        minority_txt = imb_info.get("minority_class") or "minority class"
        st.html(f"<div style='height:{SP2}'></div>")
        st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">CLASS IMBALANCE PLAYBOOK</div>')
        imb_items = [
            (f"Oversample {minority_txt} (SMOTE)", "from imblearn.over_sampling import SMOTE\nsm = SMOTE(random_state=42)\nX_res, y_res = sm.fit_resample(X_train, y_train)",
             "Synthetic minority oversampling — effective when minority ≥ 5%"),
            ("Class weights in model", "model = RandomForestClassifier(class_weight='balanced')\n# or for XGBoost: scale_pos_weight = n_neg / n_pos",
             "Zero overhead; built into most sklearn estimators"),
            ("Threshold tuning", "# After fitting:\nfrom sklearn.metrics import precision_recall_curve\nprec, rec, thresholds = precision_recall_curve(y_val, y_proba)\n# Choose threshold maximising F1 or recall target",
             "Move decision threshold below 0.5 to recall more positives"),
            ("Evaluation metric", "Use ROC-AUC, F1, Matthews Correlation Coefficient\nAvoid plain accuracy — misleading for imbalanced data",
             "Accuracy of 95% is useless when 95% of samples are majority class"),
        ]
        imb_html = ""
        for title, code, note in imb_items:
            imb_html += (
                f'<div style="margin-bottom:{SP2}">'
                f'<div style="color:{TEXT};font-size:11px;font-weight:600;margin-bottom:{SP1}">{title}</div>'
                f'<div style="background:{CARD2};border:1px solid {BORDER};border-radius:8px;padding:{SP1} {SP2};'
                f'font-family:monospace;font-size:10px;color:{MUTED2};white-space:pre;margin-bottom:{SP1}">{code}</div>'
                f'<div style="color:{MUTED};font-size:10px">{note}</div>'
                f'</div>'
            )
        st.html(card(imb_html))

    # ── Feature engineering recipes ───────────────────────────────────────────
    num_cols  = [c["name"] for c in cm if c.get("inferred_type") == "numerical"]
    cat_cols  = [c["name"] for c in cm if c.get("inferred_type") == "categorical"]
    date_cols = [c["name"] for c in cm if c.get("inferred_type") == "datetime"]
    hc_cols   = [c["name"] for c in cm if c.get("is_high_cardinality")]

    recipes = []
    if num_cols:
        recipes.append(("Numeric scaling",
            f"from sklearn.preprocessing import StandardScaler\nscaler = StandardScaler()\nX_train[{num_cols[:3]}] = scaler.fit_transform(X_train[{num_cols[:3]}])\n# StandardScaler: zero mean, unit variance. Use RobustScaler if outliers present.",
            GRAY4, MUTED2))
    if cat_cols and not hc_cols:
        recipes.append(("Categorical encoding",
            f"from sklearn.preprocessing import OneHotEncoder\nenc = OneHotEncoder(handle_unknown='ignore', sparse_output=False)\n# OneHot for low-cardinality. OrdinalEncoder for tree models.",
            GRAY4, MUTED2))
    if hc_cols:
        recipes.append(("High-cardinality encoding",
            f"# Target encoding or frequency encoding for: {hc_cols[:3]}\nimport category_encoders as ce\nenc = ce.TargetEncoder(cols={hc_cols[:3]})\nX_train = enc.fit_transform(X_train, y_train)",
            GRAY4, AMBER))
    if date_cols:
        recipes.append(("Date feature extraction",
            f"df['year'] = df['{date_cols[0]}'].dt.year\ndf['month'] = df['{date_cols[0]}'].dt.month\ndf['dayofweek'] = df['{date_cols[0]}'].dt.dayofweek\ndf['is_weekend'] = (df['dayofweek'] >= 5).astype(int)\ndf['days_since_start'] = (df['{date_cols[0]}'] - df['{date_cols[0]}'].min()).dt.days",
            GRAY4, MUTED2))
    skewed = [c["name"] for c in cm if abs(c.get("skewness") or 0) > 2 and c.get("inferred_type") == "numerical"]
    if skewed:
        recipes.append(("Log-transform skewed features",
            f"import numpy as np\nskewed_cols = {skewed[:4]}\nfor col in skewed_cols:\n    df[col + '_log'] = np.log1p(df[col].clip(lower=0))",
            GRAY4, AMBER))

    if recipes:
        st.html(f"<div style='height:{SP2}'></div>")
        st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">FEATURE ENGINEERING RECIPES</div>')
        rcols = st.columns(min(len(recipes), 2), gap="large")
        for i, (rname, rcode, rbg, rfg) in enumerate(recipes):
            with rcols[i % 2]:
                st.html(card(
                    f'<div style="color:{rfg};font-size:10px;font-weight:600;letter-spacing:.04em;margin-bottom:{SP1}">{rname.upper()}</div>'
                    f'<div style="background:{CARD2};border:1px solid {BORDER};border-radius:8px;padding:{SP1} {SP2};'
                    f'font-family:monospace;font-size:10px;color:{MUTED2};white-space:pre;overflow-x:auto">{rcode}</div>'
                ))

    # ── Pipeline pseudocode ───────────────────────────────────────────────────
    model_name = (models[0].get("name") if models else "YourModel").replace(" ", "")
    best_model_import = {
        "RandomForest": "from sklearn.ensemble import RandomForestClassifier",
        "GradientBoosting": "from sklearn.ensemble import GradientBoostingClassifier",
        "XGBoost": "from xgboost import XGBClassifier",
        "LightGBM": "from lightgbm import LGBMClassifier",
        "LogisticRegression": "from sklearn.linear_model import LogisticRegression",
        "Ridge": "from sklearn.linear_model import Ridge",
        "Lasso": "from sklearn.linear_model import Lasso",
        "SVMLinear": "from sklearn.svm import LinearSVC",
        "SVM": "from sklearn.svm import SVC",
    }.get(model_name, f"from sklearn.??? import {model_name}")

    suffix = "Classifier" if "classif" in task_raw else "Regressor" if "regress" in task_raw else ""
    feat_list = (ml.get("suggested_features") or num_cols[:5] + cat_cols[:3])[:8]
    pipeline_code = f"""from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
{best_model_import}

# Feature selection
features = {feat_list}
X = df[features]
y = df['{target}']

# Pipeline
pipe = Pipeline([
    ('scaler', StandardScaler()),
    ('model',  {model_name}()),   # add hyperparams here
])

# Cross-validate
scores = cross_val_score(pipe, X, y, cv=5,
                         scoring='{"roc_auc" if "classif" in task_raw else "neg_root_mean_squared_error"}')
print(f'CV score: {{scores.mean():.4f}} ± {{scores.std():.4f}}')

# Final fit
pipe.fit(X, y)"""

    st.html(f"<div style='height:{SP2}'></div>")
    st.html(f'<div style="color:{MUTED2};font-size:10px;letter-spacing:.1em;margin-bottom:{SP2};font-weight:500">STARTER PIPELINE</div>')
    st.html(card(
        f'<div style="background:{CARD2};border:1px solid {BORDER};border-radius:8px;padding:{SP2};'
        f'font-family:monospace;font-size:10px;color:{MUTED2};white-space:pre;overflow-x:auto;line-height:1.6">{pipeline_code}</div>'
    ))

    # ── Data leakage warnings ─────────────────────────────────────────────────
    warnings = []
    for c in cm:
        if c["inferred_type"] == "id_like":
            warnings.append(f"<b>{c['name']}</b> — looks like an ID column, high leakage risk")
        if c.get("is_high_cardinality") and c["inferred_type"] == "categorical":
            warnings.append(f"<b>{c['name']}</b> — high cardinality, encode carefully to avoid leakage")
    for p in profile.get("high_correlation_pairs", [])[:3]:
        if target in (p.get("col_a", ""), p.get("col_b", "")):
            other = p["col_b"] if p["col_a"] == target else p["col_a"]
            warnings.append(f"<b>{other}</b> — highly correlated with target ({p['correlation']:.2f}), possible leakage")

    if warnings:
        st.html(f"<div style='height:{SP1}'></div>")
        w_html = "".join(
            f'<div style="display:flex;align-items:flex-start;gap:{SP1};'
            f'padding:{SP1} 0;border-bottom:1px solid {BORDER}">'
            f'<span style="color:{AMBER};font-size:10px;margin-top:2px">⚠</span>'
            f'<span style="color:{MUTED2};font-size:11px;line-height:1.5">{w}</span></div>'
            for w in warnings
        )
        st.html(card(lbl("Data Leakage Warnings") + w_html))


# ══════════════════════════════════════════════════════════════════════════════
# RESULTS PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_results():
    sid = st.session_state.session_id
    try:
        res = requests.get(f"{API_BASE}/sessions/{sid}/results", timeout=30)

        # Non-200 from backend → show status + raw body so it's debuggable
        if res.status_code != 200:
            st.error(
                f"Backend returned HTTP {res.status_code}. "
                f"Response: {res.text[:300] or '(empty body)'}"
            )
            if st.button("← Back to upload"):
                st.session_state.page = "upload"
                st.rerun()
            return

        # Empty body → pipeline likely crashed mid-run without writing results
        if not res.text.strip():
            st.error(
                "The backend returned an empty response. "
                "The pipeline may have crashed on this dataset — check your "
                "terminal (uvicorn logs) for a traceback. "
                "Common causes: Groq API timeout, a column with all-identical "
                "values, or a very large profile JSON exceeding the LLM context."
            )
            col1, col2 = st.columns([1, 5])
            with col1:
                if st.button("← Try again"):
                    st.session_state.page = "upload"
                    st.rerun()
            return

        data = res.json()

    except requests.exceptions.Timeout:
        st.error(
            "Request timed out waiting for results (30s). "
            "Your dataset may be large — wait a few seconds and refresh the page."
        )
        if st.button("↺ Retry"):
            st.rerun()
        return
    except Exception as e:
        st.error(f"Could not load results: {e}")
        if st.button("← Back to upload"):
            st.session_state.page = "upload"
            st.rerun()
        return

    profile  = data.get("profile",       {}) or {}
    audit    = data.get("audit_log",      []) or []
    ml       = data.get("ml_result",      {}) or {}
    cleaning = data.get("cleaning_plan",  {}) or {}
    task     = (ml.get("task_type") or "analysis").replace("_", " ").title()

    # Single source of truth for everything dataset-quality and
    # transform-related across all five tabs below.
    quality = compute_data_quality(profile)
    verified_audit, skipped_audit = classify_audit(audit)

    # ── Header ────────────────────────────────────────────────────────────────
    st.html(
        f'<div style="display:flex;justify-content:space-between;align-items:flex-end;'
        f'padding-bottom:20px;border-bottom:1px solid {BORDER};margin-bottom:20px">'
        f'<div>'
        f'<div style="color:{MUTED};font-size:10px;letter-spacing:.15em;'
        f'margin-bottom:6px;font-weight:500">DS AUTOMATION AGENT</div>'
        f'<div style="color:{TEXT};font-size:22px;font-weight:700;letter-spacing:-.02em;'
        f'line-height:1">{data.get("goal") or "Analysis Results"}</div>'
        f'</div>'
        f'</div>'
    )

    # ── Action buttons — all three identical secondary style ──────────────────
    dl1, dl2, dl3, _ = st.columns([1, 1, 1, 3], gap="small")
    with dl1:
        try:
            r = requests.get(f"{API_BASE}/sessions/{sid}/report", timeout=15)
            if r.status_code == 200:
                st.download_button("↓  PDF Report", data=r.content,
                    file_name=f"ds_report_{sid[:8]}.pdf",
                    mime="application/pdf", use_container_width=True)
        except Exception:
            pass
    with dl2:
        try:
            r = requests.get(f"{API_BASE}/sessions/{sid}/cleaned-csv", timeout=15)
            if r.status_code == 200:
                st.download_button("↓  Cleaned CSV", data=r.content,
                    file_name=f"cleaned_{sid[:8]}.csv",
                    mime="text/csv", use_container_width=True)
        except Exception:
            pass
    with dl3:
        if st.button("↺  New Analysis", use_container_width=True):
            st.session_state.page = "upload"
            st.session_state.session_id = None
            st.rerun()

    st.html("<div style='height:20px'></div>")

    t_sum, t_prof, t_trans, t_charts, t_ml = st.tabs([
        "  Summary  ", "  Data Profile  ", "  Transforms  ",
        "  Charts  ", "  ML Guidance  "
    ])
    _df_for_profile = fetch_cleaned_df(sid)
    _target_col     = ml.get("target_column") or profile.get("potential_target")
    with t_sum:    tab_summary(data, profile, ml, quality, verified_audit, skipped_audit)
    with t_prof:   tab_data_profile(profile, target_col=_target_col, df=_df_for_profile)
    with t_trans:  tab_transforms(verified_audit, skipped_audit, cleaning)
    with t_charts: tab_charts(sid, profile, ml)
    with t_ml:     tab_ml_guidance(ml, profile, quality)


# ── Router ────────────────────────────────────────────────────────────────────
def main():
    defaults = {"page": "upload", "session_id": None,
                "proc_failed": False, "proc_error": ""}
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    {"upload": page_upload, "processing": page_processing,
     "results": page_results}.get(st.session_state.page, page_upload)()


if __name__ == "__main__":
    main()

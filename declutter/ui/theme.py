from declutter.ui.sprites import render_hero_sprites

APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

div[data-testid="stAppViewContainer"] {
  background: radial-gradient(ellipse at top, #1b1147 0%, #05030f 75%);
}

.app-title { font-family:'Press Start 2P', monospace; font-size:22px; color:#ffd23f; letter-spacing:1px; }
.app-path { font-family:'VT323', monospace; font-size:19px; color:#9fb8c9; }

.section-label { font-family:'Press Start 2P', monospace; font-size:11px; color:#ffd23f; margin:14px 0 10px; letter-spacing:1px; }

.file-row { font-family:'VT323', monospace; color:#7ee8fa; font-size:17px; padding:2px 0; }
.file-row.flagged { color:#5a4fb0; opacity:0.6; }

.judges-banner { font-family:'VT323', monospace; border:1px solid #4b3fa8; border-radius:4px; padding:10px 14px; margin-bottom:14px; font-size:15px; color:#dfeaf0; background:rgba(75,63,168,0.15); }
.judges-banner b { color:#ffd23f; }

.col-header { display:flex; align-items:center; gap:6px; font-size:10px; letter-spacing:1px; margin-top:14px; margin-bottom:2px; padding-left:24px; font-family:'Press Start 2P', monospace; }
.col-header .ch-label { width:110px; flex-shrink:0; color:#fff; }
.col-header .ch-score { flex:1; text-align:right; padding-right:19px; color:#fff; }

.pass-block { border:1px solid #3a2f8a; border-radius:4px; padding:10px 14px; margin-bottom:10px; }
.pass-block.pending { opacity:0.35; }
.pass-head { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:8px; }
.pass-head .tag { font-family:'Press Start 2P', monospace; font-size:12px; color:#ffd23f; }
.pass-head .tag.active { animation: flick 0.8s step-end infinite; }
.pass-head .overall { font-family:'VT323', monospace; font-size:24px; color:#fff; }

.sub-row { display:flex; align-items:center; gap:6px; font-family:'VT323', monospace; font-size:15px; margin-bottom:5px; }
.judge-mark { width:18px; flex-shrink:0; text-align:center; font-size:15px; }
.judge-mark.yes { color:#5fe37a; }
.judge-mark.no { color:#ff8080; }
.judge-mark.pending { color:#5a4fb0; }
.sub-label { width:110px; flex-shrink:0; color:#fff; font-family:'Press Start 2P', monospace; font-size:8px; }
.sub-bar-track { flex:1; height:9px; background:#1b1147; border:1px solid #4b3fa8; border-radius:3px; overflow:hidden; }
.sub-bar-fill { height:100%; background:linear-gradient(90deg,#7ee8fa,#4bc6d9); }
.sub-bar-fill.ai { background:linear-gradient(90deg,#ff8a00,#ffd23f); }
.sub-val { width:38px; text-align:right; color:#dfeaf0; font-size:14px; }

.agree-line { font-family:'VT323', monospace; margin-top:8px; padding-top:8px; border-top:1px dashed #3a2f8a; font-size:14px; }
.agree-line.yes { color:#5fe37a; }
.agree-line.no { color:#ff8080; }

@keyframes flick { 50% { opacity:0.4; } }

.tree-box { margin-top:18px; border:1px solid #3a2f8a; border-radius:4px; padding:12px 16px; background:rgba(0,0,0,0.2); font-family:'VT323', monospace; font-size:17px; }
.tree-folder { color:#ffd23f; margin-top:6px; }
.tree-file { color:#7ee8fa; padding-left:22px; }

.status-warn, .status-error {
  margin-top:16px; padding:10px 14px; border-radius:4px; font-size:16px; font-family:'VT323', monospace;
  background:rgba(255,68,68,0.15); border:1px solid #ff4444; color:#ff8080;
}

.corner-bot { display:flex; flex-direction:column; align-items:flex-end; gap:6px; margin-top:-104px; margin-right:6px; }
.corner-bot .bot-caption { width:80px; white-space:nowrap; }  /* width matches .bender's layout box so text-align:center centers the caption under the robot; nowrap lets longer captions (WORKING.../NOT GOOD ENOUGH) overflow symmetrically instead of wrapping */
.bender { width:80px; height:108px; position:relative; translate:-9px 0; scale:0.85; transform-origin:top center; }  /* translate re-centers the art (head/body/chest sit ~9px right of the layout box) so box-centered captions land under the robot's body; individual translate/scale compose with the transform-based pose animations */
.bender .antenna-stem { position:absolute; top:-2px; left:60px; width:4px; height:16px; background:#b8c2cc; transform-origin:bottom; }
.bender .antenna-tip { position:absolute; width:9px; height:9px; background:#ffd23f; border-radius:50%; }
.bender .head { position:absolute; top:6px; left:18px; width:64px; height:46px; background:#c9d2da; border-radius:26px 26px 20px 20px; box-shadow: inset -8px -10px 0 #8b97a3, 0 2px 0 #6b7a87; }
.bender .eyes { position:absolute; top:16px; left:30px; width:42px; height:19px; background:#0a0a0a; border-radius:10px; box-shadow: inset 0 0 0 2px #4a545e; }
.bender .pupil { position:absolute; width:8px; height:8px; background:#7ee8fa; border-radius:50%; box-shadow:0 0 5px #7ee8fa; }
.bender .grille { position:absolute; top:38px; left:34px; width:34px; height:7px; display:flex; gap:2px; }
.bender .grille span { flex:1; background:#5a6672; border-radius:1px; }
.bender .neck { position:absolute; top:50px; left:40px; width:20px; height:8px; background:#8b97a3; }
.bender .body { position:absolute; top:56px; left:10px; width:78px; height:60px; background:#b8c2cc; border-radius:14px; box-shadow: inset -10px 0 0 #8b97a3; }
.bender .chest-light { position:absolute; top:72px; left:40px; width:16px; height:16px; background:#ffd23f; border-radius:50%; box-shadow:0 0 12px #ffd23f, inset -3px -3px 0 #d99e1f; }
.bender .waist { position:absolute; top:114px; left:16px; width:66px; height:9px; background:#6b7a87; border-radius:4px; }
.bender .arm { position:absolute; top:60px; width:13px; height:40px; background:#c9d2da; border-radius:7px; box-shadow: inset -4px 0 0 #8b97a3; }
.bender .foot { position:absolute; top:122px; width:24px; height:13px; background:#8b97a3; border-radius:6px; }
.bender .foot.l { left:12px; } .bender .foot.r { right:12px; }
.bot-caption { font-family:'VT323', monospace; font-size:14px; color:#ffd23f; text-align:center; margin-top:4px; }

@keyframes float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-5px); } }
@keyframes searchx { 0%,100% { transform:translateX(-3px); } 50% { transform:translateX(3px); } }
@keyframes pulse { 0%,100% { box-shadow:0 0 8px #ffd23f; } 50% { box-shadow:0 0 18px #ffd23f; } }
@keyframes bob { 0%,100% { transform:translateY(0) rotate(-3deg); } 50% { transform:translateY(-10px) rotate(-3deg); } }

.bender.pose-idle { animation: float 2.6s ease-in-out infinite; }
.pose-idle .antenna-stem { transform:rotate(20deg); } .pose-idle .antenna-tip { top:-14px; left:74px; }
.pose-idle .pupil.l { top:23px; left:36px; } .pose-idle .pupil.r { top:23px; left:56px; }
.pose-idle .arm.l { left:-2px; transform:rotate(-8deg); } .pose-idle .arm.r { right:-2px; transform:rotate(8deg); }

.bender.pose-working { animation: float 2.6s ease-in-out infinite; }
.pose-working .antenna-stem { transform:rotate(20deg); animation: pulse 1s ease-in-out infinite; border-radius:50%; }
.pose-working .antenna-tip { top:-14px; left:74px; animation: pulse 1s ease-in-out infinite; }
.pose-working .eyes { animation: searchx 1.2s ease-in-out infinite; }
.pose-working .pupil.l { top:20px; left:34px; } .pose-working .pupil.r { top:26px; left:58px; }
.pose-working .arm.l { left:-2px; transform:rotate(-8deg); } .pose-working .arm.r { right:-2px; transform:rotate(8deg); }

.bender.pose-frustrated { rotate:-4deg; }
.pose-frustrated .antenna-stem { transform:rotate(70deg); top:6px; left:56px; } .pose-frustrated .antenna-tip { top:8px; left:70px; background:#ff4444; box-shadow:0 0 8px #ff4444; }
.pose-frustrated .eyes { top:22px; height:12px; }
.pose-frustrated .pupil { background:#ff4444; box-shadow:0 0 6px #ff4444; }
.pose-frustrated .pupil.l { top:22px; left:37px; } .pose-frustrated .pupil.r { top:22px; left:57px; }
.pose-frustrated .brow { position:absolute; width:16px; height:4px; background:#0a0a0a; border-radius:2px; }
.pose-frustrated .brow.l { top:15px; left:32px; transform:rotate(20deg); }
.pose-frustrated .brow.r { top:15px; left:56px; transform:rotate(-20deg); }
.pose-frustrated .arm.l { left:-2px; top:62px; transform:rotate(-4deg); }
.pose-frustrated .arm.r { right:-2px; top:62px; transform:rotate(4deg); }

.bender.pose-excited { animation: bob 0.6s ease-in-out infinite; }
.pose-excited .antenna-stem { transform:rotate(-10deg); animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .antenna-tip { top:-16px; left:52px; animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .eyes { top:14px; height:22px; }
.pose-excited .pupil.l { top:19px; left:35px; width:10px; height:10px; } .pose-excited .pupil.r { top:19px; left:57px; width:10px; height:10px; }
.pose-excited .arm.l { left:-14px; top:40px; transform:rotate(-50deg); } .pose-excited .arm.r { right:-14px; top:40px; transform:rotate(50deg); }
</style>
"""

HERO_CSS = """
.hero-frame { position:relative; overflow:hidden; border-radius:6px; border:2px solid #4b3fa8; min-height:620px; }
.hero-stars { position:absolute; inset:0; pointer-events:none; opacity:0.75; background-image:
  radial-gradient(1.5px 1.5px at 5% 10%, #fff, transparent), radial-gradient(1px 1px at 10% 25%, #fff, transparent),
  radial-gradient(1px 1px at 16% 5%, #fff, transparent), radial-gradient(1.5px 1.5px at 22% 40%, #fff, transparent),
  radial-gradient(1px 1px at 28% 18%, #fff, transparent), radial-gradient(1px 1px at 34% 60%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 40% 8%, #fff, transparent), radial-gradient(1px 1px at 46% 32%, #fff, transparent),
  radial-gradient(1px 1px at 52% 50%, #fff, transparent), radial-gradient(1.5px 1.5px at 58% 15%, #fff, transparent),
  radial-gradient(1px 1px at 64% 70%, #fff, transparent), radial-gradient(1px 1px at 70% 28%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 76% 45%, #fff, transparent), radial-gradient(1px 1px at 82% 12%, #fff, transparent),
  radial-gradient(1px 1px at 88% 55%, #fff, transparent), radial-gradient(1.5px 1.5px at 94% 30%, #fff, transparent),
  radial-gradient(1px 1px at 8% 75%, #fff, transparent), radial-gradient(1px 1px at 18% 88%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 30% 92%, #fff, transparent), radial-gradient(1px 1px at 44% 80%, #fff, transparent),
  radial-gradient(1px 1px at 56% 90%, #fff, transparent), radial-gradient(1.5px 1.5px at 68% 82%, #fff, transparent),
  radial-gradient(1px 1px at 78% 95%, #fff, transparent), radial-gradient(1px 1px at 92% 85%, #fff, transparent); }
.hero-twinkle { position:absolute; width:3px; height:3px; background:#ffd23f; border-radius:50%; box-shadow:0 0 6px #ffd23f; animation: hero-tw 2.4s ease-in-out infinite; }
@keyframes hero-tw { 0%,100% { opacity:0.3; } 50% { opacity:1; } }

.sprite { position:absolute; image-rendering: pixelated; filter: drop-shadow(0 0 6px rgba(0,0,0,0.6)); }
@keyframes driftA { 0% { translate:0 0; } 100% { translate:-18px 10px; } }
@keyframes driftB { 0% { translate:0 0; } 100% { translate:14px -12px; } }
@keyframes driftC { 0% { translate:0 0; } 100% { translate:-10px -14px; } }
@keyframes spin-slow { 0% { rotate:0deg; } 100% { rotate:360deg; } }

.hero-stage { display:flex; align-items:center; justify-content:space-between; padding:44px 56px; min-height:620px; box-sizing:border-box; position:relative; gap:24px; }
.hero-left { flex:1; display:flex; flex-direction:column; gap:34px; z-index:2; max-width:720px; }
.hero-right { z-index:2; flex-shrink:0; }
.hero-title { font-family:'Press Start 2P', monospace; color:#ffd23f; letter-spacing:2px; text-shadow: 0 0 28px rgba(255,210,63,0.6); font-size:72px; line-height:1.2; }
.hero-sub { font-family:'VT323', monospace; color:#7ee8fa; font-size:38px; line-height:1.25; }
.hero-btn { font-family:'Press Start 2P', monospace; background:transparent; border:3px solid #ffd23f; color:#ffd23f; padding:22px 28px; border-radius:4px; letter-spacing:1px; box-shadow: 0 0 16px rgba(255,210,63,0.3); font-size:19px; width:100%; box-sizing:border-box; }

.hero-bot { position:absolute; top:50%; right:280px; translate:0 -50%; scale:2.75; z-index:3; }
.hero-bot .bot-caption {
  margin-top:22px; width:fit-content; margin-left:auto; margin-right:auto;
  border:2px solid #ffd23f; border-radius:4px; padding:4px 12px;
  background:rgba(5,3,15,0.7); box-shadow:0 0 10px rgba(255,210,63,0.3);
}
"""

_WIDTH_CONTROL_CSS = """
header[data-testid="stHeader"] { display:none; }

div[data-testid="stMainBlockContainer"] { max-width:780px; margin:0 auto; }
div[data-testid="stMainBlockContainer"]:has(.hero-frame) { max-width:100%; margin:0; padding-left:0; padding-right:0; }

div[data-testid="stButton"] button {
  font-family:'Press Start 2P', monospace; background:rgba(5,3,15,0.75); border:3px solid #ffd23f;
  color:#ffd23f; padding:14px 18px; border-radius:4px; letter-spacing:1px;
  box-shadow: 0 0 16px rgba(255,210,63,0.3); font-size:13px;
}
div[data-testid="stButton"] button:hover {
  background:rgba(255,210,63,0.15); border-color:#fff; color:#fff;
}
button[data-testid="stPopoverButton"] {
  font-family:'VT323', monospace; font-size:19px; background:rgba(27,17,71,0.85);
  border:2px solid #4b3fa8; color:#8be9fd; border-radius:4px;
}
button[data-testid="stPopoverButton"]:hover { border-color:#ffd23f; color:#ffd23f; }
/* Streamlit nests the label in its own div with its own font-family.
   stIconMaterial must keep its icon font or the ligature name renders as text. */
div[data-testid="stButton"] button *:not([data-testid="stIconMaterial"]),
button[data-testid="stPopoverButton"] *:not([data-testid="stIconMaterial"]) { font-family:inherit; }

div[data-testid="stMainBlockContainer"]:has(.hero-frame) div[data-testid="stButton"] {
  margin-top:-100px; margin-left:58px; margin-bottom:56px; width:330px; position:relative; z-index:5;
}
div[data-testid="stMainBlockContainer"]:has(.hero-frame) div[data-testid="stButton"] button {
  padding:18px 22px; font-size:15px; width:100%;
}
"""

APP_CSS = APP_CSS.replace("</style>", _WIDTH_CONTROL_CSS + "</style>")

APP_CSS = APP_CSS.replace("</style>", HERO_CSS + "</style>")

_BENDER_HTML = """
<div class="{wrapper_class}">
  <div class="bender pose-{pose}">
    <div class="antenna-stem"></div><div class="antenna-tip"></div>
    <div class="head"></div><div class="eyes"></div>{brow_html}
    <div class="pupil l"></div><div class="pupil r"></div>
    <div class="grille"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <div class="neck"></div>
    <div class="body"></div><div class="chest-light"></div><div class="waist"></div>
    <div class="arm l"></div><div class="arm r"></div>
    <div class="foot l"></div><div class="foot r"></div>
  </div>
  <div class="bot-caption">{caption}</div>
</div>
"""

_BROW_HTML = '<div class="brow l"></div><div class="brow r"></div>'

_CAPTIONS = {
    "idle": "READY",
    "working": "WORKING...",
    "frustrated": "NOT GOOD ENOUGH",
    "excited": "DONE!",
}


def render_mascot(pose: str, hero: bool = False) -> str:
    brow_html = _BROW_HTML if pose == "frustrated" else ""
    caption = _CAPTIONS.get(pose, "")
    wrapper_class = "hero-bot" if hero else "corner-bot"
    return _BENDER_HTML.format(pose=pose, brow_html=brow_html, caption=caption, wrapper_class=wrapper_class)


_HERO_TWINKLES = [
    (15, 20, 0), (55, 48, 0.9), (80, 35, 1.7), (30, 88, 0.5),
]


def render_hero_stage(pose: str) -> str:
    twinkles = "".join(
        f'<div class="hero-twinkle" style="top:{top}%; left:{left}%; animation-delay:{delay}s;"></div>'
        for top, left, delay in _HERO_TWINKLES
    )
    return (
        '<div class="hero-stars"></div>'
        + twinkles
        + render_hero_sprites()
        + render_mascot(pose, hero=True)
    )

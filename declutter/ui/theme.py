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

.col-header { display:flex; align-items:center; gap:6px; font-size:10px; letter-spacing:1px; margin-bottom:6px; padding-left:24px; font-family:'Press Start 2P', monospace; }
.col-header .ch-label { width:110px; flex-shrink:0; color:#fff; }
.col-header .ch-score { flex:1; text-align:right; padding-right:38px; color:#fff; }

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

.corner-bot { display:flex; flex-direction:column; align-items:center; gap:6px; }
.bender { width:80px; height:108px; position:relative; transform:scale(0.85); transform-origin:top center; }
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

.pose-idle .bender { animation: float 2.6s ease-in-out infinite; }
.pose-idle .antenna-stem { transform:rotate(20deg); } .pose-idle .antenna-tip { top:-14px; left:74px; }
.pose-idle .pupil.l { top:23px; left:36px; } .pose-idle .pupil.r { top:23px; left:56px; }
.pose-idle .arm.l { left:-2px; transform:rotate(-8deg); } .pose-idle .arm.r { right:-2px; transform:rotate(8deg); }

.pose-working .bender { animation: float 2.6s ease-in-out infinite; }
.pose-working .antenna-stem { transform:rotate(20deg); animation: pulse 1s ease-in-out infinite; border-radius:50%; }
.pose-working .antenna-tip { top:-14px; left:74px; animation: pulse 1s ease-in-out infinite; }
.pose-working .eyes { animation: searchx 1.2s ease-in-out infinite; }
.pose-working .pupil.l { top:20px; left:34px; } .pose-working .pupil.r { top:26px; left:58px; }
.pose-working .arm.l { left:-2px; transform:rotate(-8deg); } .pose-working .arm.r { right:-2px; transform:rotate(8deg); }

.pose-frustrated .bender { transform:rotate(-4deg); }
.pose-frustrated .antenna-stem { transform:rotate(70deg); top:6px; left:56px; } .pose-frustrated .antenna-tip { top:8px; left:70px; background:#ff4444; box-shadow:0 0 8px #ff4444; }
.pose-frustrated .eyes { top:22px; height:12px; }
.pose-frustrated .pupil { background:#ff4444; box-shadow:0 0 6px #ff4444; }
.pose-frustrated .pupil.l { top:22px; left:37px; } .pose-frustrated .pupil.r { top:22px; left:57px; }
.pose-frustrated .brow { position:absolute; width:16px; height:4px; background:#0a0a0a; border-radius:2px; }
.pose-frustrated .brow.l { top:15px; left:32px; transform:rotate(20deg); }
.pose-frustrated .brow.r { top:15px; left:56px; transform:rotate(-20deg); }
.pose-frustrated .arm.l { left:-2px; top:62px; transform:rotate(-4deg); }
.pose-frustrated .arm.r { right:-2px; top:62px; transform:rotate(4deg); }

.pose-excited .bender { animation: bob 0.6s ease-in-out infinite; }
.pose-excited .antenna-stem { transform:rotate(-10deg); animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .antenna-tip { top:-16px; left:52px; animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .eyes { top:14px; height:22px; }
.pose-excited .pupil.l { top:19px; left:35px; width:10px; height:10px; } .pose-excited .pupil.r { top:19px; left:57px; width:10px; height:10px; }
.pose-excited .arm.l { left:-14px; top:40px; transform:rotate(-50deg); } .pose-excited .arm.r { right:-14px; top:40px; transform:rotate(50deg); }
</style>
"""

_BENDER_HTML = """
<div class="corner-bot">
  <div class="bender pose-{pose}">
    <div class="antenna-stem"></div><div class="antenna-tip"></div>
    <div class="head"></div><div class="eyes"></div>
    {brow_html}
    <div class="pupil l"></div><div class="pupil r"></div>
    <div class="grille"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <div class="neck"></div><div class="arm l"></div><div class="arm r"></div>
    <div class="body"></div><div class="chest-light"></div><div class="waist"></div>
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


def render_mascot(pose: str) -> str:
    brow_html = _BROW_HTML if pose == "frustrated" else ""
    caption = _CAPTIONS.get(pose, "")
    return _BENDER_HTML.format(pose=pose, brow_html=brow_html, caption=caption)

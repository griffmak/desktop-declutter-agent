import json
from pathlib import Path

import anthropic
import streamlit as st

from declutter import categorizer, critic, executor, metrics, planner, scanner
from declutter.ui import mascot, render, session
from declutter.ui import theme
from declutter.ui.folder_picker import pick_folder
from declutter.ui.theme import APP_CSS, render_mascot

DEFAULT_MODEL = "claude-sonnet-5"
MAX_PASSES = 3


def _init_state():
    defaults = {
        "screen": 1,
        "directory": None,
        "manifest": None,
        "session_paths": None,
        "planner_result": None,
        "status": mascot.STATUS_IDLE,
        "api_error": None,
        "applied": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _make_client():
    return anthropic.Anthropic()


def _title():
    st.markdown('<div class="app-title">THE FILE SORTER</div>', unsafe_allow_html=True)


def _screen_folder_picker():
    pose = mascot.mascot_pose_for(st.session_state.status)
    st.markdown(
        '<div class="hero-frame">'
        + theme.render_hero_stage(pose)
        + '<div class="hero-stage">'
        + '<div class="hero-left">'
        + '<div class="hero-title">THE FILE<br>SORTER</div>'
        + "<div class=\"hero-sub\">Point me at a messy folder.<br>I'll take it from here.</div>"
        + "</div><div class=\"hero-right\"></div></div></div>",
        unsafe_allow_html=True,
    )
    if st.button("CHOOSE A FOLDER"):
        chosen = pick_folder()
        if chosen:
            st.session_state.directory = chosen
            st.session_state.manifest = scanner.scan(chosen)
            st.session_state.session_paths = session.new_session_paths()
            st.session_state.screen = 2
            st.rerun()


def _screen_scan_results():
    manifest = st.session_state.manifest
    eligible = [m for m in manifest if not m["manual_only"]]
    flagged = [m for m in manifest if m["manual_only"]]

    _title()
    st.markdown(
        f'<div class="app-path">&#128193; {st.session_state.directory} '
        f'&#8226; {len(manifest)} files</div>',
        unsafe_allow_html=True,
    )
    st.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                unsafe_allow_html=True)

    st.markdown('<div class="section-label">ELIGIBLE FILES</div>', unsafe_allow_html=True)
    for item in eligible:
        st.markdown(f'<div class="file-row">{item["name"]}</div>', unsafe_allow_html=True)

    if flagged:
        st.markdown('<div class="section-label">FLAGGED FOR REVIEW</div>', unsafe_allow_html=True)
        for item in flagged:
            st.markdown(f'<div class="file-row flagged">{item["name"]}</div>',
                        unsafe_allow_html=True)

    if st.button("PROPOSE PLAN"):
        st.session_state.screen = 3
        st.rerun()


def _judge_row_html(label: str, pct, passed) -> str:
    if pct is None:
        mark_class, mark_char, pct_text, fill = "pending", "&#8226;", "-", 0
    else:
        mark_class = "yes" if passed else "no"
        mark_char = "&#10003;" if passed else "&#10008;"
        pct_text = f"{pct}%"
        fill = pct
    fill_class = "sub-bar-fill ai" if "AI" in label else "sub-bar-fill"
    return (
        f'<div class="sub-row"><span class="judge-mark {mark_class}">{mark_char}</span>'
        f'<span class="sub-label">{label}</span>'
        f'<div class="sub-bar-track"><div class="{fill_class}" style="width:{fill}%"></div></div>'
        f'<span class="sub-val">{pct_text}</span></div>'
    )


def _render_pass_rows(container, rows, in_progress: bool):
    html = []
    for pass_num in range(1, MAX_PASSES + 1):
        row = next((r for r in rows if r["pass_num"] == pass_num), None)
        if row is None:
            row = render.pending_row(pass_num)
            block_class = "pass-block pending"
            overall = "-"
            tag_class = "tag"
        else:
            block_class = "pass-block"
            overall = f'{row["overall_pct"]}%'
            is_latest = pass_num == len(rows)
            tag_class = "tag active" if (in_progress and is_latest) else "tag"

        html.append(f'<div class="{block_class}">')
        html.append(f'<div class="pass-head"><span class="{tag_class}">TRY {pass_num}</span>'
                     f'<span class="overall">{overall}</span></div>')
        html.append(_judge_row_html("Judge 1: Rules", row["rules_pct"], row["rules_pass"]))
        html.append(_judge_row_html("Judge 2: AI", row["ai_pct"], row["ai_pass"]))
        if row["agree"] is not None:
            agree_class = "yes" if row["agree"] else "no"
            html.append(f'<div class="agree-line {agree_class}">{row["agreement_text"]}</div>')
        html.append("</div>")
    container.markdown("".join(html), unsafe_allow_html=True)


def _judges_header():
    col1, col2 = st.columns(2)
    with col1:
        with st.popover("? Judge 1: Rules"):
            st.write(
                "Plain code, no AI, no opinions. It counts things: is one folder "
                "eating everything, are there too many or too few folders, is "
                "anything buried too deep, do two files collide on the same name."
            )
    with col2:
        with st.popover("? Judge 2: AI"):
            st.write(
                "A second, separate Claude call judges the plan on its own. It "
                "never sees the first AI's reasoning, just the raw result."
            )
    # rendered after the popovers so it sits directly above the pass blocks
    # it labels, not stranded above the popover row
    st.markdown(
        '<div class="col-header"><span class="ch-label">JUDGE</span>'
        '<span class="ch-score">QUALITY SCORE</span></div>',
        unsafe_allow_html=True,
    )


def _render_tree(plan: list[dict]) -> str:
    by_folder: dict[str, list[str]] = {}
    for item in plan:
        by_folder.setdefault(item["dest_folder"], []).append(Path(item["src_path"]).name)
    html = ['<div class="tree-box"><div class="section-label" '
            'style="margin-bottom:4px">PROPOSED PLAN</div>']
    for folder in sorted(by_folder):
        html.append(f'<div class="tree-folder">&#128193; {folder}/</div>')
        for name in sorted(by_folder[folder]):
            html.append(f'<div class="tree-file">{name}</div>')
    html.append("</div>")
    return "".join(html)


def _run_propose_plan(pass_container, mascot_container):
    manifest = [m for m in st.session_state.manifest if not m["manual_only"]]
    client = _make_client()

    def categorize_fn(mf, prior_feedback=None):
        return categorizer.propose_plan(mf, client, model=DEFAULT_MODEL,
                                         prior_feedback=prior_feedback)

    def critique_fn(mf, plan):
        return critic.score_plan(mf, plan, client, model=DEFAULT_MODEL)

    rows_so_far = []

    def on_pass(pass_data):
        rows_so_far.append(render.build_pass_rows([pass_data])[0])
        _render_pass_rows(pass_container, rows_so_far, in_progress=True)

    st.session_state.status = mascot.STATUS_PROPOSING
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)

    try:
        result = planner.run(manifest, categorize_fn, critique_fn, metrics.compute_metrics,
                              max_passes=MAX_PASSES, on_pass=on_pass)
    except Exception as exc:
        st.session_state.api_error = str(exc)
        st.session_state.status = mascot.STATUS_IDLE
        return

    paths = st.session_state.session_paths
    paths["plan_path"].write_text(json.dumps({
        "plan": result.plan,
        "metrics": result.metrics,
        "critic_score": result.critic_score,
        "passes": result.passes,
        "converged": result.converged,
    }, indent=2))

    st.session_state.planner_result = result
    st.session_state.api_error = None
    st.session_state.status = (
        mascot.STATUS_CONVERGED if result.converged else mascot.STATUS_NON_CONVERGED
    )
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)


def _screen_propose_plan():
    _title()
    mascot_container = st.empty()
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)

    st.markdown(
        '<div class="judges-banner"><b>Two judges check every try.</b> They never see '
        "each other's work. Both have to say yes before we call a plan done. The numbers "
        "below are <b>quality scores out of 100</b>, not confidence &#8212; how good each "
        "judge thinks the plan is, not how sure they are.</div>",
        unsafe_allow_html=True,
    )
    _judges_header()

    pass_container = st.empty()
    _render_pass_rows(pass_container, [], in_progress=True)

    if st.session_state.planner_result is None and st.session_state.api_error is None:
        if st.button("PROPOSE PLAN", key="run_propose"):
            _run_propose_plan(pass_container, mascot_container)
            st.rerun()
        return

    if st.session_state.api_error:
        st.markdown(
            f'<div class="status-error">Couldn\'t reach Claude: {st.session_state.api_error}. '
            "Check your connection or API key.</div>",
            unsafe_allow_html=True,
        )
        if st.button("RETRY"):
            st.session_state.api_error = None
            st.rerun()
        return

    result = st.session_state.planner_result
    rows = render.build_pass_rows(result.pass_history)
    _render_pass_rows(pass_container, rows, in_progress=False)

    if not result.converged:
        st.markdown(
            '<div class="status-warn">Didn\'t fully agree after 3 tries &#8212; '
            "review carefully before applying.</div>",
            unsafe_allow_html=True,
        )

    st.markdown(_render_tree(result.plan), unsafe_allow_html=True)

    if st.button("APPLY"):
        st.session_state.screen = 4
        st.rerun()


def _screen_apply():
    _title()
    st.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                unsafe_allow_html=True)

    result = st.session_state.planner_result
    paths = st.session_state.session_paths

    if not st.session_state.applied:
        executor.apply_plan(result.plan, st.session_state.directory, paths["undo_log_path"])
        st.session_state.applied = True
        st.session_state.status = mascot.STATUS_APPLIED
        st.rerun()

    st.markdown('<div class="section-label">DONE</div>', unsafe_allow_html=True)
    st.write("Files moved.")

    if st.button("UNDO"):
        executor.undo(paths["undo_log_path"])
        st.session_state.applied = False
        st.session_state.status = mascot.STATUS_IDLE
        st.session_state.screen = 1
        st.session_state.directory = None
        st.session_state.manifest = None
        st.session_state.planner_result = None
        st.rerun()


def main():
    st.set_page_config(page_title="The File Sorter", page_icon="\U0001F47E", layout="wide")
    st.markdown(APP_CSS, unsafe_allow_html=True)
    _init_state()

    screens = {
        1: _screen_folder_picker,
        2: _screen_scan_results,
        3: _screen_propose_plan,
        4: _screen_apply,
    }
    screens[st.session_state.screen]()

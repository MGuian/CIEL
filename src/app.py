"""C.I.E.L. — Streamlit entry point.  Run:  streamlit run src/app.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from agents import CielAgent  # noqa: E402
from config.settings import Settings, get_settings  # noqa: E402
from database import db  # noqa: E402
from src import services, styles, ui  # noqa: E402
from tools.file_processor import DocumentText  # noqa: E402

ICON = ROOT / "src" / "assets" / "icon.png"
DEFAULT_FILE_PROMPT = "I attached a file. Give me a short summary of it and suggest how we can study it."

st.set_page_config(
    page_title="C.I.E.L.",
    page_icon=str(ICON) if ICON.exists() else "🔷",
    layout="wide",
    initial_sidebar_state="expanded",
)


def stream_answer(agent: CielAgent, text: str, history, docs) -> tuple[str, dict]:
    """Render the agent's events live and return (content, meta) to persist."""
    meta: dict = {}
    tools_slot = st.container()
    answer = st.empty()
    answer.markdown("Thinking…")
    content = ""
    for event in agent.stream_reply(text, history, docs):
        if event.kind == "tool":
            meta.setdefault("tools", []).append(event.data)
            with tools_slot, st.expander(f"Tool used: {event.data['name']}"):
                st.markdown(event.data["detail"])
        elif event.kind == "text":
            content += event.data
            answer.markdown(content + " ▌")
        elif event.kind == "final":
            content = event.data
            answer.markdown(content)
        elif event.kind == "sources":
            meta["sources"] = event.data
        elif event.kind == "notice":
            meta["notice"] = event.data
        elif event.kind in ("blocked", "error"):
            content = event.data
            meta["skip_context"] = True
            if event.kind == "error":
                meta["error"] = True
                answer.error(content)
            else:
                answer.markdown(content)
    if meta.get("sources"):
        with st.expander(f"Sources ({len(meta['sources'])})"):
            for i, src in enumerate(meta["sources"], start=1):
                st.markdown(f"{i}. [{ui._plain(src['title'])}]({src['url']})")
    if meta.get("notice"):
        st.caption(f"Unverified: {meta['notice']}")
    return content, meta


def chat_box(settings: Settings, key: str, disabled: bool = False):
    return st.chat_input(
        "Ask C.I.E.L. anything about computer engineering",
        accept_file="multiple",
        file_type=["pdf", "docx"],
        max_chars=settings.max_input_chars,
        disabled=disabled,
        key=key,
    )


def run_turn(settings: Settings, conv, text: str, files, prior_messages, used_default: bool) -> None:
    was_empty = not prior_messages
    is_new = conv is None
    if is_new:
        conv = db.create_conversation(services.make_title(text))
        st.session_state["active_id"] = conv.id

    added, file_errors = services.ingest_files(conv.id, files, settings) if files else ([], [])
    user_meta: dict = {}
    if added:
        user_meta["files"] = [d.filename for d in added]
    if file_errors:
        user_meta["file_errors"] = file_errors

    history = services.build_history(prior_messages)
    db.add_message(conv.id, "user", text, user_meta)
    ui.render_message("user", text, user_meta)

    with st.chat_message("assistant"):
        if used_default and not added:
            content = "I couldn't read the attached file, so there is nothing to summarize yet. Check the message above and try another PDF or DOCX."
            meta = {"skip_context": True}
            st.markdown(content)
        else:
            docs = [DocumentText(d.filename, d.text) for d in db.list_documents(conv.id)]
            content, meta = stream_answer(CielAgent(settings), text, history, docs)
    db.add_message(conv.id, "assistant", content, meta)
    if is_new or added or was_empty:
        st.rerun()


def main() -> None:
    settings = get_settings()
    db.init_db()
    styles.inject()
    state = st.session_state
    state.setdefault("active_id", None)

    conv = db.get_conversation(state["active_id"]) if state["active_id"] else None
    if state["active_id"] and conv is None:
        state["active_id"] = None
    ui.render_sidebar(conv, settings)
    ui.maybe_confirm_delete(settings)

    messages = db.get_messages(conv.id) if conv else []
    if not settings.has_api_key:
        ui.render_setup(settings)
    for_welcome = not messages and settings.has_api_key
    welcome = st.empty()
    if for_welcome:
        # Start screen: logo, tagline and the input box centered together.
        with welcome.container(key="welcome"):
            ui.render_welcome()
            submission = chat_box(settings, key="chat_welcome")
    else:
        for msg in messages:
            ui.render_message(msg.role, msg.content, msg.meta)
        submission = chat_box(settings, key="chat_main", disabled=not settings.has_api_key)
    if not submission or not settings.has_api_key:
        return
    text, files = (submission.text or "").strip(), list(submission.files or [])
    if not text and not files:
        return
    if for_welcome:
        welcome.empty()
        chat_box(settings, key="chat_busy", disabled=True)  # keep the input bar in place while answering
    run_turn(settings, conv, text or DEFAULT_FILE_PROMPT, files, messages, used_default=not text)


main()

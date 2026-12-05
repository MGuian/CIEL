"""Reusable Streamlit UI pieces."""
from __future__ import annotations

import re

import streamlit as st

from config.settings import Settings
from database import db
from database.db import Conversation
from src import inline_rename, services, styles


def _plain(text: str) -> str:
    """Escape markdown so chat titles render literally on buttons."""
    return re.sub(r"([\\`*_\[\]()#:~<>|])", r"\\\1", text)


def render_sidebar(conv: Conversation | None, settings: Settings) -> None:
    with st.sidebar:
        st.markdown(f'<div class="ciel-brand">{styles.ICON_SVG}<span>C.I.E.L.</span></div>', unsafe_allow_html=True)

        if st.button("New", key="new_chat", icon=":material/add:", use_container_width=True):
            st.session_state["active_id"] = None
            st.rerun()

        conversations = db.list_conversations()
        if conversations:
            st.markdown('<div class="ciel-section">Chats</div>', unsafe_allow_html=True)

        for item in conversations:
            active = conv is not None and item.id == conv.id
            # One rectangle per chat: the title button and the "..." menu share a single bordered row.
            with st.container(key=f"chatrowact_{item.id}" if active else f"chatrow_{item.id}"):
                title_col, menu_col = st.columns([7, 1], gap="small", vertical_alignment="center")
                if title_col.button(
                    _plain(item.title),
                    key=f"conv_{item.id}",
                    use_container_width=True,
                ):
                    st.session_state["active_id"] = item.id
                    st.rerun()
                with menu_col.popover("⋯", help="Chat options", use_container_width=True):
                    _render_row_menu(item, settings)
        inline_rename.install()


def _render_row_menu(item: Conversation, settings: Settings) -> None:
    docs = db.list_documents(item.id, with_text=False)
    if docs:
        st.markdown("**Documents**")
        for doc in docs:
            name_col, remove_col = st.columns([4, 1], vertical_alignment="center")
            name_col.caption(doc.filename)
            if remove_col.button("✕", key=f"rmdoc_{doc.id}", help=f"Remove {doc.filename}"):
                services.remove_document(doc.id, settings)
                st.rerun()
    st.download_button(
        "Export chat (.md)",
        data=services.export_markdown(item, db.get_messages(item.id)),
        file_name=f"ciel-{item.id[:8]}.md",
        mime="text/markdown",
        use_container_width=True,
        key=f"export_{item.id}",
    )
    if st.button("Delete chat", key=f"delete_{item.id}", use_container_width=True):
        st.session_state["confirm_delete"] = item.id
        st.rerun()


def maybe_confirm_delete(settings: Settings) -> None:
    """Open the delete-confirmation dialog once if a delete was requested."""
    conv_id = st.session_state.pop("confirm_delete", None)
    conv = db.get_conversation(conv_id) if conv_id else None
    if conv is None:
        return

    @st.dialog("Delete this chat?")
    def _dialog() -> None:
        st.write(f"**{conv.title}** and its attached documents will be permanently deleted.")
        yes, no = st.columns(2)
        if yes.button("Delete", key="confirm_yes", use_container_width=True):
            services.delete_conversation(conv.id, settings)
            if st.session_state.get("active_id") == conv.id:
                st.session_state["active_id"] = None
            st.rerun()
        if no.button("Cancel", key="confirm_no", use_container_width=True):
            st.rerun()

    _dialog()


def render_welcome() -> None:
    """Start screen: just the logo and the tagline (the input box is placed under it)."""
    st.markdown(
        '<div class="ciel-hero"><h1>C.I.E.L.<span class="caret"></span></h1>'
        "<p>Companion In Everyday Logic</p></div>",
        unsafe_allow_html=True,
    )


def render_setup(settings: Settings) -> None:
    st.markdown("### Add your Gemini API key to start")
    st.markdown(
        "C.I.E.L. needs a Google Gemini API key. Create a free one at "
        "[Google AI Studio](https://aistudio.google.com/apikey), then:"
    )
    st.code(
        "# 1. In the project folder, create your private settings file\n"
        "cp .env.example .env          # Windows: copy .env.example .env\n\n"
        "# 2. Open .env and set your key\n"
        "GEMINI_API_KEY=paste_your_key_here\n\n"
        "# 3. Restart the app\n"
        "streamlit run src/app.py",
        language="bash",
    )
    st.caption("Your key stays in .env on your computer. It is ignored by Git and never shown in the app.")
    if st.button("I added the key, check again", key="recheck"):
        st.rerun()


def render_extras(meta: dict) -> None:
    for tool in meta.get("tools", []):
        with st.expander(f"Tool used: {tool['name']}"):
            st.markdown(tool["detail"])
    if meta.get("sources"):
        with st.expander(f"Sources ({len(meta['sources'])})"):
            for i, src in enumerate(meta["sources"], start=1):
                st.markdown(f"{i}. [{_plain(src['title'])}]({src['url']})")
    if meta.get("notice"):
        st.caption(f"Unverified: {meta['notice']}")


def render_message(role: str, content: str, meta: dict | None = None) -> None:
    meta = meta or {}
    with st.chat_message(role):
        if meta.get("files"):
            st.caption("Attached: " + ", ".join(meta["files"]))
        for err in meta.get("file_errors", []):
            st.warning(err)
        if meta.get("error"):
            st.error(content)
        else:
            st.markdown(content)
        render_extras(meta)

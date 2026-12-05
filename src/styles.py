"""Solid black and blue theme with a subtle grid. No gradients anywhere:
the grid is an SVG pattern of hard 1px lines."""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

:root {
  --black: #000000;
  --bg: #0b1220;
  --surface: #101b33;
  --grid: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='40'><path d='M40 0H0V40' fill='none' stroke='%232563eb' stroke-opacity='0.2' stroke-width='1'/></svg>");
  --blue: #2563eb;
  --blue-deep: #0a1f4d;
  --line: #14295c;
  --text: #e6edf7;
  --muted: #8aa0c4;
  --hover: #07122b;
}

html, body, .stApp, button, input, textarea { font-family: 'IBM Plex Sans', system-ui, sans-serif; }
.stApp {
  color: var(--text);
  background-color: var(--bg);
  background-image: var(--grid);
  background-size: 40px 40px;
  background-attachment: fixed;
}

/* Chrome we do not need */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stToolbarActions"],
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 860px; padding: 2.2rem 1rem 8rem; }

/* Sidebar */
section[data-testid="stSidebar"], [data-testid="stSidebarContent"] { background: var(--black); }
section[data-testid="stSidebar"] { border-right: 1px solid var(--line); }
[data-testid="stSidebarUserContent"] { padding-top: .85rem; }
.ciel-brand { display: flex; align-items: center; gap: .6rem; margin: 0 0 .6rem 2.9rem; height: 2.5rem; }
.ciel-brand span { font-family: 'IBM Plex Mono', monospace; font-weight: 500; font-size: 1.2rem; letter-spacing: .04em; color: var(--text); }

/* Sidebar open/close button: panel icon on the brand row, always visible */
[data-testid="stSidebarHeader"] {
  position: absolute; top: .85rem; left: .7rem; width: auto; height: auto; padding: 0; margin: 0; z-index: 5; background: transparent;
}
[data-testid="stSidebarHeader"] > *:not([data-testid="stSidebarCollapseButton"]) { display: none; }
[data-testid="stSidebarCollapseButton"] { opacity: 1 !important; visibility: visible !important; margin: 0; }
[data-testid="stSidebarCollapseButton"] button, button[data-testid="stExpandSidebarButton"] {
  width: 40px; height: 40px; padding: 0; border: none; border-radius: 8px; box-shadow: none;
  background: transparent; display: flex; align-items: center; justify-content: center; opacity: 1 !important; visibility: visible !important;
}
[data-testid="stSidebarCollapseButton"] button:hover, button[data-testid="stExpandSidebarButton"]:hover { background: var(--hover); }
[data-testid="stSidebarCollapseButton"] button > *, button[data-testid="stExpandSidebarButton"] > * { display: none; }
[data-testid="stSidebarCollapseButton"] button::after, button[data-testid="stExpandSidebarButton"]::after {
  content: ""; display: block; width: 22px; height: 22px; background-color: var(--text);
  -webkit-mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='4' width='18' height='16' rx='3'/><path d='M9.5 4v16'/></svg>") center / contain no-repeat;
          mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='4' width='18' height='16' rx='3'/><path d='M9.5 4v16'/></svg>") center / contain no-repeat;
}
[data-testid="stSidebarCollapseButton"] button:hover::after, button[data-testid="stExpandSidebarButton"]:hover::after { background-color: var(--blue); }
button[data-testid="stExpandSidebarButton"] { margin: .55rem 0 0 .65rem; }

/* Buttons */
.stButton > button, [data-testid="stPopover"] > button, .stDownloadButton > button {
  background: var(--black); color: var(--text); border: 1px solid var(--line);
  border-radius: 6px; box-shadow: none; font-weight: 500;
}
.stButton > button:hover, [data-testid="stPopover"] > button:hover, .stDownloadButton > button:hover {
  border-color: var(--blue); color: #fff; background: var(--black);
}

/* Sidebar list, in the style of a plain nav: "+ New", a "Chats" label, then rows */
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"],
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] [data-testid="stVerticalBlock"] { gap: .2rem; }
.st-key-new_chat button {
  background: transparent !important; border: none !important; box-shadow: none !important;
  justify-content: flex-start; min-height: 2.5rem; padding: 0 .65rem; font-size: 1rem; font-weight: 500; color: var(--text);
}
.st-key-new_chat button:hover { background: var(--hover) !important; color: #fff; }
.st-key-new_chat button > div { justify-content: flex-start; gap: .6rem; }
.ciel-section { display: block; padding: 2.7rem .65rem .3rem; line-height: 1.4; font-size: .85rem; font-weight: 500; color: var(--muted); }

/* Streamlit gives markdown blocks a -1rem bottom margin; cancel it for our brand and label so spacing is true */
[data-testid="stMarkdownContainer"]:has(> .ciel-brand), [data-testid="stMarkdownContainer"]:has(> .ciel-section), [data-testid="stMarkdownContainer"]:has(> .ciel-hero) { margin-bottom: 0 !important; }
[data-testid="stElementContainer"]:has(.ciel-section) { margin-bottom: .2rem; }

/* Chat rows: borderless; hover and active fill; "..." shows on hover */
[class*="st-key-chatrow"] { border: none; border-radius: 8px; background: transparent; gap: 0; }
[class*="st-key-chatrow"]:hover { background: var(--hover); }
[class*="st-key-chatrowact_"], [class*="st-key-chatrowact_"]:hover { background: var(--blue-deep); }
[class*="st-key-chatrow"] [data-testid="stHorizontalBlock"] { gap: 0; align-items: center; flex-wrap: nowrap; }
[class*="st-key-chatrow"] button {
  background: transparent !important; border: none !important; box-shadow: none !important; border-radius: 8px;
  min-height: 2.4rem;
}
[class*="st-key-conv_"] button, [class*="st-key-conv_"] button > div { justify-content: flex-start; text-align: left; }
[class*="st-key-conv_"] button { padding-left: .65rem; font-weight: 400; }
[class*="st-key-conv_"] button [data-testid="stMarkdownContainer"], [class*="st-key-conv_"] button [data-testid="stMarkdownContainer"] p { text-align: left; width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
[class*="st-key-chatrow"] [data-testid="stPopoverButton"] { padding: 0; min-width: 0; color: var(--muted); opacity: 0; }
[class*="st-key-chatrow"]:hover [data-testid="stPopoverButton"], [class*="st-key-chatrowact_"] [data-testid="stPopoverButton"],
[class*="st-key-chatrow"] [data-testid="stPopoverButton"][aria-expanded="true"] { opacity: 1; }
[class*="st-key-chatrow"] button:hover { color: #fff; }

[data-testid="stPopoverButton"] div[aria-hidden="true"] { display: none; }
[data-testid="stPopoverButton"] > div { justify-content: center; }
[data-testid="stPopoverButton"] .stMarkdownEllipsis { overflow: visible; }

/* Hidden helper for double-click rename (kept in the DOM, off screen) */
.st-key-rename_payload { position: absolute; left: -9999px; height: 0; overflow: hidden; }
[data-testid="stElementContainer"]:has(iframe) { position: absolute; height: 0; overflow: hidden; opacity: 0; pointer-events: none; }

/* Chat */
[data-testid="stChatMessage"] { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 1rem 1.1rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: var(--blue-deep); border-color: var(--blue); }
[data-testid="stChatMessageAvatarAssistant"] { background: var(--blue); color: #fff; border-radius: 6px; }
[data-testid="stChatMessageAvatarUser"] { background: var(--black); border: 1px solid var(--blue); color: var(--text); border-radius: 6px; }
[data-testid="stChatMessage"] a { color: #7fb0ff; }

[data-testid="stBottom"] { background-color: var(--bg); background-image: var(--grid); background-size: 40px 40px; background-attachment: fixed; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent; }
[data-testid="stBottomBlockContainer"] { max-width: 860px; width: 100%; margin: 0 auto; padding-left: 1rem; padding-right: 1rem; }
[data-testid="stChatInput"] { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; }
[data-testid="stChatInput"]:focus-within { border-color: var(--blue); }
[data-testid="stChatInput"] textarea { color: var(--text); }
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea { background-color: var(--surface) !important; }

/* Code, expanders, alerts */
pre, code, kbd { font-family: 'IBM Plex Mono', monospace !important; }
[data-testid="stCode"] pre, [data-testid="stCodeBlock"] pre { background: #050b1a !important; border: 1px solid var(--line); border-radius: 6px; }
:not(pre) > code { background: var(--blue-deep); color: #9ec1ff; border-radius: 4px; }
[data-testid="stExpander"] { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; }
[data-testid="stAlert"] { background: var(--black); border: 1px solid var(--line); border-radius: 6px; }
[data-testid="stPopoverBody"] { background: var(--surface); border: 1px solid var(--line); }
[data-testid="stTextInput"] input { background: var(--surface); border: 1px solid var(--line); color: var(--text); }
hr { border-color: var(--line); }
[data-testid="stWidgetLabel"] p { color: var(--muted); }

/* Welcome: logo, tagline and input box centered together */
.st-key-welcome { min-height: 62vh; justify-content: center; align-items: center; gap: 0; }
.st-key-welcome > [data-testid="stElementContainer"] { width: 100%; max-width: 720px; }
.ciel-hero { text-align: center; margin: 0 0 1.8rem; }
.ciel-hero h1 { font-family: 'IBM Plex Mono', monospace; font-weight: 500; font-size: 3.2rem; letter-spacing: .03em; margin: 0 0 .5rem; padding: 0; color: var(--text); }
.ciel-hero .caret { display: inline-block; width: .5em; height: .9em; margin-left: .15em; background: var(--blue); vertical-align: -.08em; animation: ciel-blink 1.1s steps(1) infinite; }
.ciel-hero p { color: var(--muted); margin: 0; font-size: 1.05rem; letter-spacing: .02em; }
@keyframes ciel-blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .ciel-hero .caret { animation: none; } }
"""

ICON_SVG = (
    '<svg width="28" height="28" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<rect x="7" y="7" width="14" height="14" rx="2" fill="#2563eb"/>'
    '<path d="M11 3v4M17 3v4M11 21v4M17 21v4M3 11h4M3 17h4M21 11h4M21 17h4" stroke="#2563eb" stroke-width="2" stroke-linecap="round"/>'
    '<rect x="11" y="11" width="6" height="6" fill="#000"/></svg>'
)


def inject() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

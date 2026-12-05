"""Double-click a chat in the sidebar to rename it in place.

Streamlit has no native double-click or inline-edit widget, so a tiny script is
installed once in the page. On double-click it overlays a text box on the chat
title; on Enter (or when you click away) it writes "<chat id>|<nonce>|<new name>"
into one hidden Streamlit text input, whose callback does the rename. Esc cancels.
The script only reads the chat title shown on screen and never touches the API key
or any stored data.
"""
from __future__ import annotations

import streamlit as st

from database import db

PAYLOAD_KEY = "rename_payload"

_PAGE_SCRIPT = r"""
(function () {
  if (window.__cielInlineRename) return;
  window.__cielInlineRename = true;

  function send(id, name) {
    var box = document.querySelector('.st-key-rename_payload input');
    if (!box) return;
    var setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    box.focus();
    setter.call(box, id + '|' + Date.now() + '|' + name);
    box.dispatchEvent(new Event('input', { bubbles: true }));
    box.blur();
  }

  function startEdit(btn) {
    var holder = btn.closest('[class*="st-key-conv_"]');
    var cls = Array.prototype.find.call(holder.classList, function (c) { return c.indexOf('st-key-conv_') === 0; });
    var id = cls.slice('st-key-conv_'.length);
    var label = btn.querySelector('p');
    var current = ((label && label.textContent) || '').trim();
    var r = btn.getBoundingClientRect();

    var input = document.createElement('input');
    input.type = 'text';
    input.value = current;
    input.maxLength = 80;
    input.setAttribute('aria-label', 'Rename chat');
    input.className = 'ciel-inline-rename';
    input.style.cssText = 'position:fixed;z-index:999999;box-sizing:border-box;' +
      'left:' + r.left + 'px;top:' + r.top + 'px;width:' + r.width + 'px;height:' + r.height + 'px;' +
      'padding:0 .75rem;background:#000;color:#e6edf7;border:1px solid #2563eb;border-radius:6px;' +
      'font:inherit;font-size:14px;outline:none;';
    document.body.appendChild(input);
    input.focus();
    input.select();

    var done = false;
    function finish(commit) {
      if (done) return;
      done = true;
      var value = input.value.trim();
      input.remove();
      if (commit && value && value !== current) send(id, value);
    }
    input.addEventListener('keydown', function (ev) {
      ev.stopPropagation();
      if (ev.key === 'Enter') { ev.preventDefault(); finish(true); }
      else if (ev.key === 'Escape') { ev.preventDefault(); finish(false); }
    });
    input.addEventListener('blur', function () { finish(true); });
  }

  document.addEventListener('dblclick', function (e) {
    var btn = e.target.closest && e.target.closest('[class*="st-key-conv_"] button');
    if (btn) { e.preventDefault(); startEdit(btn); }
  });
})();
"""

# The iframe below only plants the script in the main page (once), so it keeps
# working after the iframe itself is re-rendered.
_LOADER = (
    "<script>(function(){var d=window.parent.document;"
    "if(d.getElementById('ciel-inline-rename'))return;"
    "var s=d.createElement('script');s.id='ciel-inline-rename';"
    "s.textContent=" + repr(_PAGE_SCRIPT).replace("</", "<\\/") + ";"
    "d.head.appendChild(s);})();</script>"
)


def _apply_payload() -> None:
    raw = st.session_state.get(PAYLOAD_KEY, "")
    parts = raw.split("|", 2)
    if len(parts) != 3:
        return
    conv_id, _nonce, name = parts
    name = name.strip()[:80]
    if name and db.get_conversation(conv_id):
        db.rename_conversation(conv_id, name)


def install() -> None:
    """Add the hidden payload input and plant the double-click script."""
    st.text_input(
        "rename payload",
        key=PAYLOAD_KEY,
        label_visibility="collapsed",
        on_change=_apply_payload,
    )
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(_LOADER, height=1)
    else:  # older Streamlit (>= 1.45)
        import streamlit.components.v1 as components

        components.html(_LOADER, height=0)

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agents import CielAgent
from config.settings import get_settings
from database import db


def _env(tmp, key="test-key"):
    return mock.patch.dict(os.environ, {"GEMINI_API_KEY": key, "CIEL_DB_PATH": str(Path(tmp) / "t.db"), "CIEL_UPLOADS_DIR": str(Path(tmp) / "up")})


def test_database_cycle():
    with tempfile.TemporaryDirectory() as tmp, _env(tmp):
        db.init_db()
        conv = db.create_conversation("Hello")
        db.add_message(conv.id, "user", "hi", {"files": ["a.pdf"]})
        db.add_document(conv.id, "a.pdf", "x", "text", 2)
        assert db.get_messages(conv.id)[0].meta == {"files": ["a.pdf"]}
        db.delete_conversation(conv.id)
        assert db.list_conversations() == [] and db.list_documents(conv.id) == []


def test_agent_streams_with_fake_gemini():
    chunk = SimpleNamespace(text="A latch is level-sensitive.", candidates=[])
    fake_client = mock.Mock()
    fake_client.models.generate_content_stream.return_value = [chunk]
    with tempfile.TemporaryDirectory() as tmp, _env(tmp), mock.patch("agents.ciel_agent.genai.Client", return_value=fake_client):
        agent = CielAgent(get_settings())
        kinds = [e.kind for e in agent.stream_reply("What is a latch? Make a quiz too", [], [])]
        assert "tool" in kinds and "text" in kinds and kinds[-1] == "final" and "notice" not in kinds
        blocked = list(agent.stream_reply("this is shit", [], []))
        assert blocked[0].kind == "blocked"
        fake_client.models.generate_content_stream.side_effect = ConnectionError("down")
        err = list(agent.stream_reply("hello", [], []))
        assert err[-1].kind == "error" and "internet" in err[-1].data


def test_missing_key_is_graceful():
    with tempfile.TemporaryDirectory() as tmp, _env(tmp, key=""):
        events = list(CielAgent(get_settings()).stream_reply("hello", [], []))
        assert events[0].kind == "error" and ".env" in events[0].data


def test_streamlit_renders_without_key():
    from streamlit.testing.v1 import AppTest

    with tempfile.TemporaryDirectory() as tmp, _env(tmp, key=""):
        at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "src" / "app.py"), default_timeout=30).run()
        assert not at.exception
        assert any("Gemini API key" in m.value for m in at.markdown)


def test_streamlit_chat_turn_creates_conversation():
    from streamlit.testing.v1 import AppTest

    chunk = SimpleNamespace(text="Combinational logic has no memory.", candidates=[])
    fake_client = mock.Mock()
    fake_client.models.generate_content_stream.return_value = [chunk]
    with tempfile.TemporaryDirectory() as tmp, _env(tmp), mock.patch("agents.ciel_agent.genai.Client", return_value=fake_client):
        at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "src" / "app.py"), default_timeout=30).run()
        assert not at.exception
        at.chat_input[0].set_value("Explain combinational logic").run()
        assert not at.exception
        assert db.list_conversations() and len(db.get_messages(db.list_conversations()[0].id)) == 2
        assert any("no memory" in m.value for m in at.markdown)


def test_quota_error_on_search_grounding_falls_back_to_plain_answer():
    class QuotaError(Exception):
        code = 429

    ok_chunk = SimpleNamespace(text="Answer without search.", candidates=[])
    fake_client = mock.Mock()
    fake_client.models.generate_content_stream.side_effect = [QuotaError("RESOURCE_EXHAUSTED search quota"), [ok_chunk]]
    with tempfile.TemporaryDirectory() as tmp, _env(tmp), mock.patch("agents.ciel_agent.genai.Client", return_value=fake_client):
        events = list(CielAgent(get_settings()).stream_reply("hello", [], []))
        assert [e.kind for e in events][-1] == "final" and "Answer without search." in events[-1].data
        first_cfg = fake_client.models.generate_content_stream.call_args_list[0].kwargs["config"]
        second_cfg = fake_client.models.generate_content_stream.call_args_list[1].kwargs["config"]
        assert first_cfg.tools and not second_cfg.tools


def test_quota_error_message_has_details_and_hides_key():
    from agents.ciel_agent import friendly_error

    class QuotaError(Exception):
        code = 429

    msg = friendly_error(QuotaError("limit: 0, model: x, key=SECRETKEY123"), api_key="SECRETKEY123")
    assert "limit: 0" in msg and "SECRETKEY123" not in msg and "CIEL_USE_SEARCH_GROUNDING" in msg

"""Run Streamlit against the test API without credentials from the workstation."""

from urllib.parse import urlparse

import pytest
import requests
from streamlit.testing.v1 import AppTest

from app.config import ROOT


@pytest.mark.parametrize("role", ["user", "admin"])
def test_portal(client, passwords, monkeypatch, role):
    def request(_session, method, url, **kwargs):
        kwargs.pop("timeout")
        kwargs.pop("allow_redirects")
        return client.request(method, urlparse(url).path, **kwargs)

    monkeypatch.setattr(requests.Session, "request", request)
    ui = AppTest.from_file(
        str(ROOT / "app/frontend/streamlit_app.py"), default_timeout=30
    ).run()
    assert len(ui.text_input) == 2
    ui.text_input[0].set_value(role)
    ui.text_input[1].set_value(passwords[role])
    ui.button[0].click().run()
    assert not ui.exception and ui.chat_input
    assert ("Importer" in ui.sidebar.radio[0].options) == (role == "admin")
    ui.button(key="sample-school").click().run()
    assert ui.expander and ui.session_state["history"]
    ui.sidebar.radio[0].set_value("Bibliothèque").run()
    ui.text_input(key="search").set_value("bibliotheque").run()
    assert not ui.exception and not ui.info
    assert bool(ui.selectbox) == (role == "admin")
    if role == "admin":
        ui.selectbox[0].set_value("Confidentiel").run()
        assert ui.info
        ui.sidebar.radio[0].set_value("Importer").run()
        assert ui.file_uploader and ui.radio[0].value.startswith("Confidentiel")
    ui.sidebar.button[0].click().run()
    assert not ui.session_state["history"] and ui.chat_input
    ui.sidebar.button[-1].click().run()
    assert (
        "token" not in ui.session_state and len(ui.text_input) == 2 and not ui.exception
    )

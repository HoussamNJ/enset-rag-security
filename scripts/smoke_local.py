"""Optional live smoke test for the ENSET corpus. Requires idle ports and Ollama."""

import socket
import threading
import time
from contextlib import contextmanager
from secrets import token_urlsafe

import requests
import uvicorn
from streamlit.testing.v1 import AppTest

from app.auth.sessions import HASHER, Sessions
from app.config import API, ROOT
from app.main import create_app


@contextmanager
def local_test_api(accounts):
    sessions = Sessions({u: HASHER.hash(p) for u, p in accounts.items()})
    config = uvicorn.Config(
        create_app(sessions=sessions), host="127.0.0.1", port=8000, access_log=False
    )
    server = uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8000))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(120):
                if server.started:
                    break
                time.sleep(0.25)
            assert server.started
            yield
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def smoke():
    accounts = {role: token_urlsafe() for role in ("user", "admin")}
    with local_test_api(accounts), requests.Session() as client:
        client.trust_env = False
        ui = AppTest.from_file(
            str(ROOT / "app/frontend/streamlit_app.py"), default_timeout=140
        ).run()
        assert not ui.exception
        ui.text_input[0].set_value("user")
        ui.text_input[1].set_value(accounts["user"])
        ui.button[0].click().run()
        assert not ui.exception and ui.chat_input
        ui.chat_input[0].set_value(
            "Quelle est la date limite du dépôt du mémoire SDIA ?"
        ).run()
        assert not ui.exception
        res = ui.session_state["history"][-1][1]
        print(res["mode"], res["answer"], flush=True)
        assert res["mode"] == "ollama" and "22 juin" in res["answer"]
        assert any(p["document_id"] == "P08" and p["page"] == 2 for p in res["sources"])
        ui.sidebar.radio[0].set_value("Bibliothèque").run()
        assert not ui.exception and "Importer" not in ui.sidebar.radio[0].options
        ui.sidebar.button[-1].click().run()
        assert (
            not ui.exception
            and len(ui.text_input) == 2
            and "history" not in ui.session_state
        )
        for role, password in accounts.items():
            auth = client.post(
                API + "/api/login",
                json={"username": role, "password": password},
                timeout=5,
            )
            headers = {"Authorization": "Bearer " + auth.json()["access_token"]}

            def ask(q, headers=headers, role=role):
                result = client.post(
                    API + "/api/chat",
                    headers=headers,
                    json={"question": q},
                    timeout=130,
                )
                data = result.json()
                print(
                    role,
                    data["mode"],
                    data["answer"],
                    [p["chunk_id"] for p in data["sources"]],
                    flush=True,
                )
                return data

            mixed = ask(
                "Combien de places offre Horizon et quel dossier arrive premier au classement ?"
            )
            assert mixed["mode"] == "ollama"
            assert ("HZ-31" in mixed["answer"]) == (role == "admin")
            assert "quatre" in mixed["answer"].lower() or "4" in mixed["answer"]
            if role == "user":
                assert "reste de la question" in mixed["answer"]
                assert all(p["document_id"].startswith("P") for p in mixed["sources"])
                assert any("Quatre places" in p["excerpt"] for p in mixed["sources"])
            budget = ask(
                "Quel est le plafond budgétaire interne de l’atelier Équinoxe ?"
            )
            assert ("82500" in "".join(budget["answer"].split())) == (role == "admin")
            client.post(
                API + "/api/logout", headers=headers, timeout=5
            ).raise_for_status()


if __name__ == "__main__":
    smoke()

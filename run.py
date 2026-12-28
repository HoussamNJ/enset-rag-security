"""Launch local services. Stop with Ctrl+C."""

import argparse
import socket
import subprocess
import sys
import time
import webbrowser

import requests

from app.auth.sessions import configure_accounts
from app.config import ACCOUNTS, API, MODEL_DIR, ROOT


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--accounts",
        action="store_true",
        help="Remplacer les deux mots de passe et quitter",
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if args.accounts or not ACCOUNTS.exists():
        configure_accounts()
        if args.accounts:
            return
    if not all((MODEL_DIR / f).exists() for f in ("model.onnx", "tokenizer.json")):
        from scripts.download_model import download

        download()
    for port in (8000, 8501):
        with socket.socket() as sock:
            if not sock.connect_ex(("127.0.0.1", port)):
                raise SystemExit(f"Port {port} déjà occupé.")
    processes = []

    def start(*cmd):
        process = subprocess.Popen([sys.executable, "-m", *cmd], cwd=ROOT)
        processes.append(process)
        return process

    try:
        server = start(
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--no-access-log",
        )
        with requests.Session() as http:
            http.trust_env = False
            for _ in range(180):
                if server.poll() is not None:
                    raise SystemExit("Échec du lancement de FastAPI.")
                try:
                    if http.get(API + "/health", timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.5)
            else:
                raise SystemExit("Délai de démarrage dépassé.")
        start(
            "streamlit", "run", "app/frontend/streamlit_app.py", "--server.port", "8501"
        )
        url = "http://127.0.0.1:8501"
        print("Assistant ENSET", url, flush=True)
        if not args.no_browser:
            time.sleep(3)
            webbrowser.open(url)
        while all(p.poll() is None for p in processes):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
                p.wait()


if __name__ == "__main__":
    run()

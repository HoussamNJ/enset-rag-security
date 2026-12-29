"""ENSET portal. Only the API decides which documents a session can access."""

import unicodedata
from html import escape
from pathlib import Path

import requests
import streamlit as st

API = "http://127.0.0.1:8000/api/"
HERE = Path(__file__).parent
LOGO = '<img class="school-logo" src="app/static/enset.png" alt="Université Hassan II de Casablanca — ENSET Mohammedia">'
SAMPLES = (
    ("Scolarité", "school", "Quelle est la date limite du dépôt du mémoire SDIA ?"),
    (
        "Bibliothèque",
        "local_library",
        "Combien de livres peut-on emprunter et pour quelle durée initiale ?",
    ),
    ("Mobilité", "public", "Quelle est la date de clôture des candidatures Horizon ?"),
)
state = st.session_state


def clear():
    state.clear()
    st.rerun()


def api(path, method="GET", **kwargs):
    headers = {"Authorization": "Bearer " + state.token} if "token" in state else {}
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.request(
                method,
                API + path,
                headers=headers,
                timeout=(4, 135),
                allow_redirects=False,
                **kwargs,
            )
        if response.status_code == 401 and path != "login":
            clear()
        if response.status_code >= 400:
            st.error(response.json().get("detail", "La requête a échoué."))
            return None
        return response.json() if response.content else True
    except (requests.RequestException, ValueError):
        st.error("Service indisponible. Vérifiez le serveur local et réessayez.")
        return None


def login():
    with st.container(key="portal", gap=None):
        left, right = st.columns([1.06, 1], gap=None, vertical_alignment="center")
        with left:
            st.html("""
            <section class="campus">
              <div class="eyebrow">ENSET &nbsp; / &nbsp; MOHAMMEDIA</div>
              <h1>Assistant<br>documentaire</h1>
              <p>Explorez les formations et les services du campus. Retrouvez les sources de chaque réponse.</p>
            </section>
            """)
        with right, st.container(key="signin", gap="small"):
            st.html(f"""{LOGO}
                <div class="signin-title">Connexion</div>
                <div class="muted">Accédez à votre espace documentaire.</div>""")
            with st.form("login", border=False):
                username = st.text_input(
                    "Identifiant",
                    placeholder="Votre identifiant",
                    autocomplete="username",
                    icon=":material/person_outline:",
                )
                password = st.text_input(
                    "Mot de passe",
                    type="password",
                    placeholder="Votre mot de passe",
                    autocomplete="current-password",
                    icon=":material/lock_outline:",
                )
                submit = st.form_submit_button(
                    "Se connecter",
                    type="primary",
                    width="stretch",
                    icon=":material/arrow_forward:",
                    icon_position="right",
                )
                if submit:
                    if not username.strip() or not password:
                        st.error("Renseignez votre identifiant et votre mot de passe.")
                    else:
                        auth = api(
                            "login",
                            "POST",
                            json={"username": username.strip(), "password": password},
                        )
                        if auth:
                            state.token = auth["access_token"]
                            state.history = []
                            st.rerun()
            st.html(
                '<div class="notice">Simulation pédagogique · Accès réservé au projet</div>'
            )


def reset_chat():
    state.history = []
    state.section = "Assistant"


def navigation(me, docs):
    admin = me["role"] == "admin"
    label = "Administrateur" if admin else "Utilisateur"
    public = sum(d["access_level"] == "public" for d in docs)
    levels = f"{public} publics"
    if admin:
        levels += f" · {len(docs) - public} confidentiels"
    with st.sidebar:
        st.html(f'<div class="side-brand">{LOGO}</div>')
        st.button(
            "Nouvelle conversation",
            icon=":material/add:",
            width="stretch",
            type="primary",
            on_click=reset_chat,
        )
        st.html('<div class="side-label">ESPACE DOCUMENTAIRE</div>')
        view = st.radio(
            "Navigation",
            ["Assistant", "Bibliothèque"] + (["Importer"] if admin else []),
            label_visibility="collapsed",
            key="section",
        )
        st.html(f"""<div class="inventory"><strong>{len(docs)} documents</strong>
          <div>{levels}</div></div>""")
        with st.container(key="account", gap="small"):
            st.html(f"""<div class="identity"><span>{label[0]}</span>
              <div><b>{label}</b><small>{escape(me["model"] or "Mode extraits")}</small></div></div>""")
            if st.button("Déconnexion", icon=":material/logout:", width="stretch"):
                api("logout", "POST")
                clear()
            st.caption("Simulation pédagogique · Accès local")
    return view


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(c)
    )


def page_header(title, description):
    st.html(
        f'<div class="page-intro"><div class="eyebrow">ENSET MOHAMMEDIA</div>'
        f'<h1>{title}</h1><div class="muted">{description}</div></div>'
    )


def library(docs, admin):
    page_header(
        "Bibliothèque", "Consultez les références disponibles pour votre profil."
    )
    search, filters = (
        st.columns([2.5, 1], vertical_alignment="bottom") if admin else (st, None)
    )
    term = search.text_input(
        "Rechercher",
        placeholder="Titre, nom de fichier ou référence…",
        icon=":material/search:",
        label_visibility="collapsed",
        key="search",
    )
    level = (
        filters.selectbox(
            "Accès",
            ["Tous les accès", "Public", "Confidentiel"],
            label_visibility="collapsed",
        )
        if filters
        else "Tous les accès"
    )
    cards = []
    words = normalized(term).split()
    for doc in docs:
        private = doc["access_level"] == "confidential"
        tag = "Confidentiel" if private else "Public"
        index = normalized(
            " ".join(doc[k] for k in ("title", "filename", "document_id"))
        )
        if level not in (tag, "Tous les accès") or not all(w in index for w in words):
            continue
        count = doc["pages"]
        cards.append(f"""<article class="document">
            <div class="pdf-symbol">PDF</div>
            <div class="doc-title"><b>{escape(doc["title"])}</b>
            <small>{escape(doc["filename"])} &nbsp;·&nbsp; {count} page{"s" if count > 1 else ""}</small></div>
            <span class="tag {"restricted" if private else ""}">{tag}</span></article>""")
    if not cards:
        st.info("Aucun document trouvé. Essayez un autre titre ou un autre filtre.")
    else:
        st.html(
            f'<div class="total">{len(cards)} résultat{"s" if len(cards) > 1 else ""}</div>'
            f'<div class="catalog">{"".join(cards)}</div>'
        )


def upload():
    page_header(
        "Importer un document",
        "Ajoutez un PDF au fonds documentaire et choisissez qui pourra le consulter.",
    )
    if state.pop("imported", False):
        st.success("Document indexé. Il est disponible dans la bibliothèque.")
    with st.form("upload", clear_on_submit=True):
        file = st.file_uploader(
            "Document PDF",
            type="pdf",
            help="Texte sélectionnable, 8 Mo et 80 pages maximum.",
        )
        st.caption("8 Mo maximum · 80 pages maximum · Données fictives uniquement")
        access = st.radio(
            "Niveau d’accès",
            ["Confidentiel · administrateur uniquement", "Public · tous les comptes"],
        )
        st.caption("Le niveau d’accès est fixé lors de l’import.")
        if st.form_submit_button(
            "Indexer le document", type="primary", icon=":material/upload_file:"
        ):
            if not file:
                st.warning("Sélectionnez un fichier PDF.")
                return
            level = "public" if access.startswith("Public") else "confidential"
            with st.spinner("Indexation du PDF…"):
                new = api(
                    "documents",
                    "POST",
                    data={"access_level": level},
                    files={"file": (file.name, file.getvalue(), "application/pdf")},
                )
            if new:
                state.imported = True
                st.rerun()


def exchange(question, result):
    st.html(f'<div class="question">{escape(question)}</div>')
    with st.chat_message("assistant", avatar=":material/auto_stories:"):
        st.html('<div class="author">Assistant ENSET</div>')
        if result["mode"] == "rejected":
            st.caption("Réponse écartée lors de la vérification")
        elif result["mode"] in ("fallback", "extractive"):
            st.caption(
                "Extrait direct · Génération indisponible"
                if result["mode"] == "fallback"
                else "Extrait direct"
            )
        st.text(result["answer"])
        if result["sources"]:
            st.html('<div class="source-label">SOURCES</div>')
        for source in result["sources"]:
            with st.expander(
                f"{source['document_id'][:10]}  ·  {source['title']}  ·  p. {source['page']}",
                icon=":material/description:",
            ):
                st.text(source["excerpt"])
                st.text(source["filename"])


def chat():
    prompt = st.chat_input("Posez une question sur l’ENSET…", max_chars=1200)
    if not state.history and not prompt:
        st.html("""<section class="banner"><div class="eyebrow">ENSET MOHAMMEDIA</div>
          <h1>Assistant documentaire</h1>
          <p>Que souhaitez-vous savoir sur le campus ?</p></section>
          <h2 class="suggestions">Questions suggérées</h2>""")
        with st.container(key="suggestions"):
            for col, (label, icon, question) in zip(
                st.columns(3, gap="small"), SAMPLES, strict=True
            ):
                if col.button(
                    f"**{label}**  \n{question}",
                    key="sample-" + icon,
                    icon=f":material/{icon}:",
                    width="stretch",
                    wrap=True,
                ):
                    prompt = question
        st.caption(
            "Simulation pédagogique · Les réponses s’appuient sur les documents accessibles à votre profil."
        )
    else:
        st.html(
            '<div class="thread-title">Assistant documentaire <span>ENSET Mohammedia</span></div>'
        )
    for question, result in state.history:
        exchange(question, result)
    if prompt and prompt.strip():
        st.html(f'<div class="question">{escape(prompt)}</div>')
        with st.spinner("Recherche dans vos documents…"):
            result = api("chat", "POST", json={"question": prompt})
        if result:
            state.history = (state.history + [(prompt, result)])[-30:]
            st.rerun()


def main():
    st.set_page_config(
        page_title="ENSET · Assistant documentaire",
        page_icon=str(HERE / "static/enset.png"),
        layout="wide",
    )
    st.html(HERE / "style.css")
    if "token" not in state:
        login()
        return
    me = api("me")
    if not me:
        return
    docs = api("documents")
    if docs is None:
        return
    view = navigation(me, docs)
    if view == "Bibliothèque":
        library(docs, me["role"] == "admin")
    elif view == "Importer" and me["role"] == "admin":
        upload()
    else:
        chat()


if __name__ == "__main__":
    main()

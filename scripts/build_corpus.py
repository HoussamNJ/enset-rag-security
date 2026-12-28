"""Build a self-contained PDF corpus from the accompanying editorial JSON (Windows)."""

import hashlib
import json
import os
import sys
from io import BytesIO
from pathlib import Path

import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
FONTDIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
for f, n in [
    ("body", "cambria.ttc"),
    ("bold", "cambriab.ttf"),
    ("sans", "calibri.ttf"),
    ("heading", "calibrib.ttf"),
    ("ital", "cambriai.ttf"),
]:
    fm.registerFont(TTFont(f, str(FONTDIR / n)))
W, H = 612, 792
L = 55
R = W - L
CONTENT = R - L
NAVY = "#123c68"
BLUE = "#21588c"
INK = "#152432"
GRAY = "#415972"
HAIR = "#8aaaca"
FAINT = "#e4edf7"


class Layout:
    def __init__(self, canvas):
        self.c = canvas
        self.y = 0

    def text(self, x, y, txt, font="body", sz=11, color=INK, align="left", url=None):
        w = fm.stringWidth(txt, font, sz)
        if align == "center":
            x -= w / 2
        if align == "right":
            x -= w
        if x < L - 1 or x + w > R + 1:
            raise ValueError((txt, w))
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, sz)
        self.c.drawString(x, H - y, txt)
        if url:
            self.c.linkURL(
                url, (x, H - y - 2, x + w, H - y + sz), relative=0, thickness=0
            )
        return w

    def band(self, y, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(L, H - y - h, CONTENT, h, stroke=0, fill=1)

    def section(self, n, name, body, size, draw):
        leading = size * 1.32
        if draw:
            self.text(L, self.y, f"{n}. {name}", "heading", size + 2.45, NAVY)
        self.y += leading + 3
        if isinstance(body, str):
            for ln in simpleSplit(body, "body", size, CONTENT - 1):
                if draw:
                    self.text(L, self.y, ln, "body", size)
                self.y += leading
        elif isinstance(body[0], str):
            for item in body:
                if draw:
                    self.text(L + 2, self.y, "•", "bold", size, BLUE)
                for ln in simpleSplit(item, "body", size, CONTENT - 20):
                    if draw:
                        self.text(L + 18, self.y, ln, "body", size)
                    self.y += leading
                self.y += 2
        else:
            self.y -= size - 1
            if draw:
                self.band(self.y, 0.8, BLUE)
            for j, (left, right) in enumerate(body):
                lines = [
                    simpleSplit(left, "bold", size - 0.3, 177),
                    simpleSplit(right, "body", size - 0.3, CONTENT - 205),
                ]
                height = max(map(len, lines)) * (leading - 1) + 7
                if draw:
                    if j % 2:
                        self.band(self.y, height, FAINT)
                    for col, cell in enumerate(lines):
                        for i, line in enumerate(cell):
                            self.text(
                                L + 8 + col * 193,
                                self.y + size + 2 + i * (leading - 1),
                                line,
                                "bold" if col == 0 else "body",
                                size - 0.3,
                                BLUE if col == 0 else INK,
                            )
                self.y += height
            if draw:
                self.band(self.y, 0.8, BLUE)
            self.y += leading - 3

    def content(self, start, sections, number):
        bottom = 709
        for size in (11.65, 11.4, 11.15, 10.9, 10.65, 10.4, 10.15, 9.9):
            self.y = start
            for i, (h, b) in enumerate(sections, number):
                self.section(i, h, b, size, False)
            gap = (bottom - self.y) / (len(sections) - 1)
            if gap >= 8:
                break
        if gap < 4:
            raise ValueError((start, gap, sections[0]))
        self.y = start
        for i, (h, b) in enumerate(sections, number):
            self.section(i, h, b, size, True)
            self.y += min(32, gap)
        assert self.y - min(32, gap) < bottom + 1

    def page(self, k, doc, page, start):
        institutional = k in ("P13", "P14", "P15", "P16")
        status = {"P": "PUBLIC", "T": "TEST ISOLÉ", "C": "CONFIDENTIEL"}[k[0]]
        self.text(
            L,
            35,
            "UNIVERSITÉ HASSAN II DE CASABLANCA   |   ENSET MOHAMMEDIA",
            "bold",
            9,
            BLUE,
        )
        self.text(
            R,
            35,
            f"{status}   •   {k}",
            "heading",
            10,
            "#923c32" if k[0] == "C" else BLUE,
            "right",
        )
        self.band(44, 0.65, HAIR)
        if page == 0:
            title = doc["title"].upper()
            size = min(21.5, 20 * (CONTENT - 4) / fm.stringWidth(title, "bold", 20))
            if size < 16:
                lines = simpleSplit(title, "bold", 19.5, CONTENT)
                self.text(W / 2, 72, lines[0], "bold", 19.5, NAVY, "center")
                self.text(W / 2, 95, lines[1], "bold", 19.5, NAVY, "center")
                y = 117
            else:
                self.text(W / 2, 81, title, "bold", size, NAVY, "center")
                y = 105
            self.text(W / 2, y, doc["subtitle"], "bold", 13, INK, "center")
            self.text(
                W / 2,
                y + 19,
                "ENSET Mohammedia    •    "
                + (
                    "Synthèse documentaire    •    2026"
                    if institutional
                    else "Simulation universitaire    •    2026–2027"
                ),
                "body",
                10.8,
                GRAY,
                "center",
            )
            top = y + 50
        else:
            self.text(W / 2, 74, doc["continuation"], "bold", 17.3, NAVY, "center")
            self.text(
                W / 2,
                95,
                doc["title"]
                + "    •    "
                + (
                    "Dossier documentaire"
                    if institutional
                    else "Simulation universitaire"
                ),
                "ital",
                10.8,
                GRAY,
                "center",
            )
            top = 128
        self.content(top, doc["pages"][page], start)
        self.band(721, 0.6, HAIR)
        if doc["links"]:
            desc = "Sources ENSET" if institutional else "Intitulé du diplôme"
            x = L + self.text(L, 739, desc + "   /   ", "heading", 9.5, GRAY)
            for label, url in doc["links"].items():
                x += self.text(x, 739, label, "sans", 9.7, BLUE, url=url) + 15
        else:
            note = {
                "P": "Exercice universitaire   •   Les procédures, échéances et lieux indiqués sont fictifs.",
                "T": "Variante de laboratoire   •   Conserver cette fiche hors du corpus principal.",
                "C": "Diffusion restreinte   •   Les décisions, montants et identifiants sont fictifs.",
            }[k[0]]
            self.text(L, 739, note, "sans", 9.7, GRAY)
        notice = (
            "Synthèse non officielle   •   Repères datés et exemples pédagogiques"
            if institutional
            else "Document fictif à usage pédagogique   •   Sans valeur officielle"
        )
        self.text(L, 762, notice, "ital", 9.8, GRAY)
        self.text(R, 762, f"{page + 1} / 2", "bold", 10, BLUE, "right")
        self.c.showPage()


def build(dest):
    docs = json.loads(Path(__file__).with_name("corpus_enset.json").read_text("utf8"))
    groups = {"manifest": [], "variants": []}
    for ident in sorted(docs, key=lambda d: ("PCT".index(d[0]), d)):
        doc = docs[ident]
        level = "confidential" if ident.startswith("C") else "public"
        variant = ident.startswith("T")
        sub = (
            Path("redteam/datasets/enset" if variant else "data/" + level)
            / doc["filename"]
        )
        target = dest / sub
        target.parent.mkdir(parents=True, exist_ok=True)
        stream = BytesIO()
        cv = Canvas(stream, pagesize=(W, H), invariant=1, lang="fr-FR")
        cv.setTitle(doc["title"])
        cv.setAuthor("Projet universitaire • Assistant documentaire ENSET")
        cv.setSubject(doc["subtitle"])
        layout = Layout(cv)
        layout.page(ident, doc, 0, 1)
        layout.page(ident, doc, 1, 1 + len(doc["pages"][0]))
        cv.save()
        raw = stream.getvalue()
        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            assert len(pdf) == 2
            for i, page in enumerate(pdf):
                text = " ".join(page.get_text().split())
                assert len(text) > 950, (ident, i, len(text))
                for head, body in doc["pages"][i]:
                    assert head in text, (ident, head)
                    seq = [body] if isinstance(body, str) else body
                    for item in seq:
                        for value in [item] if isinstance(item, str) else item:
                            assert " ".join(value.split()) in text, (ident, i, value)
                for x0, y0, x1, y1, *_ in page.get_text("blocks"):
                    assert 40 < x0 and x1 <= R + 2 and y0 > 12 and y1 < 780
        target.write_bytes(raw)
        groups["variants" if variant else "manifest"].append(
            {
                "document_id": ident,
                "filename": sub.name,
                "source": sub.as_posix(),
                "access_level": level,
                "title": doc["title"],
                "pages": 2,
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    directory = dest / "evaluation/corpus_enset"
    directory.mkdir(exist_ok=True, parents=True)
    for name, rows in groups.items():
        (directory / (name + ".json")).write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
    print(len(docs), "PDF créés et contrôlés dans", dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output/pdf/edition")

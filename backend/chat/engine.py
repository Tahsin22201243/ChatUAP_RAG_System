"""ChatUap answer engine.

Same idea as the notebook (retrieve the closest question, answer from ground truth),
but simplified so it runs anywhere with no model download:

  1. Every question variant (English / Bengali / Banglish) is indexed with
     character n-gram TF-IDF. Char n-grams handle spelling variation in Banglish
     (e.g. "kivabe" / "kibhabe") and work for Bengali script without a tokenizer.
  2. The user's question is matched to the closest indexed question.
  3. Guards: if the question names a course code (e.g. CSE301) or a department
     (CSE / Pharmacy) that differs from the matched entry, the entry is rejected,
     so CSE301 never answers for CSE302 and Pharmacy never gets the CSE answer.
  4. If the best similarity is below MIN_SCORE -> "data not found".
  5. Otherwise the stored Expected Answer (Ground Truth) is returned as-is.

Optional: set CHATUAP_RETRIEVER=bge to use BAAI/bge-m3 embeddings instead (the
retriever used in the notebook). It needs `sentence-transformers` and downloads
~2GB on first use.
"""
import json
import os
import re
import threading

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .kb import KB_PATH

MIN_SCORE = float(os.environ.get("CHATUAP_MIN_SCORE", "0.50"))
NOT_FOUND_MESSAGE = (
    "Sorry, data not found. I can only answer questions that are in the UAP "
    "dataset. You can check this official UAP page instead:"
)

FACULTY_LINK = {
    "label": "UAP CSE Faculty page",
    "url": "https://cse.uap-bd.edu/people/faculty/",
}
GENERAL_LINK = {"label": "UAP official website", "url": "https://www.uap-bd.edu/"}

# Questions about people (teachers, professors, head of department...) -> faculty page.
# Latin-script words need word boundaries; Bengali words are matched as substrings
# because Bengali vowel signs break regex \b.
_FACULTY_LATIN = re.compile(
    r"\b(faculty|faculties|teacher|teachers|professor|professors|prof|lecturer|"
    r"lecturers|instructor|instructors|sir|madam|mam|maam|dr|chairman|hod|"
    r"head of (the )?(cse )?(department|dept)|department head|dept head|"
    r"shikkhok|shikshok|shikhok|oddhapok|adhyapok|"
    r"who teaches|taught by|course teacher|course instructor)\b",
    re.IGNORECASE,
)
_FACULTY_BENGALI = (
    "শিক্ষক", "শিক্ষিকা", "স্যার", "ম্যাম", "ম্যাডাম", "অধ্যাপক", "প্রফেসর",
    "প্রভাষক", "ফ্যাকাল্টি", "বিভাগীয় প্রধান", "বিভাগের প্রধান",
)


def suggest_links(question: str) -> list:
    """Pick the best official link for a question that has no answer in the data."""
    q = str(question)
    if _FACULTY_LATIN.search(q) or any(w in q for w in _FACULTY_BENGALI):
        return [FACULTY_LINK]
    return [GENERAL_LINK]

_CODE_RE = re.compile(r"\b([a-z]{2,4})\s?-?(\d{3})\b")
_CLEAN_RE = re.compile(r"[^\w\s\u0980-\u09FF]", re.UNICODE)


def normalize(text: str) -> str:
    text = str(text).lower()
    text = _CLEAN_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def course_codes(text: str) -> set:
    return {a + b for a, b in _CODE_RE.findall(str(text).lower())}


# Departments that appear in the dataset. "How many credits to graduate from
# Pharmacy?" must not be answered with the CSE entry (and vice versa).
_DEPT_RE = re.compile(r"\b(cse|pharmacy|pharm)\b|(ফার্মেসি)")


def departments(text: str) -> set:
    found = set()
    for a, b in _DEPT_RE.findall(str(text).lower()):
        name = a or b
        found.add("pharmacy" if name in ("pharm", "ফার্মেসি") else name)
    return found


class Engine:
    def __init__(self, kb_path=KB_PATH):
        with open(kb_path, encoding="utf-8") as f:
            self.entries = json.load(f)

        # One index row per question variant; each points back to its entry.
        self.texts, self.owner, self.lang = [], [], []
        for i, e in enumerate(self.entries):
            joined = " ".join([e["en"], e["bn"], e["bl"]])
            e["_codes"] = course_codes(joined)
            e["_depts"] = departments(joined)
            for lang in ("en", "bn", "bl"):
                # skip empty cells and junk cells with no letters (e.g. "25")
                if e[lang] and re.search(r"[^\W\d_]", e[lang]):
                    self.texts.append(normalize(e[lang]))
                    self.owner.append(i)
                    self.lang.append(lang)
        self.owner = np.array(self.owner)

        self.mode = os.environ.get("CHATUAP_RETRIEVER", "tfidf").lower()
        if self.mode == "bge":
            self._init_bge()
        else:
            self.vec = TfidfVectorizer(
                analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True
            )
            self.matrix = self.vec.fit_transform(self.texts)

    # ---------- optional BGE-M3 retriever (same model as the notebook) ----------
    def _init_bge(self):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer("BAAI/bge-m3")
        self.emb = self.model.encode(
            self.texts, normalize_embeddings=True, convert_to_numpy=True,
            show_progress_bar=True,
        )

    def _scores(self, query_norm: str) -> np.ndarray:
        if self.mode == "bge":
            q = self.model.encode([query_norm], normalize_embeddings=True,
                                  convert_to_numpy=True)[0]
            return self.emb @ q
        q = self.vec.transform([query_norm])
        return (self.matrix @ q.T).toarray().ravel()

    # ---------- public API ----------
    def ask(self, question: str) -> dict:
        question = (question or "").strip()
        if not question:
            return {"found": False, "answer": "Please type a question.", "score": 0.0}

        q_norm = normalize(question)
        scores = self._scores(q_norm)

        # Course-code guard: CSE301 must only match entries about CSE301.
        q_codes = course_codes(question)
        if q_codes:
            ok = np.array([bool(q_codes & self.entries[o]["_codes"]) for o in self.owner])
            scores = np.where(ok, scores, 0.0)

        # Department guard: only applies when both sides name a department.
        q_depts = departments(question)
        if q_depts:
            ok = np.array([
                (not self.entries[o]["_depts"]) or bool(q_depts & self.entries[o]["_depts"])
                for o in self.owner
            ])
            scores = np.where(ok, scores, 0.0)

        best = int(np.argmax(scores))
        score = float(scores[best])
        if score < MIN_SCORE:
            return {
                "found": False,
                "answer": NOT_FOUND_MESSAGE,
                "links": suggest_links(question),
                "score": round(score, 3),
            }

        entry = self.entries[self.owner[best]]
        return {
            "found": True,
            "answer": entry["answer"],
            "matched_question": entry[self.lang[best]],
            "matched_id": entry["id"],
            "score": round(score, 3),
        }

    def sample_questions(self, n=6, seed=None):
        rng = np.random.default_rng(seed)
        pool = sorted({e["en"] for e in self.entries if e["en"]})
        return list(rng.choice(pool, size=min(n, len(pool)), replace=False))


_engine = None
_lock = threading.Lock()


def get_engine() -> Engine:
    """Load once, reuse for every request."""
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = Engine()
    return _engine

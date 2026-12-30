"""Section-level BM25 search over the .txt files in knowledge_base/."""
import difflib
import math
import re
from collections import Counter
from pathlib import Path

KB_PATH = Path(__file__).parent / "knowledge_base"

STOP_WORDS = set(
    "a about am an and any are at available be can could do does for from get give has have "
    "how i in is it kdu kyungdong me my of on or our please show tell that the there this to "
    "university was we what when where which who whom why will with would you your much many "
    "know need want describe information info more some".split()
)

# Words students use -> words the documents use.
SYNONYMS = {
    "cost": ["fee", "tuition"], "price": ["fee", "cost"], "pay": ["fee", "payment"],
    "dorm": ["dormitory"], "hostel": ["dormitory"], "accommodation": ["dormitory", "housing"],
    "food": ["cafeteria", "dining", "meal"], "canteen": ["cafeteria", "dining"],
    "eat": ["cafeteria", "dining"], "halal": ["halal", "dining"],
    "job": ["employment", "work"], "work": ["job", "employment"],
    "salary": ["wage"], "visa": ["immigration"], "curfew": ["midnight", "entrance"],
    "apply": ["application", "admission"], "deadline": ["date", "application"],
    "requirement": ["eligibility", "require"], "gpa": ["grade", "grading"],
    "counseling": ["counselling"], "counselor": ["counsellor"], "ai": ["artificial", "intelligence"],
    "bachelor": ["undergraduate"],
    "address": ["campus", "address"], "location": ["address", "campus"],
    "located": ["address", "campus"], "phone": ["tel", "contact"], "teacher": ["faculty", "professor"],
}


def stem(word):
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+|[가-힣]+", text.lower())]


class KnowledgeBase:
    def __init__(self, path=KB_PATH):
        self.sections = []
        self.documents = []
        for file in sorted(Path(path).rglob("*.txt")):
            self._load(file, file.parent.name)
        if not self.sections:
            raise RuntimeError(f"No knowledge base documents found in {path}")
        self.doc_freq = Counter(t for s in self.sections for t in set(s["terms"]))
        self.avg_len = sum(s["length"] for s in self.sections) / len(self.sections)

    def _load(self, file, category):
        text = file.read_text(encoding="utf-8-sig")
        title = file.stem
        self.documents.append({"title": title, "category": category})
        parts = re.split(r"^## +", text, flags=re.MULTILINE)
        intro = re.sub(r"^# .*$", "", parts[0], flags=re.MULTILINE).strip()
        blocks = [(title, intro)] if intro else []
        for part in parts[1:]:
            heading, _, body = part.partition("\n")
            if body.strip():
                blocks.append((heading.strip(), body.strip()))
        for heading, body in blocks:
            body_terms = tokenize(body)
            # Headings and titles say what a section is about, so they count extra.
            terms = Counter(body_terms + tokenize(heading) * 3 + tokenize(title) * 2)
            self.sections.append({
                "title": title, "category": category, "heading": heading, "body": body,
                "terms": terms, "heading_terms": set(tokenize(heading + " " + title)),
                "length": sum(terms.values()),
            })

    def query_terms(self, query):
        """Return [(term, weight)] with typo correction and synonyms."""
        words = [w for w in tokenize(query) if w not in STOP_WORDS and len(w) > 1]
        # "masters" means graduate study, not "Dormitory Masters".
        if not {"dorm", "dormitory"} & set(words):
            words = ["graduate" if w == "master" else w for w in words]
        terms = {}
        for word in words:
            extra = SYNONYMS.get(word, [])
            if word not in self.doc_freq and not extra:
                if len(word) < 6:
                    continue
                close = difflib.get_close_matches(word, list(self.doc_freq) + list(SYNONYMS), 1, 0.85)
                if not close:
                    continue
                word = close[0]
                extra = SYNONYMS.get(word, [])
            terms[word] = 1.0
            for synonym in extra:
                terms.setdefault(stem(synonym), 0.6)
        return list(terms.items())

    def search(self, query, limit=3):
        terms = self.query_terms(query)
        if not terms:
            return []
        total = len(self.sections)
        scored = []
        for section in self.sections:
            score = 0.0
            for term, weight in terms:
                tf = section["terms"].get(term, 0)
                if not tf:
                    continue
                df = self.doc_freq[term]
                idf = math.log(1 + (total - df + 0.5) / (df + 0.5))
                norm = 1.2 * (0.25 + 0.75 * section["length"] / self.avg_len)
                score += weight * idf * tf * 2.2 / (tf + norm)
                if term in section["heading_terms"]:
                    score += weight * idf * 0.5
            if score > 1.5:
                scored.append((score, section))
        scored.sort(key=lambda item: item[0], reverse=True)
        if not scored:
            return []
        best = scored[0][0]
        return [s for score, s in scored[:limit] if score >= best * (0.7 if limit <= 3 else 0.3)]

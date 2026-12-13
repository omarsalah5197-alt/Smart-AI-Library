"""Content-based book recommender: TF-IDF + cosine similarity (no external libraries)."""
import csv
import math
import re
from collections import Counter

STOPWORDS = {
    "a", "an", "and", "the", "of", "to", "in", "on", "for", "with", "from", "by", "is", "are",
    "as", "at", "it", "its", "this", "that", "about", "how", "into", "or", "be", "can", "will",
    "i", "me", "my", "like", "love", "want", "books", "book", "read", "interested", "using",
}


def tokenize(text):
    """Lowercase, keep letters/digits, remove stopwords."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def load_books(path="books.csv"):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Recommender:
    def __init__(self, books):
        self.books = books
        # Each book is described by title + category + description (category repeated for weight)
        self.docs = [
            tokenize(f"{b['title']} {b['category']} {b['category']} {b['description']}")
            for b in books
        ]
        n = len(self.docs)
        df = Counter()
        for doc in self.docs:
            df.update(set(doc))
        # Smoothed inverse document frequency
        self.idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}
        self.vectors = [self._vectorize(doc) for doc in self.docs]

    def _vectorize(self, tokens):
        tf = Counter(tokens)
        total = len(tokens) or 1
        return {w: (c / total) * self.idf[w] for w, c in tf.items() if w in self.idf}

    @staticmethod
    def _cosine(a, b):
        common = set(a) & set(b)
        dot = sum(a[w] * b[w] for w in common)
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return dot / (na * nb) if na and nb else 0.0

    def _profile(self, interests, borrowed):
        """Student profile = interests (counted double) + vectors of the books he borrowed."""
        profile = Counter()
        for w, v in self._vectorize(tokenize(interests)).items():
            profile[w] += 2 * v
        for i, b in enumerate(self.books):
            if b["id"] in borrowed:
                for w, v in self.vectors[i].items():
                    profile[w] += v
        return profile

    def _rank(self, profile, borrowed, top_n):
        scored = []
        for i, b in enumerate(self.books):
            if b["id"] in borrowed:
                continue
            s = self._cosine(profile, self.vectors[i])
            if s > 0:
                scored.append((s, i))
        scored.sort(key=lambda x: -x[0])
        return scored[:top_n]

    def recommend(self, interests="", borrowed_ids=(), top_n=5):
        """Returns a list of (score, book) ranked from best to worst."""
        borrowed = {str(i) for i in borrowed_ids}
        profile = self._profile(interests, borrowed)
        if not profile:
            return []
        return [(s, self.books[i]) for s, i in self._rank(profile, borrowed, top_n)]

    def recommend_with_reasons(self, interests="", borrowed_ids=(), top_n=8):
        """Same ranking, plus the 3 words that added the most to each book's score."""
        borrowed = {str(i) for i in borrowed_ids}
        profile = self._profile(interests, borrowed)
        if not profile:
            return []
        out = []
        for s, i in self._rank(profile, borrowed, top_n):
            contrib = sorted(
                ((profile[w] * v, w) for w, v in self.vectors[i].items() if w in profile),
                reverse=True,
            )
            out.append({"id": self.books[i]["id"], "score": s, "why": [w for _, w in contrib[:3]]})
        return out

    def similar_to(self, book_id, top_n=5):
        return self.recommend(borrowed_ids=[book_id], top_n=top_n)

    def find(self, query):
        q = query.lower()
        return [b for b in self.books if q in b["title"].lower()]

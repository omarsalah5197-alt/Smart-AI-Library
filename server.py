"""Smart AI Library - web server (Python standard library only).

Run:  python server.py        then open  http://localhost:8000
"""
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from recommender import Recommender, load_books

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = load_books(os.path.join(HERE, "books.csv"))
REC = Recommender(BOOKS)
KNOWN_IDS = {b["id"] for b in BOOKS}

# Dewey decimal class for each category (shown as a library call number)
DEWEY = {
    "Artificial Intelligence": "006.3", "Machine Learning": "006.31", "Data Science": "006.312",
    "Computer Science": "004", "Networking": "004.6", "Operating Systems": "005.43",
    "Software Engineering": "005.1", "Programming": "005.13", "Databases": "005.74",
    "Cybersecurity": "005.8", "Mathematics": "510", "Physics": "530", "Chemistry": "540",
    "Biology": "570", "Economics": "330", "Business": "658", "Self Development": "158",
    "Psychology": "150", "History": "909", "Literature": "800", "Science Fiction": "813",
}


def call_number(book):
    return f"{DEWEY.get(book['category'], '000')} {book['author'].split()[-1][:3].upper()}"


CATALOG = [dict(b, call=call_number(b)) for b in BOOKS]

MAX_BODY_BYTES = 10_000


def recommend_from_body(raw):
    """Validate a raw JSON request body and return the recommendation results.

    Shared by the local server and the Vercel serverless function.
    Raises ValueError (or json.JSONDecodeError) on bad input.
    """
    if len(raw) > MAX_BODY_BYTES:
        raise ValueError("request too large")
    data = json.loads(raw or b"{}")
    if not isinstance(data, dict):
        raise ValueError("bad input")
    interests = data.get("interests", "")
    borrowed = data.get("borrowed", [])
    if not isinstance(interests, str) or not isinstance(borrowed, list):
        raise ValueError("bad input")
    borrowed = [str(i) for i in borrowed if str(i) in KNOWN_IDS]
    return REC.recommend_with_reasons(interests[:200], borrowed, top_n=8)


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/books":
            self._send(200, json.dumps(CATALOG))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/recommend":
            return self._send(404, json.dumps({"error": "not found"}))
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BODY_BYTES:
                raise ValueError("request too large")
            results = recommend_from_body(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            return self._send(400, json.dumps({"error": "bad request"}))
        self._send(200, json.dumps({"results": results}))

    def log_message(self, fmt, *args):  # quieter console
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://localhost:{port}"
    print(f"Smart AI Library is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

# Smart AI Library

A small web app that recommends books from a library catalog. You type your interests, mark the books you borrowed before, and it ranks the rest of the catalog by how well they match, with the words that drove each match shown next to every result.

The recommender is written from scratch in pure Python (standard library only, no scikit-learn, no external services). It is a **content-based recommendation engine**, not a language model.

## Features

- Ranked recommendations from free-text interests (for example "machine learning and python").
- Borrowing history: books you already borrowed are excluded and also shape your profile.
- "Why this book": each result lists the top words that contributed to its score.
- Catalog of 40 books with a live filter by title, author or category.
- Library-style call numbers (Dewey class plus author letters).
- Responsive layout with automatic dark mode.

## How the recommender works

1. Each book is described by its title, category (repeated, so it counts double) and description.
2. Text is lowercased, stopwords are removed, and each book becomes a **TF-IDF** vector (smoothed inverse document frequency).
3. The user profile is the interests text (weighted x2) plus the vectors of the books they borrowed.
4. Books are ranked by **cosine similarity** against that profile. Books with zero similarity are dropped.
5. For explainability, the three words that added the most to each book's score are returned with the result.

The logic lives in [`recommender.py`](recommender.py).

## Run locally

Requires Python 3 (tested on 3.13). No dependencies to install.

```bash
python server.py            # opens http://localhost:8000
python server.py 3000       # or pick another port
```

## Deploy on Vercel

The repo includes serverless functions in [`api/`](api) so it runs on Vercel without a long-running server.

1. Import the repository in Vercel. No framework preset, build command or output directory is needed.
2. Deploy. `index.html` is served as the site, and `/api/books` and `/api/recommend` run as Python functions.

[`vercel.json`](vercel.json) tells Vercel to bundle `server.py`, `recommender.py` and `books.csv` with the functions.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/books` | Full catalog, each book with its `call` number. |
| POST | `/api/recommend` | Body: `{"interests": "text", "borrowed": ["1", "5"]}`. Returns `{"results": [{"id", "score", "why": [...]}]}`. |

Input is validated: body size is capped at 10 KB, interests are truncated to 200 characters, and unknown book ids are ignored. Invalid requests get a `400`.

## Project structure

```text
smart-ai-library/
├── api/
│   ├── books.py          # GET /api/books (Vercel function)
│   └── recommend.py      # POST /api/recommend (Vercel function)
├── books.csv             # catalog data
├── index.html            # single-page frontend
├── recommender.py        # TF-IDF + cosine similarity engine
├── server.py             # local server, also shared request logic
└── vercel.json
```

## Possible next steps

- Load the catalog from a database instead of a CSV file.
- Add user accounts so borrowing history is saved between visits.
- Add semantic matching (embeddings) next to the keyword-based TF-IDF scores.

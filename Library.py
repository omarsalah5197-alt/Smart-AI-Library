#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart Library - Flask + SQLite edition
=====================================
Course project for System Analysis & Design.

One file, one process:
  * Flask serves the pages and handles the forms.
  * sqlite3 (standard library) stores everything in library.db next to this file.
  * Templates are Jinja strings defined in this file, CSS is inlined.

Run it:
    pip install flask
    python smart_library_app.py
then open the address it prints (http://127.0.0.1:5000).

The database is created and seeded on the first run. Delete library.db to start over.
"""

import datetime
import html
import json
import math
import os
import random
import re
import sqlite3
from datetime import date, timedelta
from urllib.parse import quote

from flask import (Flask, g, redirect, render_template_string, request,
                   session)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'library.db')

LOAN_TERMS = [(2, '2 days'), (7, '1 week'), (10, '10 days'), (14, '2 weeks')]
LOAN_DAYS = [d for d, _ in LOAN_TERMS]
BORROW_DAYS = 14          # default loan period, days (the reader picks 2 days to 2 weeks)
TERM_LABEL = dict(LOAN_TERMS)
TERM_RANGE = '%s to %s' % (LOAN_TERMS[0][1], LOAN_TERMS[-1][1])
LOAN_LIMIT = 3            # books a reader may hold at once
FINE_RATE = 0.01          # 1% of the price per day late

app = Flask(__name__)
app.secret_key = 'smart-library-course-project'
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

# ----------------------------------------------------------------------------
# Static reference data (seeded into the database on first run)
# ----------------------------------------------------------------------------

GENRE_COLORS = {
    'Technology': ['#1b3a4b', '#2a5a6f'],
    'Science':    ['#1e4034', '#2f6b52'],
    'Business':   ['#42301f', '#7a5334'],
    'Literature': ['#4a1f2b', '#7a3348'],
    'History':    ['#3a3320', '#6b5c33'],
    'Psychology': ['#2a2340', '#4b3f6b'],
    'Art':        ['#3b2430', '#6e4256'],
    'Design':     ['#22303a', '#3f5a68'],
}
GENRES = ['Technology', 'Science', 'Business', 'Literature',
          'History', 'Psychology', 'Art', 'Design']

BOOKS = [
    ('b01', 'Clean Code', 'Robert C. Martin', 'Technology', 480, 3, 2008, 464,
     'How to write code other people can read, review and change without guessing what you meant.'),
    ('b02', 'The Pragmatic Programmer', 'Andrew Hunt & David Thomas', 'Technology', 520, 2, 1999, 352,
     'Practical habits for building software that survives contact with real deadlines.'),
    ('b03', 'Introduction to Algorithms', 'Cormen, Leiserson, Rivest & Stein', 'Technology', 900, 2, 2009, 1312,
     'The standard reference for data structures and the analysis of algorithm cost.'),
    ('b04', 'Artificial Intelligence: A Modern Approach', 'Russell & Norvig', 'Technology', 1050, 1, 2020, 1136,
     'Search, logic, planning and learning, explained as one coherent field.'),
    ('b05', 'Deep Learning', 'Ian Goodfellow', 'Technology', 1200, 1, 2016, 800,
     'The maths and the models behind neural networks, from linear algebra up.'),
    ('b06', 'Sapiens', 'Yuval Noah Harari', 'History', 390, 4, 2011, 498,
     'A short history of how one species came to organise everything around it.'),
    ('b07', 'Guns, Germs and Steel', 'Jared Diamond', 'History', 430, 2, 1997, 480,
     'Why some societies grew powerful and others did not, told through geography.'),
    ('b08', 'A Brief History of Time', 'Stephen Hawking', 'Science', 340, 3, 1988, 212,
     'Black holes, the big bang and the shape of time, with almost no equations.'),
    ('b09', 'Cosmos', 'Carl Sagan', 'Science', 370, 2, 1980, 365,
     'The universe explained with the patience of a good teacher and the eye of a poet.'),
    ('b10', 'The Selfish Gene', 'Richard Dawkins', 'Science', 360, 2, 1976, 360,
     'Evolution told from the point of view of the gene rather than the animal.'),
    ('b11', 'Thinking, Fast and Slow', 'Daniel Kahneman', 'Psychology', 420, 3, 2011, 499,
     'Two systems of thought, and the shortcuts that make us confidently wrong.'),
    ('b12', "Man's Search for Meaning", 'Viktor E. Frankl', 'Psychology', 280, 4, 1946, 208,
     'A psychiatrist on what kept people alive inside the camps, and what meaning does.'),
    ('b13', 'Atomic Habits', 'James Clear', 'Psychology', 350, 5, 2018, 320,
     'Small changes in environment and routine, and why they outlast motivation.'),
    ('b14', 'The Lean Startup', 'Eric Ries', 'Business', 400, 3, 2011, 336,
     'Build, measure, learn: how to find out if an idea works before spending a year on it.'),
    ('b15', 'Zero to One', 'Peter Thiel', 'Business', 330, 2, 2014, 224,
     'Notes on startups, monopolies and the questions worth asking before you build.'),
    ('b16', 'Principles', 'Ray Dalio', 'Business', 460, 2, 2017, 592,
     'One investor writes down the rules he uses to decide, and how he tests them.'),
    ('b17', 'Things Fall Apart', 'Chinua Achebe', 'Literature', 240, 3, 1958, 209,
     'A village, a man who fears weakness, and the arrival of another world.'),
    ('b18', 'The Alchemist', 'Paulo Coelho', 'Literature', 210, 5, 1988, 208,
     'A shepherd walks to Egypt after a dream, and meets everyone on the way.'),
    ('b19', 'One Hundred Years of Solitude', 'Gabriel Garcia Marquez', 'Literature', 310, 2, 1967, 417,
     'A family repeats itself for a century in a town that keeps forgetting.'),
    ('b20', 'Norwegian Wood', 'Haruki Murakami', 'Literature', 290, 2, 1987, 296,
     'A quiet novel about memory, loss and the people who stay with us.'),
    ('b21', 'The Story of Art', 'E. H. Gombrich', 'Art', 610, 1, 1950, 688,
     'The whole history of art in plain language, from cave walls to the modern gallery.'),
    ('b22', 'Ways of Seeing', 'John Berger', 'Art', 320, 2, 1972, 176,
     'Seven essays on how images persuade us, and who benefits when they do.'),
    ('b23', 'The Design of Everyday Things', 'Don Norman', 'Design', 380, 3, 2013, 368,
     'Why doors confuse us and interfaces fail, and how to design for real people.'),
    ('b24', 'Grid Systems in Graphic Design', 'Josef Muller-Brockmann', 'Design', 450, 1, 1981, 176,
     'The classic on layout: how a grid makes a page calm and readable.'),
]

# history = what the reader did before today: borrow = took it home, open = viewed it
READERS = [
    ('r1', 'Youssef Adel', 'Computer Science, Year 3', 'YA', [
        {'bookId': 'b01', 'type': 'borrow'}, {'bookId': 'b03', 'type': 'borrow'},
        {'bookId': 'b08', 'type': 'open'}, {'bookId': 'b11', 'type': 'open'},
        {'bookId': 'b23', 'type': 'open'}]),
    ('r2', 'Omar Khaled', 'Business Administration, Year 1', 'OK', [
        {'bookId': 'b14', 'type': 'borrow'}, {'bookId': 'b15', 'type': 'open'}]),
    ('r3', 'Mariam Hassan', 'English Literature, Year 2', 'MH', [
        {'bookId': 'b18', 'type': 'borrow'}, {'bookId': 'b20', 'type': 'borrow'},
        {'bookId': 'b22', 'type': 'open'}, {'bookId': 'b12', 'type': 'open'}]),
    ('r4', 'Nour Ibrahim', 'First-year, undeclared', 'NI', []),
]

# Demo accounts, created on first run: (username, password, role, display name, reader)
# Passwords are hashed with Werkzeug when the database is seeded, never stored in clear.
DEMO_ACCOUNTS = [
    ('youssef', 'library123', 'reader',    'Youssef Adel',  'r1'),
    ('mariam',  'library123', 'reader',    'Mariam Hassan', 'r3'),
    ('omar',    'library123', 'reader',    'Omar Khaled',   'r2'),
    ('nour',    'library123', 'reader',    'Nour Ibrahim',  'r4'),
    ('hala',    'staff123',   'librarian', 'Hala Mostafa',  None),
]

# Seed loans: (reader, book, borrowed offset, status, ticket, returned offset)
# offsets are days from today, so the demo always looks alive.
SEED_LOANS = [
    ('r1', 'b01', -11, 'collected', 'PU-2147', None),
    ('r1', 'b11', -30, 'returned', 'PU-1902', -17),
    ('r3', 'b20', -20, 'collected', 'PU-2088', None),
    ('r2', 'b15', -2, 'awaiting', 'PU-2210', None),
    ('r2', 'b05', -5, 'collected', 'PU-2195', None),
    ('r3', 'b04', -1, 'awaiting', 'PU-2033', None),      # held from the queue
    ('r1', 'b02', -46, 'returned', 'PU-1741', -34),
    ('r1', 'b13', -38, 'returned', 'PU-1819', -26),
    ('r1', 'b08', -64, 'returned', 'PU-1602', -52),
    ('r2', 'b14', -52, 'returned', 'PU-1688', -39),
    ('r3', 'b17', -41, 'returned', 'PU-1776', -28),
    ('r3', 'b22', -58, 'returned', 'PU-1640', -45),
    ('r4', 'b09', -33, 'returned', 'PU-1861', -20),
    ('r4', 'b18', -27, 'returned', 'PU-1927', -14),
]

# ----------------------------------------------------------------------------
# Schema. Constraints and triggers enforce the library rules inside SQLite,
# so a bug in the app cannot put the data in an impossible state.
# ----------------------------------------------------------------------------

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS readers (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    program       TEXT NOT NULL,
    avatar        TEXT NOT NULL,
    history_json  TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS accounts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('reader','librarian')),
    name          TEXT NOT NULL,
    reader_id     TEXT UNIQUE REFERENCES readers(id) ON DELETE CASCADE,
    -- a reader account belongs to exactly one reader; a librarian has no reader row
    CHECK ((role = 'reader'    AND reader_id IS NOT NULL)
        OR (role = 'librarian' AND reader_id IS NULL))
);

CREATE TABLE IF NOT EXISTS books (
    id      TEXT PRIMARY KEY,
    title   TEXT NOT NULL,
    author  TEXT NOT NULL,
    genre   TEXT NOT NULL CHECK (genre IN ('Technology','Science','Business','Literature','History','Psychology','Art','Design')),
    price   INTEGER NOT NULL CHECK (price > 0),
    copies  INTEGER NOT NULL CHECK (copies >= 0),
    year    INTEGER NOT NULL CHECK (year BETWEEN 1400 AND 2100),
    pages   INTEGER NOT NULL DEFAULT 300 CHECK (pages BETWEEN 20 AND 3000),
    blurb   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reader_id   TEXT NOT NULL REFERENCES readers(id) ON DELETE CASCADE,
    book_id     TEXT NOT NULL REFERENCES books(id)   ON DELETE CASCADE,
    created_at  TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('waiting','ready','cancelled')),
    ready_at    TEXT,
    CHECK (status <> 'ready' OR ready_at IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS loans (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    reader_id        TEXT NOT NULL REFERENCES readers(id) ON DELETE CASCADE,
    book_id          TEXT NOT NULL REFERENCES books(id)   ON DELETE CASCADE,
    borrowed_on      TEXT NOT NULL,
    due_on           TEXT NOT NULL,
    days             INTEGER NOT NULL DEFAULT 14 CHECK (days BETWEEN 1 AND 60),
    returned_on      TEXT,
    status           TEXT NOT NULL CHECK (status IN ('awaiting','collected','returned')),
    fine_paid        INTEGER NOT NULL DEFAULT 0 CHECK (fine_paid >= 0),
    from_reservation INTEGER REFERENCES reservations(id),
    CHECK (due_on > borrowed_on),
    CHECK (status <> 'returned' OR returned_on IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS pickup_tickets (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id       INTEGER NOT NULL UNIQUE REFERENCES loans(id) ON DELETE CASCADE,
    number        TEXT NOT NULL UNIQUE,
    issued_on     TEXT NOT NULL,
    collected_on  TEXT
);

CREATE TABLE IF NOT EXISTS feedback (
    reader_id   TEXT NOT NULL REFERENCES readers(id) ON DELETE CASCADE,
    book_id     TEXT NOT NULL REFERENCES books(id)   ON DELETE CASCADE,
    value       TEXT NOT NULL CHECK (value IN ('up','down')),
    created_at  TEXT NOT NULL,
    PRIMARY KEY (reader_id, book_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reader_id   TEXT NOT NULL REFERENCES readers(id) ON DELETE CASCADE,
    loan_id     INTEGER REFERENCES loans(id) ON DELETE CASCADE,
    book_id     TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    pickup      TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    cleared_at  TEXT
);

-- one copy can only be out once, and a reader cannot hold the same book twice
CREATE UNIQUE INDEX IF NOT EXISTS one_active_loan_per_reader_book
    ON loans(reader_id, book_id) WHERE status <> 'returned';

-- one open reservation per reader per book
CREATE UNIQUE INDEX IF NOT EXISTS one_open_reservation
    ON reservations(reader_id, book_id) WHERE status IN ('waiting','ready');

CREATE INDEX IF NOT EXISTS loans_by_book   ON loans(book_id, status);
CREATE INDEX IF NOT EXISTS loans_by_reader ON loans(reader_id, status);
CREATE INDEX IF NOT EXISTS queue_order     ON reservations(book_id, status, created_at);

-- RULE: never lend more copies than the library owns
CREATE TRIGGER IF NOT EXISTS trg_loan_capacity
BEFORE INSERT ON loans
WHEN NEW.status <> 'returned'
 AND (SELECT COUNT(*) FROM loans WHERE book_id = NEW.book_id AND status <> 'returned')
     >= (SELECT copies FROM books WHERE id = NEW.book_id)
BEGIN
    SELECT RAISE(ABORT, 'no copy available for this book');
END;

-- RULE: a reader may hold at most 3 books (on loan or waiting for pickup)
CREATE TRIGGER IF NOT EXISTS trg_loan_limit
BEFORE INSERT ON loans
WHEN NEW.status <> 'returned'
 AND (SELECT COUNT(*) FROM loans WHERE reader_id = NEW.reader_id AND status <> 'returned') >= 3
BEGIN
    SELECT RAISE(ABORT, 'loan limit of 3 books reached');
END;

-- RULE: you may only reserve a book when every copy is out
CREATE TRIGGER IF NOT EXISTS trg_reserve_only_when_full
BEFORE INSERT ON reservations
WHEN (SELECT copies FROM books WHERE id = NEW.book_id)
     > (SELECT COUNT(*) FROM loans WHERE book_id = NEW.book_id AND status <> 'returned')
BEGIN
    SELECT RAISE(ABORT, 'a copy is on the shelf, borrow it instead of reserving');
END;
"""


# ----------------------------------------------------------------------------
# Database connection
# ----------------------------------------------------------------------------

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db(force=False):
    """Create the schema and seed the demo data on first run."""
    if force and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.executescript(SCHEMA)
    # older library.db files predate the loan period column
    if 'days' not in [row[1] for row in conn.execute('PRAGMA table_info(loans)')]:
        conn.execute('ALTER TABLE loans ADD COLUMN days INTEGER NOT NULL DEFAULT 14')
    if 'pages' not in [row[1] for row in conn.execute('PRAGMA table_info(books)')]:
        conn.execute('ALTER TABLE books ADD COLUMN pages INTEGER NOT NULL DEFAULT 300')
        # fill the real page counts from the seed data instead of leaving the default
        for row in BOOKS:
            conn.execute('UPDATE books SET pages = ? WHERE id = ?', (row[7], row[0]))
    if conn.execute('SELECT COUNT(*) c FROM books').fetchone()['c'] == 0:
        seed(conn)
    conn.commit()
    conn.close()


def seed(conn):
    """Demo data. Loans go in first: the reservation trigger refuses a reservation
    for a book that still has a copy on the shelf."""
    t = date.today()
    for r in READERS:
        conn.execute('INSERT INTO readers(id, name, program, avatar, history_json) VALUES (?,?,?,?,?)',
                     (r[0], r[1], r[2], r[3], json.dumps(r[4])))
    for b in BOOKS:
        conn.execute('INSERT INTO books(id, title, author, genre, price, copies, year, pages, blurb) '
                     'VALUES (?,?,?,?,?,?,?,?,?)', b)

    for username, password, role, name, reader_id in DEMO_ACCOUNTS:
        conn.execute('INSERT INTO accounts(username, password_hash, role, name, reader_id) '
                     'VALUES (?,?,?,?,?)',
                     (username, generate_password_hash(password), role, name, reader_id))

    loan_ids = {}
    for reader_id, book_id, off, status, ticket, ret_off in SEED_LOANS:
        borrowed = t + timedelta(days=off)
        due = borrowed + timedelta(days=BORROW_DAYS)
        returned = iso(t + timedelta(days=ret_off)) if ret_off is not None else None
        cur = conn.execute(
            'INSERT INTO loans(reader_id, book_id, borrowed_on, due_on, returned_on, status, fine_paid, days) '
            'VALUES (?,?,?,?,?,?,0,?)',
            (reader_id, book_id, iso(borrowed), iso(due), returned, status, BORROW_DAYS))
        loan_ids[book_id] = cur.lastrowid
        conn.execute(
            'INSERT INTO pickup_tickets(loan_id, number, issued_on, collected_on) VALUES (?,?,?,?)',
            (cur.lastrowid, ticket, iso(borrowed),
             iso(borrowed) if status == 'collected' else (returned if status == 'returned' else None)))

    # one reservation already ready (so the bell has something in it) and one waiting
    rs2 = conn.execute(
        'INSERT INTO reservations(reader_id, book_id, created_at, status, ready_at) VALUES (?,?,?,?,?)',
        ('r3', 'b04', iso(t - timedelta(days=6)) + 'T11:40:00', 'ready', iso(t - timedelta(days=1))))
    conn.execute(
        'INSERT INTO reservations(reader_id, book_id, created_at, status) VALUES (?,?,?,?)',
        ('r3', 'b05', iso(t - timedelta(days=3)) + 'T10:15:00', 'waiting'))
    conn.execute('UPDATE loans SET from_reservation = ? WHERE id = ?',
                 (rs2.lastrowid, loan_ids['b04']))

    conn.execute(
        'INSERT INTO notifications(reader_id, loan_id, book_id, pickup, created_at) VALUES (?,?,?,?,?)',
        ('r3', loan_ids['b04'], 'b04', 'PU-2033', iso(t - timedelta(days=1)) + 'T09:20:00'))


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def term_label(days):
    """How the chosen loan period is written: 2 days, 1 week, 10 days, 2 weeks."""
    return TERM_LABEL.get(int(days or 0), '%d days' % int(days or 0))


def iso(d):
    return d.isoformat()


def today_iso():
    return iso(date.today())


def days_until(iso_str):
    return (date.fromisoformat(iso_str) - date.today()).days


def fmt_date(iso_str):
    d = date.fromisoformat(iso_str)
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def hash_of(text):
    h = 2166136261
    for ch in str(text):
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


# ----------------------------------------------------------------------------
# Icons (inline SVG, no icon library)
# ----------------------------------------------------------------------------

ICON_PATHS = {
    'search': '<circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5L14 14"/>',
    'spark': '<path d="M8 1.8l1.5 4.1 4.1 1.5-4.1 1.5L8 13l-1.5-4.1L2.4 7.4l4.1-1.5z"/>',
    'info': '<circle cx="8" cy="8" r="6.4"/><path d="M8 7.2v4"/><circle cx="8" cy="4.9" r=".8" fill="currentColor" stroke="none"/>',
    'check': '<path d="M3.4 8.6l3 3 6.2-7"/>',
    'close': '<path d="M4 4l8 8M12 4l-8 8"/>',
    'ticket': '<path d="M2.6 5.4h10.8v2.1a1.9 1.9 0 000 3.8v2.1H2.6v-2.1a1.9 1.9 0 000-3.8z"/>',
    'print': '<path d="M4.4 6V2.6h7.2V6"/><rect x="2.4" y="6" width="11.2" height="5.2" rx="1"/><path d="M4.6 9.4h6.8v4H4.6z"/>',
    'clock': '<circle cx="8" cy="8" r="6.2"/><path d="M8 4.6V8l2.4 1.6"/>',
    'arrow': '<path d="M3.5 8h9M9 4.5L12.5 8 9 11.5"/>',
    'warn': '<path d="M8 2.6L14 13H2z"/><path d="M8 6.4v3.2"/><circle cx="8" cy="11.3" r=".7" fill="currentColor" stroke="none"/>',
    'book': '<path d="M3 3.2h4.2A1.8 1.8 0 019 5v8a1.6 1.6 0 00-1.6-1.4H3z"/><path d="M13 3.2H8.8A1.8 1.8 0 007 5v8a1.6 1.6 0 011.6-1.4H13z"/>',
    'thumbUp': '<path d="M5.6 13.4V6.9l3-4.2a1.4 1.4 0 012.5 1.1l-.5 2.5h2.6a1.4 1.4 0 011.37 1.7l-1 4a1.4 1.4 0 01-1.37 1.1z"/><rect x="2.4" y="6.9" width="2.8" height="6.5" rx=".6"/>',
    'thumbDown': '<path d="M10.4 2.6v6.5l-3 4.2a1.4 1.4 0 01-2.5-1.1l.5-2.5H2.8a1.4 1.4 0 01-1.37-1.7l1-4A1.4 1.4 0 013.8 2.6z"/><rect x="10.8" y="2.6" width="2.8" height="6.5" rx=".6"/>',
    'bell': '<path d="M4.2 11.1V7.6a3.8 3.8 0 017.6 0v3.5l1.2 1.7H3z"/><path d="M6.6 12.8a1.5 1.5 0 002.8 0"/>',
    'chart': '<path d="M2.6 13.4h10.8"/><path d="M3.4 11V8.4"/><path d="M6.6 11V5.2"/><path d="M9.8 11V7"/><path d="M13 11V3.2"/>',
}


def icon(name, size=16):
    return ('<svg width="%d" height="%d" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
            'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>'
            % (size, size, ICON_PATHS.get(name, '')))


# ----------------------------------------------------------------------------
# Generated cover art (no images anywhere)
# ----------------------------------------------------------------------------

def cover_art(book_id):
    v = hash_of(book_id) % 4
    gold = 'rgba(233,201,138,.42)'
    if v == 0:
        return ('<svg class="art" viewBox="0 0 200 300" preserveAspectRatio="none" aria-hidden="true">'
                '<g fill="none" stroke="%s" stroke-width="1.1">'
                '<circle cx="168" cy="52" r="34"/><circle cx="168" cy="52" r="52"/><circle cx="168" cy="52" r="70"/></g>'
                '<path d="M0 246h200" stroke="rgba(255,255,255,.12)" stroke-width="1"/></svg>' % gold)
    if v == 1:
        dots = ''
        for y in range(24, 300, 18):
            for x in range(24, 200, 18):
                if (x + y) % 54 == 0:
                    dots += '<circle cx="%d" cy="%d" r="1.5"/>' % (x, y)
        return '<svg class="art" viewBox="0 0 200 300" aria-hidden="true"><g fill="%s">%s</g></svg>' % (gold, dots)
    if v == 2:
        return ('<svg class="art" viewBox="0 0 200 300" preserveAspectRatio="none" aria-hidden="true">'
                '<g stroke="%s" stroke-width="1.4" fill="none"><path d="M20 236h160"/><path d="M20 246h108"/>'
                '<path d="M20 256h64"/></g>'
                '<circle cx="46" cy="70" r="16" fill="none" stroke="rgba(255,255,255,.16)" stroke-width="1"/></svg>' % gold)
    return ('<svg class="art" viewBox="0 0 200 300" preserveAspectRatio="none" aria-hidden="true">'
            '<g stroke="%s" fill="none" stroke-width="1.1">'
            '<circle cx="100" cy="120" r="66"/><circle cx="100" cy="120" r="44"/>'
            '<path d="M34 210l132-132"/></g></svg>' % gold)


def cover_html(b, extra_class='', href=None):
    c = GENRE_COLORS.get(b['genre'], ['#333', '#555'])
    inner = (cover_art(b['id']) +
             '<div class="ctxt">'
             '<span class="cgenre">%s</span>'
             '<span class="rule"></span>'
             '<span class="ctitle">%s</span>'
             '<span class="cauthor">%s</span>'
             '</div>' % (html.escape(b['genre']), html.escape(b['title']), html.escape(b['author'])))
    style = '--c1:%s;--c2:%s' % (c[0], c[1])
    if href:
        return '<a class="cover %s" href="%s" style="%s">%s</a>' % (extra_class, href, style, inner)
    return '<div class="cover %s" style="%s">%s</div>' % (extra_class, style, inner)


# ----------------------------------------------------------------------------
# Domain queries and rules
# ----------------------------------------------------------------------------

def q(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def all_books():
    return q('SELECT * FROM books ORDER BY title')


def book(book_id):
    return q('SELECT * FROM books WHERE id = ?', (book_id,), one=True)


def all_readers():
    return q('SELECT * FROM readers ORDER BY name')


def reader(reader_id):
    return q('SELECT * FROM readers WHERE id = ?', (reader_id,), one=True)


def current_account():
    """The signed-in account, or None when nobody is signed in."""
    acc_id = session.get('account')
    if not acc_id:
        return None
    return q('SELECT * FROM accounts WHERE id = ?', (acc_id,), one=True)


def is_staff():
    acc = current_account()
    return bool(acc) and acc['role'] == 'librarian'


def current_reader():
    """Whose library pages are shown: the signed-in reader, or the reader a
    staff account is looking at. A reader account cannot look at anyone else."""
    acc = current_account()
    if acc and acc['role'] == 'reader':
        return reader(acc['reader_id'])
    rid = session.get('view_reader')
    r = reader(rid) if rid else None
    if r is None:
        r = all_readers()[0]
        session['view_reader'] = r['id']
    return r


def active_loans(book_id):
    return q("SELECT * FROM loans WHERE book_id = ? AND status <> 'returned'", (book_id,))


def available_of(book_id):
    b = book(book_id)
    return max(0, b['copies'] - len(active_loans(book_id)))


def loans_used(reader_id):
    return q("SELECT COUNT(*) c FROM loans WHERE reader_id = ? AND status <> 'returned'",
             (reader_id,), one=True)['c']


def fine_of(loan):
    """1% of the book price for every day late, never more than the price."""
    if loan['status'] != 'collected':
        return 0
    late = -days_until(loan['due_on'])
    if late <= 0:
        return 0
    price = book(loan['book_id'])['price']
    return min(price, int(math.floor(price * FINE_RATE * late + 0.5)))


def waiting_queue(book_id):
    return q("SELECT * FROM reservations WHERE book_id = ? AND status = 'waiting' "
             "ORDER BY created_at, id", (book_id,))


def my_reservations(reader_id):
    return q("SELECT * FROM reservations WHERE reader_id = ? AND status IN ('waiting','ready') "
             "ORDER BY created_at", (reader_id,))


def queue_position(res):
    rows = waiting_queue(res['book_id'])
    for i, r in enumerate(rows):
        if r['id'] == res['id']:
            return i + 1
    return None


def all_waiting_queues():
    rows = q("SELECT DISTINCT book_id FROM reservations WHERE status = 'waiting'")
    out = []
    for row in rows:
        b = book(row['book_id'])
        out.append({'book': b, 'queue': waiting_queue(row['book_id'])})
    out.sort(key=lambda x: (-len(x['queue']), x['book']['title']))
    return out


def ticket_for(loan_id):
    return q('SELECT * FROM pickup_tickets WHERE loan_id = ?', (loan_id,), one=True)


def notifications_for(reader_id):
    return q('SELECT * FROM notifications WHERE reader_id = ? AND cleared_at IS NULL '
             'ORDER BY created_at DESC', (reader_id,))


def feedback_map(reader_id):
    rows = q('SELECT book_id, value FROM feedback WHERE reader_id = ?', (reader_id,))
    return {r['book_id']: r['value'] for r in rows}


def new_pickup_number():
    for _ in range(200):
        n = 'PU-%04d' % random.randint(1000, 9999)
        if not q("SELECT 1 FROM pickup_tickets WHERE number = ?", (n,), one=True):
            return n
    raise RuntimeError('could not allocate a pickup number')


# ----------------------------------------------------------------------------
# Recommendation engine (content based, explainable in one sentence)
# ----------------------------------------------------------------------------

def profile_of(r):
    g = {}
    authors = {}
    borrows = opens = 0
    for h in json.loads(r['history_json'] or '[]'):
        b = book(h['bookId'])
        if not b:
            continue
        g.setdefault(b['genre'], {'borrow': 0, 'open': 0})
        if h['type'] == 'borrow':
            g[b['genre']]['borrow'] += 1
            borrows += 1
            authors[b['author']] = authors.get(b['author'], 0) + 1
        else:
            g[b['genre']]['open'] += 1
            opens += 1
    return {'g': g, 'authors': authors, 'borrows': borrows, 'opens': opens,
            'empty': (borrows + opens) == 0}


def score_of(p, b):
    g = p['g'].get(b['genre'], {'borrow': 0, 'open': 0})
    s = g['borrow'] * 3 + g['open'] * 1.2
    s += p['authors'].get(b['author'], 0) * 1.5
    s += 0.8 if b['year'] >= 2015 else (0.4 if b['year'] >= 2000 else 0)
    s += min(available_of(b['id']), 3) * 0.15
    return s


def reason_of(p, b):
    g = p['g'].get(b['genre'], {'borrow': 0, 'open': 0})
    genre = b['genre'].lower()
    if g['borrow']:
        return 'Because you borrowed %d %s book%s' % (g['borrow'], genre, '' if g['borrow'] == 1 else 's')
    if p['authors'].get(b['author']):
        return 'Because you read %s' % b['author']
    if g['open']:
        return 'Because you opened %d %s book%s' % (g['open'], genre, '' if g['open'] == 1 else 's')
    if p['empty']:
        return 'Popular %s pick for a new reader' % genre
    return 'A stretch pick, outside your usual genres'


def feedback_delta(reader_id, b):
    fb = feedback_map(reader_id)
    d = 0.0
    for book_id, value in fb.items():
        f = book(book_id)
        if not f:
            continue
        w = 1 if value == 'up' else -1
        if f['id'] == b['id']:
            d += w * 4
        elif f['author'] == b['author']:
            d += w * 2.4
        elif f['genre'] == b['genre']:
            d += w * 1.5
    return d


def feedback_reason(reader_id, b):
    fb = feedback_map(reader_id)
    best, best_w = None, 0
    for book_id, value in fb.items():
        if value != 'up':
            continue
        f = book(book_id)
        if not f:
            continue
        w = 3 if f['id'] == b['id'] else (2 if f['author'] == b['author'] else (1 if f['genre'] == b['genre'] else 0))
        if w > best_w:
            best_w, best = w, f
    if not best:
        return ''
    if best['id'] == b['id']:
        return 'You gave this book a thumbs up'
    if best['author'] == b['author']:
        return 'Because you liked %s, same author' % best['title']
    return 'Because you liked %s' % best['title']


def recommendations(r, limit=4):
    p = profile_of(r)
    fb = feedback_map(r['id'])
    held = {row['book_id'] for row in
            q("SELECT book_id FROM loans WHERE reader_id = ? AND status <> 'returned'", (r['id'],))}
    past = {h['bookId'] for h in json.loads(r['history_json'] or '[]')}
    pool = [b for b in all_books()
            if available_of(b['id']) > 0 and b['id'] not in held and b['id'] not in past
            and fb.get(b['id']) != 'down']
    scored = [{'book': b,
               'score': score_of(p, b) + feedback_delta(r['id'], b),
               'reason': feedback_reason(r['id'], b) or reason_of(p, b)} for b in pool]
    scored.sort(key=lambda x: (-x['score'], x['book']['title']))
    top = scored[:limit]
    if not top:
        return []
    hi, lo = top[0]['score'], top[-1]['score']
    out = []
    for i, it in enumerate(top):
        match = 92 if lo == hi else 78 + 18 * (it['score'] - lo) / (hi - lo)
        out.append({'book': it['book'], 'reason': it['reason'],
                    'match': max(60, int(round(match)) - i)})
    return out


def similar_to(b, limit=3):
    p = {'g': {b['genre']: {'borrow': 1, 'open': 0}}, 'authors': {b['author']: 1},
         'borrows': 1, 'opens': 0, 'empty': False}
    scored = []
    for x in all_books():
        if x['id'] == b['id']:
            continue
        s = score_of(p, x)
        s += max(0, 1 - abs(x['year'] - b['year']) / 45.0)
        if x['author'] == b['author']:
            s += 1.2
        scored.append((s, x))
    scored.sort(key=lambda t: (-t[0], t[1]['title']))
    out = []
    for s, x in scored[:limit]:
        if x['author'] == b['author']:
            why = 'Same author'
        elif x['genre'] == b['genre']:
            why = 'Same genre'
        elif abs(x['year'] - b['year']) <= 6:
            why = 'Published around the same time'
        else:
            why = 'Closest match in the catalog'
        out.append({'book': x, 'why': why})
    return out


# ----------------------------------------------------------------------------
# Dashboard aggregates
# ----------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Reading time, the plain-words assistant, and the per-book "why this suits you"
# Every number here is a rule a student can state out loud. Nothing is learned,
# nothing is random, and the same request always gives the same answer.
# ---------------------------------------------------------------------------

PAGES_PER_DAY = 40        # pages a reader gets through in a day

# words that carry no signal on their own
ASK_STOP = set("""a an the and or of for to with me my i you your it is are be about something some any
book books read reading want need would like please show find give looking look good best nice
recommend suggestion suggest can could that this these those in on at from as""".split())

# category words: a word in the request names one of the eight shelves
ASK_GENRE_WORDS = {
    'Technology': ['ai', 'artificial', 'intelligence', 'technology', 'tech', 'computer', 'computing',
                   'code', 'coding', 'programming', 'software', 'algorithm', 'algorithms', 'data',
                   'machine', 'learning', 'neural', 'developer', 'engineering', 'python', 'app', 'apps'],
    'Science': ['science', 'physics', 'space', 'universe', 'cosmos', 'astronomy', 'biology', 'evolution',
                'gene', 'genes', 'quantum', 'nature', 'scientific', 'time'],
    'History': ['history', 'historical', 'ancient', 'war', 'empire', 'civilisation', 'civilization',
                'century', 'past', 'sapiens'],
    'Psychology': ['psychology', 'mind', 'brain', 'habit', 'habits', 'routine', 'behaviour', 'behavior',
                   'thinking', 'thought', 'emotion', 'emotions', 'memory', 'motivation', 'focus',
                   'meaning', 'happiness', 'people'],
    'Business': ['business', 'startup', 'startups', 'money', 'invest', 'investing', 'marketing',
                 'strategy', 'company', 'companies', 'entrepreneur', 'product', 'management',
                 'economics', 'lean', 'growth'],
    'Literature': ['novel', 'novels', 'fiction', 'story', 'stories', 'literature', 'literary',
                   'poetry', 'character', 'characters', 'romance'],
    'Art': ['art', 'arts', 'painting', 'paintings', 'artist', 'image', 'images', 'visual', 'museum',
            'aesthetic', 'beauty'],
    'Design': ['design', 'designing', 'layout', 'typography', 'grid', 'interface', 'ux', 'ui',
               'usability'],
}

# topic phrases: when the request names a topic, books whose title or description
# mentions one of its keywords get a topic match
ASK_TOPICS = [
    ('AI', ['ai', 'a.i.', 'artificial intelligence', 'machine learning', 'neural', 'deep learning'],
     ['artificial intelligence', 'machine learning', 'deep learning', 'neural', 'intelligence']),
    ('habits', ['habit', 'habits', 'routine', 'routines', 'discipline'],
     ['habit', 'routine']),
    ('startups', ['startup', 'startups', 'entrepreneur', 'founder', 'business idea'],
     ['startup', 'startups', 'venture', 'company', 'monopoly']),
    ('space', ['space', 'universe', 'cosmos', 'astronomy', 'planets', 'black holes'],
     ['universe', 'cosmos', 'black hole', 'space']),
    ('meaning', ['meaning', 'purpose', 'happiness', 'why we are here'],
     ['meaning']),
    ('how humans got here', ['human history', 'civilisation', 'civilization', 'sapiens', 'human species'],
     ['history', 'species', 'civilisation']),
]

ASK_SHORT = ['short', 'quick', 'weekend', 'light', 'small', 'fast', 'easy', 'one sitting']
ASK_LONG = ['long', 'deep', 'thorough', 'big', 'complete', 'in depth', 'detailed']
ASK_BEGINNER = ['beginner', 'beginners', 'intro', 'introduction', 'easy', 'start', 'starting',
                'basics', 'first', 'new to']


def reading_days(pages):
    """Pages divided by 40 pages a day, rounded up, never less than one day."""
    return max(1, int(math.ceil((pages or 0) / float(PAGES_PER_DAY))))


def suggest_term(pages):
    """The shortest loan period that covers the reading estimate plus one spare day."""
    need = reading_days(pages) + 1
    for d in LOAN_DAYS:
        if d >= need:
            return d
    return LOAN_DAYS[-1]


def has_word(text, word):
    """True when word appears in text as a whole word, so 'ai' does not match 'said'."""
    return re.search(r'(?<![a-z0-9])' + re.escape(word) + r'(?![a-z0-9])', text) is not None


def ask_books(text, r):
    """Rank the catalog against a plain request. Returns (rows, how the words were read)."""
    low = (text or '').lower().strip()
    tokens = [t for t in re.findall(r"[a-z0-9']+", low) if len(t) >= 3 and t not in ASK_STOP]

    hist = q("SELECT b.genre, b.author, b.title FROM loans l JOIN books b ON b.id = l.book_id "
             "WHERE l.reader_id = ?", (r['id'],))
    hist_genres = {}
    for row in hist:
        hist_genres[row['genre']] = hist_genres.get(row['genre'], 0) + 1

    genres_hit = []
    for genre, words in ASK_GENRE_WORDS.items():
        for w in words:
            if has_word(low, w):
                genres_hit.append((genre, w))
                break
    topics_hit = [(name, keys) for name, triggers, keys in ASK_TOPICS
                  if any(has_word(low, t) for t in triggers)]
    short_want = any(has_word(low, w) for w in ASK_SHORT)
    long_want = any(has_word(low, w) for w in ASK_LONG)
    beginner_want = any(has_word(low, w) for w in ASK_BEGINNER)

    rows = []
    for b in all_books():
        title_l, auth_l, blurb_l = b['title'].lower(), b['author'].lower(), b['blurb'].lower()
        score = 0
        found = []
        for genre, word in genres_hit:
            if b['genre'] == genre:
                score += 10
                found.append(('Category %s, because you asked about "%s"' % (genre, word), 10))
        for name, keys in topics_hit:
            if any(k in title_l or k in blurb_l for k in keys):
                score += 8
                found.append(('About %s, the topic you named' % name, 8))
        for t in tokens:
            if has_word(title_l, t):
                score += 7
                found.append(('Its title mentions "%s"' % t, 7))
            elif has_word(auth_l, t):
                score += 14
                found.append(('Written by %s, the author you named' % b['author'], 14))
            elif has_word(blurb_l, t):
                score += 4
                found.append(('Its description mentions "%s"' % t, 4))
        if beginner_want and any(w in title_l or w in blurb_l
                                 for w in ('introduction', 'intro', 'beginners', 'basics', 'plain',
                                           'no equations', 'guide')):
            score += 6
            found.append(('Written as an introduction', 6))
        if short_want and b['pages'] <= 320:
            score += 6
            found.append(('%d pages, about %d days at %d pages a day'
                          % (b['pages'], reading_days(b['pages']), PAGES_PER_DAY), 6))
        if long_want and b['pages'] >= 450:
            score += 5
            found.append(('%d pages, a long read' % b['pages'], 5))
        if hist_genres.get(b['genre']):
            score += 2
            found.append(('You have borrowed %s before' % b['genre'], 2))
        if score > 0:
            found.sort(key=lambda x: -x[1])
            rows.append({'book': b, 'score': score,
                         'why': ' &middot; '.join(x[0] for x in found[:2])})
    rows.sort(key=lambda x: (-x['score'], x['book']['pages'], x['book']['title']))

    said = []
    if genres_hit:
        said.append('category ' + ' or '.join(g for g, _ in genres_hit))
    if topics_hit:
        said.append('topic ' + ', '.join(n for n, _ in topics_hit))
    if short_want:
        said.append('something short')
    if long_want:
        said.append('something long')
    if beginner_want:
        said.append('a beginner-friendly level')
    consumed = set(ASK_SHORT) | set(ASK_LONG) | set(ASK_BEGINNER)
    for words in ASK_GENRE_WORDS.values():
        consumed.update(words)
    for name, triggers, keys in ASK_TOPICS:
        consumed.update(triggers)
    rest = [t for t in tokens if t not in consumed]
    if rest:
        said.append('the words ' + ', '.join('"%s"' % t for t in rest[:4]))
    parsed = ' and '.join(said) if said else 'nothing I could match to a category, topic, title or author'
    return rows[:5], parsed


def why_suits(b, r):
    """One true sentence about how this book relates to what the reader borrowed before."""
    rows = q("SELECT b.id, b.title, b.genre, b.author FROM loans l JOIN books b ON b.id = l.book_id "
             "WHERE l.reader_id = ? ORDER BY l.borrowed_on DESC", (r['id'],))
    if any(x['id'] == b['id'] for x in rows):
        return 'You borrowed this one before.'
    others = [x for x in rows if x['id'] != b['id']]
    if not others:
        return 'Nothing on your record yet, so this is a fresh shelf for you.'
    same_author = [x for x in others if x['author'] == b['author']]
    if same_author:
        return 'Same author as %s, which you already borrowed.' % same_author[0]['title']
    same_genre = [x for x in others if x['genre'] == b['genre']]
    if same_genre:
        n = len(same_genre)
        return 'You borrowed %d %s book%s before, most recently %s.' % (
            n, b['genre'], '' if n == 1 else 's', same_genre[0]['title'])
    return ('A new shelf for you: you have not borrowed %s yet. Your last loan was %s.'
            % (b['genre'], others[0]['title']))


def dashboard_data():
    rows = q('SELECT l.*, b.genre FROM loans l JOIN books b ON b.id = l.book_id')
    active = [r for r in rows if r['status'] in ('awaiting', 'collected')]
    overdue = [r for r in rows if r['status'] == 'collected' and days_until(r['due_on']) < 0]
    queues = all_waiting_queues()

    by_genre = {}
    for r in rows:
        by_genre[r['genre']] = by_genre.get(r['genre'], 0) + 1
    genres = sorted(({'genre': k, 'n': v} for k, v in by_genre.items()),
                    key=lambda x: (-x['n'], x['genre']))

    readers = []
    for r in all_readers():
        mine = [x for x in rows if x['reader_id'] == r['id']]
        readers.append({'reader': r, 'total': len(mine),
                        'active': len([x for x in mine if x['status'] != 'returned'])})
    readers.sort(key=lambda x: (-x['total'], x['reader']['name']))

    return {'active': len(active), 'overdue': len(overdue), 'queue_books': len(queues),
            'genres': genres, 'readers': readers, 'total': len(rows)}


# ---------------------------------------------------------------------------
# Stylesheet (the same CSS the front-end-only version used, inlined)
# ---------------------------------------------------------------------------

CSS = r'''
:root{
  --cream:#f7f3ea; --paper:#fffdf8; --ink:#17211d; --ink-soft:#55635c; --ink-faint:#8a938d;
  --green:#14453d; --green-2:#1d5c51; --green-3:#0d2b26;
  --gold:#b98a2e; --gold-soft:#e9c98a; --gold-wash:#f6ecd6;
  --line:#e5ddcc; --line-strong:#d6cbb4;
  --danger:#9e3227; --danger-wash:#fbe9e6; --warn:#9a6a10; --warn-wash:#fbf0d8;
  --ok:#1f6b4d; --ok-wash:#e6f2ea;
  --shadow-sm:0 1px 2px rgba(23,33,29,.05), 0 6px 16px -12px rgba(23,33,29,.35);
  --shadow:0 2px 4px rgba(23,33,29,.05), 0 14px 34px -18px rgba(23,33,29,.45);
  --shadow-lg:0 30px 70px -30px rgba(13,43,38,.55);
  --r:16px; --r-sm:10px;
  --serif:Georgia,'Iowan Old Style','Times New Roman',serif;
  --sans:system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;
  --mono:ui-monospace,'SF Mono',Menlo,Consolas,'Courier New',monospace;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--cream); color:var(--ink); font-family:var(--sans);
  font-size:16px; line-height:1.5;
  background-image:radial-gradient(1100px 520px at 12% -12%, #fffdf7 0%, rgba(255,253,247,0) 60%),
                   radial-gradient(900px 420px at 92% 0%, #f2ecdd 0%, rgba(242,236,221,0) 55%);
  background-repeat:no-repeat;
}
h1,h2,h3,h4{font-family:var(--serif); font-weight:600; letter-spacing:-.01em; margin:0}
p{margin:0}
button{font:inherit; color:inherit; cursor:pointer}
a{color:inherit; text-decoration:none}
input,select,button{font-family:inherit}
:focus-visible{outline:2px solid var(--green-2); outline-offset:2px; border-radius:6px}
.small{font-size:.82rem}
.muted{color:var(--ink-soft)}
.eyebrow{font-family:var(--sans); font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:var(--gold); font-weight:700}
.wrap{max-width:1180px; margin:0 auto; padding:0 22px}
.hide{display:none !important}

/* ---------- top bar ---------- */
.topbar{position:sticky; top:0; z-index:30; background:rgba(247,243,234,.9); backdrop-filter:blur(10px); border-bottom:1px solid var(--line)}
.topbar-in{max-width:1180px; margin:0 auto; padding:12px 22px; display:flex; align-items:center; gap:18px; flex-wrap:wrap}
.brand{display:flex; align-items:center; gap:12px; margin-right:auto}
.mark{width:42px; height:42px; border-radius:11px; background:linear-gradient(150deg,var(--green-2),var(--green-3)); color:var(--gold-soft); font-family:var(--serif); font-size:1.05rem; display:grid; place-items:center; letter-spacing:.02em; box-shadow:inset 0 0 0 1px rgba(233,201,138,.35), var(--shadow-sm)}
.brand h1{font-size:1.12rem; line-height:1.15}
.brand .sub{font-size:.7rem; letter-spacing:.1em; text-transform:uppercase; color:var(--ink-faint); margin-top:2px}
.tabs{display:flex; gap:4px; background:#fffdf8; border:1px solid var(--line); padding:4px; border-radius:999px; box-shadow:var(--shadow-sm)}
.tabs a{padding:7px 15px; border-radius:999px; font-size:.87rem; font-weight:600; color:var(--ink-soft); white-space:nowrap; transition:background .15s,color .15s}
.tabs a:hover{background:var(--gold-wash); color:var(--green)}
.tabs a.active{background:var(--green); color:#fffdf8}
.reader-pick{display:flex; align-items:center; gap:9px}
.reader-pick label{font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.reader-pick select{appearance:none; border:1px solid var(--line-strong); background:#fffdf8 url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%2355635c' stroke-width='1.6' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat right 11px center; padding:8px 32px 8px 12px; border-radius:10px; font-size:.87rem; font-weight:600; color:var(--ink); box-shadow:var(--shadow-sm); max-width:200px}
.reader-pick select:hover{border-color:var(--green-2)}

/* ---------- layout ---------- */
main{padding:26px 0 70px}
.stack{display:flex; flex-direction:column; gap:26px}
.card{background:var(--paper); border:1px solid var(--line); border-radius:var(--r); box-shadow:var(--shadow-sm)}
.section-head{display:flex; align-items:flex-end; justify-content:space-between; gap:16px; flex-wrap:wrap; margin-bottom:14px}
.section-head h2{font-size:1.35rem}
.section-head .sub{font-size:.86rem; color:var(--ink-soft); margin-top:3px}

/* ---------- hero ---------- */
.hero{display:grid; grid-template-columns:1.35fr .9fr; gap:26px; padding:26px 28px; align-items:center; background:linear-gradient(135deg,#fffdf8 0%,#fbf6ea 100%); position:relative; overflow:hidden}
.hero::after{content:""; position:absolute; right:-70px; top:-90px; width:280px; height:280px; border-radius:50%; border:1px solid rgba(185,138,46,.18)}
.hero h2{font-size:1.75rem; line-height:1.2; margin:6px 0 6px}
.hero .who{font-size:.9rem; color:var(--ink-soft); max-width:46ch}
.stats{display:grid; grid-template-columns:repeat(3,1fr); gap:12px; position:relative}
.stat{background:#fffdf8; border:1px solid var(--line); border-radius:var(--r-sm); padding:12px 14px}
.stat b{display:block; font-family:var(--serif); font-size:1.55rem; line-height:1.1; color:var(--green)}
.stat span{font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.stat.alert b{color:var(--danger)}

/* ---------- banner ---------- */
.banner{display:flex; align-items:center; gap:14px; padding:14px 18px; border-radius:var(--r); border:1px solid; font-size:.9rem}
.banner .dot{width:9px; height:9px; border-radius:50%; flex:none; box-shadow:0 0 0 4px rgba(0,0,0,.04)}
.banner.warn{background:var(--warn-wash); border-color:#edd9a8; color:#6d4a08}
.banner.warn .dot{background:var(--warn)}
.banner.danger{background:var(--danger-wash); border-color:#f0c9c2; color:#7d241b}
.banner.danger .dot{background:var(--danger)}
.banner b{font-weight:700}
.banner a{margin-left:auto; font-weight:700; text-decoration:underline; text-underline-offset:3px; white-space:nowrap}
/* ---------- covers ---------- */
.cover{position:relative; aspect-ratio:2/3; border-radius:8px 12px 12px 8px; overflow:hidden; background:linear-gradient(155deg,var(--c1),var(--c2)); box-shadow:0 1px 2px rgba(0,0,0,.2), 0 10px 22px -14px rgba(0,0,0,.7); display:flex; flex-direction:column; justify-content:space-between; padding:14px 14px 14px 20px; color:#fdf6e6; isolation:isolate}
.cover::before{content:""; position:absolute; left:0; top:0; bottom:0; width:7px; background:linear-gradient(90deg,rgba(0,0,0,.38),rgba(255,255,255,.14) 60%,rgba(0,0,0,.18)); z-index:3}
.cover::after{content:""; position:absolute; inset:0; background:linear-gradient(180deg,rgba(0,0,0,.12),rgba(0,0,0,0) 30%,rgba(0,0,0,.22)); z-index:1}
.cover .art{position:absolute; inset:0; width:100%; height:100%; z-index:0; opacity:.9}
.cover .ctxt{position:relative; z-index:2; display:flex; flex-direction:column; gap:7px; height:100%}
.cover .cgenre{font-size:.6rem; letter-spacing:.18em; text-transform:uppercase; color:rgba(255,246,230,.75); font-weight:700}
.cover .ctitle{font-family:var(--serif); font-size:1.02rem; line-height:1.22; margin-top:auto; text-shadow:0 1px 6px rgba(0,0,0,.25); display:-webkit-box; -webkit-line-clamp:4; -webkit-box-orient:vertical; overflow:hidden}
.cover .cauthor{font-size:.66rem; letter-spacing:.06em; text-transform:uppercase; color:rgba(255,246,230,.8); padding-top:8px; border-top:1px solid rgba(255,246,230,.35)}
.cover .rule{width:34px; height:2px; background:var(--gold-soft); opacity:.85; border-radius:2px}

/* ---------- toolbar ---------- */
.toolbar{display:grid; grid-template-columns:1fr auto; align-items:center; gap:12px; padding:14px 16px; background:var(--paper); border:1px solid var(--line); border-radius:var(--r); box-shadow:var(--shadow-sm)}
.search{position:relative; grid-column:1; grid-row:1; min-width:0}
.search svg{position:absolute; left:13px; top:50%; transform:translateY(-50%); color:var(--ink-faint)}
.search input{width:100%; padding:11px 14px 11px 40px; border:1px solid var(--line-strong); border-radius:11px; background:#fff; font-size:.92rem; color:var(--ink)}
.search input::placeholder{color:var(--ink-faint)}
.search input:focus{outline:none; border-color:var(--green-2); box-shadow:0 0 0 3px rgba(29,92,81,.12)}
.chips{display:flex; gap:7px; flex-wrap:wrap; grid-column:1/-1; grid-row:2}
.chip{border:1px solid var(--line-strong); background:#fff; border-radius:999px; padding:7px 13px; font-size:.8rem; font-weight:600; color:var(--ink-soft); transition:.15s}
.chip:hover{border-color:var(--green-2); color:var(--green)}
.chip.active{background:var(--green); border-color:var(--green); color:#fffdf8}
.count{grid-column:2; grid-row:1; font-size:.8rem; color:var(--ink-faint); font-weight:600; white-space:nowrap; padding-left:2px; text-align:right}

/* ---------- book grid ---------- */
.grid{display:grid; grid-template-columns:repeat(auto-fill,minmax(196px,1fr)); gap:20px}
.book{display:flex; flex-direction:column; gap:12px; padding:12px; background:var(--paper); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow-sm); transition:transform .16s, box-shadow .16s, border-color .16s}
.book:hover{transform:translateY(-3px); box-shadow:var(--shadow); border-color:var(--line-strong)}
.book .bmeta{display:flex; flex-direction:column; gap:4px; flex:1}
.book .btitle{font-family:var(--serif); font-size:.98rem; line-height:1.25; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden}
.book .bauthor{font-size:.78rem; color:var(--ink-soft)}
.book .brow{display:flex; align-items:center; justify-content:space-between; gap:8px; margin-top:6px}
.price{font-family:var(--serif); font-size:.95rem; font-weight:700; color:var(--green)}
.price small{font-family:var(--sans); font-size:.65rem; letter-spacing:.08em; color:var(--ink-faint); font-weight:700}
.avail{font-size:.7rem; font-weight:700; padding:3px 8px; border-radius:999px; white-space:nowrap}
.avail.in{background:var(--ok-wash); color:var(--ok)}
.avail.low{background:var(--warn-wash); color:var(--warn)}
.avail.out{background:#eee9dd; color:#8a8377}
.btn{display:inline-flex; align-items:center; justify-content:center; gap:7px; border:1px solid transparent; border-radius:10px; padding:10px 15px; font-size:.86rem; font-weight:700; transition:.15s; background:var(--green); color:#fffdf8; box-shadow:var(--shadow-sm)}
.btn:hover{background:var(--green-2)}
.btn[disabled]{background:#e7e1d3; color:#9b9484; box-shadow:none; cursor:not-allowed}
.btn.ghost{background:#fff; color:var(--green); border-color:var(--line-strong)}
.btn.ghost:hover{background:var(--gold-wash); border-color:var(--gold)}
.btn.gold{background:var(--gold); color:#231a06}
.btn.gold:hover{background:#c99a3c}
.btn.danger{background:#fff; color:var(--danger); border-color:#ecc9c3}
.btn.danger:hover{background:var(--danger-wash)}
.btn.sm{padding:7px 11px; font-size:.79rem; border-radius:9px}
.btn.block{width:100%}
.btn svg{flex:none}

/* ---------- recommendations ---------- */
.rec{padding:22px 24px 24px; background:linear-gradient(140deg,#fffdf8,#f8f1e0); border:1px solid #e6d9bb; border-radius:var(--r); box-shadow:var(--shadow-sm)}
.rec-grid{display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:14px; margin-top:4px}
.rec-card{display:flex; gap:13px; padding:12px; background:#fff; border:1px solid #ecdfc2; border-radius:13px; box-shadow:var(--shadow-sm); position:relative; transition:transform .16s, box-shadow .16s}
.rec-card:hover{transform:translateY(-2px); box-shadow:var(--shadow)}
.rec-card .cover{width:84px; flex:none; border-radius:5px 8px 8px 5px; padding:10px 9px 10px 14px}
.rec-card .cover .ctitle{font-size:.7rem; line-height:1.25; -webkit-line-clamp:5}
.rec-card .cover .cgenre{font-size:.5rem; letter-spacing:.07em}
.rec-card .cover .rule{width:20px; margin-top:5px}
.rec-card .cover .cauthor{display:none}
.rec-body{display:flex; flex-direction:column; gap:5px; min-width:0; flex:1}
.rec-body .rt{font-family:var(--serif); font-size:.95rem; line-height:1.24}
.rec-body .ra{font-size:.75rem; color:var(--ink-soft)}
.reason{display:flex; align-items:flex-start; gap:6px; font-size:.74rem; line-height:1.35; color:var(--green); background:var(--ok-wash); border-radius:8px; padding:6px 8px; margin-top:2px}
.reason svg{flex:none; margin-top:2px; opacity:.85}
.match{display:flex; align-items:center; gap:8px; margin-top:auto; padding-top:4px}
.bar{flex:1; height:5px; border-radius:99px; background:#ece5d5; overflow:hidden}
.bar i{display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--gold),var(--green-2))}
.match span{font-size:.68rem; font-weight:800; letter-spacing:.04em; color:var(--ink-soft)}
details.how{margin-top:12px; font-size:.78rem; color:var(--ink-soft)}
details.how summary{cursor:pointer; font-weight:700; color:var(--green); list-style:none; display:inline-flex; align-items:center; gap:6px}
details.how summary::-webkit-details-marker{display:none}
details.how summary::before{content:"+"; display:inline-grid; place-items:center; width:15px; height:15px; border-radius:50%; background:var(--gold-wash); color:var(--gold); font-size:.8rem; line-height:1}
details.how[open] summary::before{content:"–"}
details.how p{margin-top:8px; max-width:74ch; line-height:1.55}
details.how code{font-family:var(--mono); font-size:.74rem; background:#fff; border:1px solid var(--line); padding:1px 5px; border-radius:5px}

/* ---------- empty state ---------- */
.empty{padding:44px 20px; text-align:center; border:1px dashed var(--line-strong); border-radius:var(--r); color:var(--ink-soft); background:#fffdf8}
.empty h3{font-size:1.05rem; margin-bottom:6px}
/* ---------- modal ---------- */
.overlay{position:fixed; inset:0; z-index:60; background:rgba(13,43,38,.5); backdrop-filter:blur(3px); display:flex; align-items:center; justify-content:center; padding:22px; overflow:auto}
.panel{background:var(--paper); border-radius:20px; box-shadow:var(--shadow-lg); width:100%; max-width:760px; position:relative; animation:pop .18s ease-out; border:1px solid rgba(255,255,255,.6)}
@keyframes pop{from{opacity:0; transform:translateY(10px) scale(.99)} to{opacity:1; transform:none}}
.panel .x{position:absolute; top:14px; right:14px; width:34px; height:34px; border-radius:50%; border:1px solid var(--line); background:#fff; display:grid; place-items:center; color:var(--ink-soft); z-index:4}
.panel .x:hover{background:var(--gold-wash); color:var(--green)}
.borrow-body{display:grid; grid-template-columns:210px 1fr; gap:26px; padding:26px}
.borrow-body .cover{width:100%}
.bb-detail h3{font-size:1.35rem; line-height:1.22; margin-bottom:4px}
.bb-detail .byline{font-size:.85rem; color:var(--ink-soft)}
.bb-detail .blurb{font-size:.86rem; color:var(--ink-soft); line-height:1.6; margin-top:12px}
.facts{display:grid; grid-template-columns:1fr 1fr; gap:1px; background:var(--line); border:1px solid var(--line); border-radius:12px; overflow:hidden; margin-top:16px}
.fact{background:#fffdf8; padding:10px 13px}
.fact span{display:block; font-size:.66rem; letter-spacing:.1em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.fact b{font-family:var(--serif); font-size:.98rem; font-weight:600}
.fact b.mono{font-family:var(--mono); font-size:.9rem}
.bb-actions{display:flex; gap:10px; margin-top:18px; flex-wrap:wrap}
.note-line{display:flex; gap:8px; align-items:flex-start; font-size:.78rem; color:var(--ink-soft); margin-top:12px; line-height:1.45}
.note-line svg{flex:none; margin-top:2px; color:var(--gold)}

/* ---------- ticket / pickup card ---------- */
.ticket-wrap{padding:24px; display:flex; flex-direction:column; align-items:center; gap:16px}
.ticket{width:100%; max-width:392px; border-radius:20px; color:#fdf6e6; background:linear-gradient(160deg,#1d5c51 0%,#14453d 45%,#0d2b26 100%); box-shadow:0 22px 44px -24px rgba(13,43,38,.85), inset 0 0 0 1px rgba(233,201,138,.28); overflow:hidden; position:relative}
.ticket::after{content:""; position:absolute; inset:0; background:radial-gradient(320px 180px at 88% -10%, rgba(233,201,138,.22), transparent 65%); pointer-events:none}
.tk-top{display:flex; justify-content:space-between; align-items:flex-start; gap:14px; padding:18px 20px 0; position:relative; z-index:1}
.tk-brand{font-family:var(--serif); font-size:1.02rem; letter-spacing:.01em}
.tk-brand span{display:block; font-family:var(--sans); font-size:.62rem; letter-spacing:.2em; text-transform:uppercase; color:var(--gold-soft); margin-top:3px; font-weight:700}
.tk-qr{background:#fdf6e6; border-radius:8px; padding:5px; line-height:0; flex:none}
.tk-num{padding:16px 20px 14px; position:relative; z-index:1}
.tk-num span{display:block; font-size:.62rem; letter-spacing:.2em; text-transform:uppercase; color:rgba(253,246,230,.62); font-weight:700}
.tk-num strong{display:block; font-family:var(--mono); font-size:2.5rem; letter-spacing:.06em; line-height:1.1; color:var(--gold-soft); margin-top:2px}
.tk-book{padding:0 20px 14px; position:relative; z-index:1}
.tk-book .t1{font-family:var(--serif); font-size:1.08rem; line-height:1.25}
.tk-book .t2{font-size:.76rem; color:rgba(253,246,230,.7); margin-top:2px}
.tk-dash{border-top:1px dashed rgba(253,246,230,.28); margin:0 20px; position:relative; z-index:1}
.tk-meta{display:grid; grid-template-columns:1.2fr 1fr .8fr; gap:10px; padding:14px 20px 16px; position:relative; z-index:1}
.tk-meta span{display:block; font-size:.58rem; letter-spacing:.14em; text-transform:uppercase; color:rgba(253,246,230,.55); font-weight:700}
.tk-meta b{font-size:.84rem; font-weight:600}
.tk-note{background:rgba(0,0,0,.22); padding:12px 20px; font-size:.76rem; line-height:1.45; color:rgba(253,246,230,.86); display:flex; gap:9px; align-items:flex-start; position:relative; z-index:1}
.tk-note svg{flex:none; color:var(--gold-soft); margin-top:1px}
.tk-actions{display:flex; gap:10px; flex-wrap:wrap; justify-content:center}

/* ---------- borrowings ---------- */
.bgroup{display:flex; flex-direction:column; gap:12px}
.bgroup h3{font-size:1.05rem; display:flex; align-items:center; gap:9px}
.bgroup h3 em{font-family:var(--sans); font-style:normal; font-size:.7rem; letter-spacing:.1em; text-transform:uppercase; color:var(--ink-faint); font-weight:800; background:#fffdf8; border:1px solid var(--line); padding:2px 8px; border-radius:99px}
.loan{display:grid; grid-template-columns:64px 1fr auto; gap:16px; padding:14px 16px; background:var(--paper); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow-sm); align-items:center}
.loan .cover{width:64px; border-radius:4px 7px 7px 4px; padding:7px 7px 7px 10px}
.loan .cover .ctxt{display:none}
.loan .cover .art{opacity:1}
.loan .lt{font-family:var(--serif); font-size:1.02rem; line-height:1.25}
.loan .lm{font-size:.78rem; color:var(--ink-soft); display:flex; gap:14px; flex-wrap:wrap; margin-top:5px}
.loan .lm b{color:var(--ink); font-weight:600}
.loan .lm .mono{font-family:var(--mono)}
.loan .lact{display:flex; gap:8px; align-items:center; flex-wrap:wrap; justify-content:flex-end}
.pill{font-size:.72rem; font-weight:800; letter-spacing:.04em; padding:5px 10px; border-radius:99px; white-space:nowrap}
.pill.ok{background:var(--ok-wash); color:var(--ok)}
.pill.warn{background:var(--warn-wash); color:var(--warn)}
.pill.bad{background:var(--danger-wash); color:var(--danger)}
.pill.neutral{background:#efeade; color:#7d7668}
.loan.is-overdue{border-color:#ecc9c3; background:linear-gradient(180deg,#fffdf8,#fdf4f2)}
.loan.is-soon{border-color:#ecd9a8; background:linear-gradient(180deg,#fffdf8,#fdf8ec)}

/* ---------- desk ---------- */
.desk{background:linear-gradient(160deg,#14453d,#0d2b26); color:#f4ecdd; border-radius:20px; padding:30px; box-shadow:var(--shadow); position:relative; overflow:hidden}
.desk::after{content:""; position:absolute; right:-60px; bottom:-90px; width:320px; height:320px; border-radius:50%; border:1px solid rgba(233,201,138,.16)}
.desk h2{color:#fffdf8; font-size:1.5rem}
.desk .sub{color:rgba(244,236,221,.7); font-size:.88rem; margin-top:5px; max-width:60ch}
.desk-form{display:flex; gap:10px; margin-top:22px; flex-wrap:wrap; position:relative; z-index:1}
.desk-form input{flex:1 1 260px; font-family:var(--mono); font-size:1.15rem; letter-spacing:.12em; text-transform:uppercase; padding:14px 16px; border-radius:12px; border:1px solid rgba(233,201,138,.35); background:rgba(255,253,248,.07); color:#fdf6e6}
.desk-form input::placeholder{color:rgba(244,236,221,.4); letter-spacing:.08em}
.desk-form input:focus{outline:none; border-color:var(--gold-soft); background:rgba(255,253,248,.12)}
.desk .btn.gold{padding:14px 22px}
.desk-result{margin-top:20px; position:relative; z-index:1}
.desk-empty{margin-top:20px; padding:18px; border:1px dashed rgba(244,236,221,.25); border-radius:14px; color:rgba(244,236,221,.65); font-size:.85rem; position:relative; z-index:1}
.dcard{background:rgba(255,253,248,.07); border:1px solid rgba(233,201,138,.3); border-radius:16px; padding:20px; display:grid; grid-template-columns:1fr auto; gap:18px; align-items:center}
.dcard .dl{font-size:.64rem; letter-spacing:.16em; text-transform:uppercase; color:rgba(244,236,221,.55); font-weight:800}
.dcard .dv{font-family:var(--serif); font-size:1.12rem; color:#fffdf8}
.dcard .dnum{font-family:var(--mono); font-size:1.35rem; color:var(--gold-soft); letter-spacing:.08em}
.dcard .dgrid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; margin-top:10px}
.desk-queue{margin-top:24px; position:relative; z-index:1}
.desk-queue h3{font-size:.95rem; color:#fffdf8; margin-bottom:10px; display:flex; gap:9px; align-items:center}
.desk-queue h3 .pill{min-width:26px; text-align:center; justify-content:center}
.qlist{display:flex; flex-direction:column; gap:8px}
.qrow{display:flex; align-items:center; gap:12px; padding:10px 14px; border-radius:11px; background:rgba(255,253,248,.06); border:1px solid rgba(244,236,221,.14); font-size:.85rem; cursor:pointer; text-align:left; width:100%; color:inherit}
.qrow:hover{background:rgba(233,201,138,.16); border-color:rgba(233,201,138,.45)}
.qrow .qn{font-family:var(--mono); color:var(--gold-soft); letter-spacing:.06em}
.qrow .qt{color:rgba(244,236,221,.85); overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
.qrow .qr{margin-left:auto; color:rgba(244,236,221,.55); font-size:.75rem; white-space:nowrap}

/* ---------- toast ---------- */
#toast{position:fixed; left:50%; bottom:26px; transform:translate(-50%,20px); z-index:80; background:var(--green-3); color:#fdf6e6; padding:12px 18px; border-radius:12px; font-size:.86rem; font-weight:600; box-shadow:var(--shadow); opacity:0; pointer-events:none; transition:.22s; display:flex; gap:9px; align-items:center}
#toast.show{opacity:1; transform:translate(-50%,0)}
#toast svg{color:var(--gold-soft)}

footer{border-top:1px solid var(--line); padding:20px 0 34px; margin-top:10px}
.foot{display:flex; justify-content:space-between; gap:16px; flex-wrap:wrap; font-size:.78rem; color:var(--ink-faint); align-items:center}
.foot button{background:none; border:none; color:var(--ink-faint); text-decoration:underline; text-underline-offset:3px; font-size:.78rem; padding:0}
.foot button:hover{color:var(--danger)}

/* ---------- print ---------- */
#print-sheet{display:none}
@media print{
  body{background:#fff}
  .topbar,main,footer,#toast,.overlay{display:none !important}
  #print-sheet{display:block; padding:0}
  #print-sheet .ticket{max-width:392px; margin:0 auto; box-shadow:none; -webkit-print-color-adjust:exact; print-color-adjust:exact}
  #print-sheet .print-note{text-align:center; font-family:var(--sans); font-size:11px; color:#555; margin-top:16px}
}

/* ---------- responsive ---------- */
@media (max-width:900px){
  .hero{grid-template-columns:1fr}
  .borrow-body{grid-template-columns:1fr; gap:18px}
  .borrow-body .cover{max-width:170px}
  .dcard{grid-template-columns:1fr}
  .dcard .dgrid{grid-template-columns:1fr 1fr}
}
@media (max-width:640px){
  .wrap,.topbar-in{padding-left:15px; padding-right:15px}
  .topbar-in{gap:10px}
  .tabs{order:3; width:100%; justify-content:space-between}
  .tabs a{flex:1; text-align:center; padding:8px 6px; font-size:.8rem}
  .brand h1{font-size:1rem}
  .brand .sub{display:none}
  .reader-pick{margin-left:auto}
  .reader-pick label{display:none}
  .reader-pick select{max-width:172px; font-size:.82rem; padding:7px 28px 7px 10px}
  .hero{padding:20px}
  .hero h2{font-size:1.4rem}
  .stats{grid-template-columns:repeat(3,1fr); gap:8px}
  .stat{padding:10px}
  .stat span{font-size:.6rem; letter-spacing:.03em}
  .stat b{font-size:1.25rem}
  .grid{grid-template-columns:repeat(auto-fill,minmax(148px,1fr)); gap:14px}
  .loan{grid-template-columns:52px 1fr; gap:12px}
  .loan .cover{width:52px}
  .loan .lact{grid-column:1/-1; justify-content:flex-start}
  .desk{padding:22px}
  .tk-num strong{font-size:2.1rem}
}

/* ---------- additions: loan limit, late fine, reservations ---------- */
.stat b .of{font-family:var(--sans); font-size:.85rem; color:var(--ink-faint); font-weight:700; letter-spacing:0}
.limit-note{display:flex; align-items:center; gap:8px; margin-top:10px; font-size:.78rem; color:var(--ink-soft); line-height:1.45}
.limit-note svg{color:var(--gold); flex:none}
.limit-note b{color:var(--ink)}
.tag{display:inline-block; font-family:var(--sans); font-size:.58rem; letter-spacing:.1em; text-transform:uppercase; font-weight:800; color:#8a6413; background:var(--gold-wash); border:1px solid #e6d6b2; padding:2px 6px; border-radius:5px; vertical-align:2px; margin-left:4px}
.fine,.fine b{color:var(--danger)}
.loan.is-reserved{border-color:#e6d6b2; background:linear-gradient(180deg,#fffdf8,#fdf8ec)}
.stop-body{padding:26px 26px 24px}
.stop-body h3{font-size:1.28rem; line-height:1.25; margin:6px 0 8px}
.stop-text{font-size:.88rem; color:var(--ink-soft); line-height:1.55; max-width:48ch}
.stop-icon{width:44px; height:44px; border-radius:12px; display:grid; place-items:center; background:var(--warn-wash); color:var(--warn); margin-bottom:14px}
.stop-icon.ok{background:var(--ok-wash); color:var(--ok)}
.stop-list{margin-top:14px; border:1px solid var(--line); border-radius:12px; overflow:hidden}
.stop-row{display:flex; gap:10px; justify-content:space-between; padding:10px 13px; font-size:.84rem; background:#fffdf8; border-bottom:1px solid var(--line)}
.stop-row:last-child{border-bottom:none}
.stop-row .sr-t{font-weight:600}
.stop-row .sr-m{color:var(--ink-faint); white-space:nowrap}
.dnote{display:flex; gap:7px; align-items:flex-start; margin-top:10px; font-size:.78rem; color:rgba(244,236,221,.72); line-height:1.45}
.dnote svg{flex:none; margin-top:2px; color:var(--gold-soft)}
.qrow-static{cursor:default}
.qrow-static:hover{background:rgba(255,253,248,.06); border-color:rgba(244,236,221,.14)}
.desk-hint{margin-top:10px; font-size:.76rem; color:rgba(244,236,221,.55); line-height:1.45}
@media (max-width:640px){
  .limit-note{font-size:.74rem; align-items:flex-start}
  .stop-body{padding:22px 18px}
  .stop-row{flex-direction:column; gap:2px}
}

/* ---------- additions 2: bell, feedback, detail panel, dashboard ---------- */
.topbar-right{display:flex; align-items:center; gap:10px; margin-left:auto}
.bell-wrap{position:relative}
.bell{position:relative; width:42px; height:42px; border-radius:11px; border:1px solid var(--line); background:#fffdf8; color:var(--green); display:grid; place-items:center; box-shadow:var(--shadow-sm); transition:.15s}
.bell:hover{background:var(--gold-wash); border-color:var(--gold)}
.bell-ic{display:grid; place-items:center; line-height:0}
.bell-count{position:absolute; top:-6px; right:-6px; min-width:20px; height:20px; padding:0 5px; border-radius:99px; background:var(--danger); color:#fff; font-size:.68rem; font-weight:800; display:grid; place-items:center; border:2px solid var(--cream); line-height:1}
.bell-panel{position:absolute; right:0; top:calc(100% + 10px); width:352px; max-width:calc(100vw - 30px); background:var(--paper); border:1px solid var(--line-strong); border-radius:14px; box-shadow:var(--shadow-lg); z-index:70; overflow:hidden}
.bell-head{display:flex; align-items:center; justify-content:space-between; gap:10px; padding:13px 15px; border-bottom:1px solid var(--line); background:linear-gradient(180deg,#fffdf8,#fbf6ea)}
.bell-head b{font-family:var(--serif); font-size:.98rem}
.bell-list{display:flex; flex-direction:column}
.bell-item{display:flex; align-items:center; gap:11px; padding:13px 15px; background:none; border:0; border-bottom:1px solid var(--line); width:100%; text-align:left}
.bell-item:last-child{border-bottom:0}
.bell-item:hover{background:var(--gold-wash)}
.bi-ic{width:32px; height:32px; border-radius:9px; background:var(--ok-wash); color:var(--ok); display:grid; place-items:center; flex:none}
.bi-body{display:flex; flex-direction:column; gap:2px; min-width:0}
.bi-t{font-size:.85rem; font-weight:700; line-height:1.25}
.bi-m{font-size:.76rem; color:var(--ink-soft)}
.bi-m .mono{font-family:var(--mono); color:var(--ink)}
.bi-go{margin-left:auto; color:var(--ink-faint); flex:none}
.bell-empty{padding:18px 15px; font-size:.8rem; color:var(--ink-soft); line-height:1.5}
.bell-foot{padding:10px 15px; border-top:1px solid var(--line); font-size:.72rem; color:var(--ink-faint); line-height:1.45; background:#fbf8f0}

.rec-foot{display:flex; align-items:center; gap:7px; margin-top:auto; padding-top:6px}
.rec-foot .btn{flex:1; min-width:0}
.fb-btn{width:32px; height:32px; flex:none; border-radius:9px; border:1px solid var(--line-strong); background:#fff; color:var(--ink-faint); display:grid; place-items:center; transition:.15s}
.fb-btn:hover{color:var(--green); border-color:var(--green-2); background:#f4faf6}
.fb-btn.on.up{background:var(--ok-wash); border-color:#bcdcc9; color:var(--ok)}
.fb-btn.on.down{background:var(--danger-wash); border-color:#ecc9c3; color:var(--danger)}
.fb-note{display:flex; align-items:center; gap:7px; flex-wrap:wrap; margin:0 0 10px}
.tag.up{color:#1a5c43; background:var(--ok-wash); border-color:#bcdcc9}
.tag.down{color:var(--danger); background:var(--danger-wash); border-color:#ecc9c3}
.linkbtn{background:none; border:0; padding:0; font-size:.74rem; color:var(--ink-faint); text-decoration:underline; text-underline-offset:3px}
.linkbtn:hover{color:var(--danger)}
.fb-hint{display:flex; align-items:center; gap:6px; font-size:.74rem; color:var(--ink-faint); margin:0 0 10px}
.fb-hint svg{color:var(--gold); flex:none}

.detail{display:grid; grid-template-columns:186px 1fr; gap:24px; padding:26px 26px 20px}
.detail-cover .cover{width:100%}
.detail-body h3{font-size:1.4rem; line-height:1.22; margin:4px 0 2px}
.detail-body .byline{font-size:.88rem; color:var(--ink-soft)}
.detail-body .blurb{font-size:.87rem; color:var(--ink-soft); line-height:1.6; margin-top:11px}
.similar{border-top:1px dashed var(--line-strong); padding:18px 26px 24px; background:linear-gradient(180deg,#fdfaf3,#fffdf8)}
.sim-head{display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; margin-bottom:12px}
.sim-head h4{font-size:1rem}
.sim-sub{font-size:.76rem; color:var(--ink-faint)}
.sim-list{display:flex; flex-direction:column; gap:9px}
.sim-row{display:flex; align-items:center; gap:11px; padding:10px; background:#fff; border:1px solid var(--line); border-radius:12px; box-shadow:var(--shadow-sm)}
.sim-row .cover{width:44px; flex:none; border-radius:4px 7px 7px 4px; padding:6px}
.sim-row .cover .ctxt{display:none}
.sim-body{min-width:0; flex:1}
.sim-t{font-family:var(--serif); font-size:.88rem; line-height:1.2}
.sim-a{font-size:.72rem; color:var(--ink-soft)}
.sim-w{font-size:.68rem; color:var(--ink-faint); margin-top:2px}
.sim-row .btn{flex:none; white-space:nowrap}

.dash{padding:24px 26px 22px}
.dash-head{display:flex; align-items:flex-start; justify-content:space-between; gap:16px; flex-wrap:wrap}
.dash-head h2{font-size:1.5rem; margin-top:2px}
.dash-head .sub{font-size:.86rem; color:var(--ink-soft); margin-top:5px; max-width:62ch}
.kpis{display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin-top:20px}
.kpi{background:linear-gradient(160deg,#fffdf8,#fbf6ea); border:1px solid var(--line); border-radius:14px; padding:16px 18px}
.kpi b{display:block; font-family:var(--serif); font-size:2.4rem; line-height:1; color:var(--green)}
.kpi span{display:block; margin-top:7px; font-size:.72rem; letter-spacing:.1em; text-transform:uppercase; color:var(--ink-faint); font-weight:800}
.kpi em{display:block; margin-top:3px; font-style:normal; font-size:.78rem; color:var(--ink-soft)}
.kpi.bad b{color:var(--danger)}
.kpi.warn b{color:var(--warn)}
.dash-grid{display:grid; grid-template-columns:1.25fr 1fr; gap:18px; margin-top:20px}
.dpanel{background:#fffdf8; border:1px solid var(--line); border-radius:14px; padding:16px 18px}
.dpanel h3{font-size:1rem; display:flex; align-items:center; gap:8px}
.dpanel h3 svg{color:var(--gold)}
.dnote{font-size:.76rem; color:var(--ink-faint); margin:3px 0 12px}
.gbars{display:flex; flex-direction:column; gap:9px}
.gb-row{display:grid; grid-template-columns:104px 1fr 26px; align-items:center; gap:10px; font-size:.8rem}
.gb-name{color:var(--ink-soft); font-weight:600}
.gb-track{height:11px; background:#f0ead9; border-radius:99px; overflow:hidden}
.gb-track i{display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--green-2),var(--green))}
.gb-n{text-align:right; font-weight:700; font-family:var(--serif); color:var(--green)}
.rlist{display:flex; flex-direction:column; gap:11px}
.r-row{display:flex; align-items:center; gap:10px}
.r-rank{font-family:var(--serif); font-size:.9rem; color:var(--ink-faint); width:13px; flex:none}
.r-av{width:32px; height:32px; border-radius:50%; background:var(--green); color:var(--gold-soft); display:grid; place-items:center; font-size:.68rem; font-weight:800; letter-spacing:.03em; flex:none}
.r-who{display:flex; flex-direction:column; gap:1px; min-width:0; flex:1}
.r-who b{font-size:.85rem; font-weight:700}
.r-who em{font-style:normal; font-size:.7rem; color:var(--ink-faint)}
.r-bar{display:block; height:5px; border-radius:99px; background:#f0ead9; overflow:hidden; margin-top:4px}
.r-bar i{display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--gold),var(--green-2))}
.r-n{font-family:var(--serif); font-size:1.05rem; font-weight:700; color:var(--green); text-align:right; white-space:nowrap; flex:none}
.r-n em{display:block; font-style:normal; font-family:var(--sans); font-size:.62rem; letter-spacing:.06em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.dash-foot{display:flex; align-items:center; gap:7px; margin-top:18px; font-size:.76rem; color:var(--ink-faint); line-height:1.45}
.dash-foot svg{flex:none; color:var(--gold)}

@media (max-width:900px){
  .detail{grid-template-columns:1fr; gap:18px}
  .detail-cover{max-width:170px}
  .dash-grid{grid-template-columns:1fr}
  .kpis{grid-template-columns:1fr 1fr}
  .kpi:last-child{grid-column:1/-1}
}
@media (max-width:640px){
  .topbar-right{gap:8px; margin-left:auto}
  .bell{width:38px; height:38px}
  .bell-panel{width:min(320px,calc(100vw - 30px))}
  .kpis{grid-template-columns:1fr 1fr; gap:10px}
  .kpi b{font-size:1.9rem}
  .kpi:last-child{grid-column:1/-1}
  .dash{padding:20px 16px}
  .detail{padding:22px 18px 16px}
  .similar{padding:16px 18px 20px}
  .sim-row{flex-wrap:wrap}
  .tabs{overflow-x:auto; justify-content:flex-start; scrollbar-width:none; gap:3px}
  .tabs::-webkit-scrollbar{display:none}
  .tabs a{flex:0 0 auto; padding:7px 6px; font-size:.7rem; letter-spacing:-.01em}
}
@media (max-width:1100px){
  .reader-pick label{display:none}
  .brand .sub{display:none}
  .tabs a{padding:7px 10px}
}
@media (max-width:430px){
  .tabs{display:grid; grid-template-columns:1fr 1fr; gap:4px; width:100%; padding:4px; border-radius:14px; overflow:visible}
  .tabs a{text-align:center; padding:8px 6px; font-size:.78rem; border-radius:10px}
}

/* ---------- server rendered version ---------- */
summary.bell{list-style:none}
summary.bell::-webkit-details-marker{display:none}
details.bell-wrap[open] .bell{background:var(--gold-wash); border-color:var(--gold)}
.chip{display:inline-flex; align-items:center; text-decoration:none}
a.btn{text-decoration:none}
.rt a,.btitle a{color:inherit}
.bell-item{color:inherit; text-decoration:none}
.lact form,.foot form{display:inline-flex; margin:0}
#toast.auto{animation:toastout .6s ease 3.6s forwards}
@keyframes toastout{to{opacity:0; transform:translate(-50%,20px)}}
.fb-form{display:inline-flex; margin:0}

/* ---------- loan period picker ---------- */
.borrow-form{margin:0}
.terms{margin-top:16px}
.terms-label{display:block; font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); font-weight:700; margin-bottom:7px}
.term-opts{display:grid; grid-template-columns:1fr 1fr; gap:8px}
.term{position:relative; display:block; cursor:pointer}
.term input{position:absolute; opacity:0; width:1px; height:1px}
.term-in{display:flex; flex-direction:column; gap:1px; border:1px solid var(--line-strong); border-radius:var(--r-sm); background:#fffdf8; padding:8px 11px; transition:border-color .15s, background .15s}
.term-in b{font-size:.86rem; font-weight:600}
.term-in em{font-style:normal; font-size:.74rem; color:var(--ink-faint)}
.term:hover .term-in{border-color:var(--green-2)}
.term input:checked + .term-in{border-color:var(--green); background:var(--green); color:#fffdf8}
.term input:checked + .term-in em{color:var(--gold-soft)}
.term input:focus-visible + .term-in{outline:2px solid var(--gold-soft); outline-offset:2px}

/* ---------- ask the library ---------- */
.ask{padding:22px 24px 22px; background:var(--paper); border:1px solid var(--line); border-radius:var(--r); box-shadow:var(--shadow-sm)}
.ask-form{display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:4px}
.ask-form .search{flex:1 1 340px}
.ask-form .btn{flex:none}
.ask-try{display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-top:12px}
.ask-try>span{font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.ask-out{margin-top:16px}
.ask-read{display:flex; gap:8px; align-items:flex-start; font-size:.84rem; color:var(--ink-soft); background:var(--gold-wash); border:1px solid #ecdcbb; border-radius:var(--r-sm); padding:9px 12px; margin:0 0 12px}
.ask-read svg{color:var(--gold); flex:none; margin-top:2px}
.ask-list .sim-w{font-size:.76rem; color:var(--ink-soft)}
.ask-none{color:var(--ink-soft); font-size:.88rem; margin:0}
/* ---------- why this suits you ---------- */
.why-line{display:flex; gap:8px; align-items:flex-start; font-size:.86rem; color:var(--ink-soft); background:var(--ok-wash); border:1px solid #cfe5d8; border-radius:var(--r-sm); padding:9px 12px; margin:12px 0 0}
.why-line svg{color:var(--ok); flex:none; margin-top:2px}
.why-line b{color:var(--ink)}
/* ---------- suggested loan period ---------- */
.term-tag{display:inline-block; font-size:.62rem; letter-spacing:.1em; text-transform:uppercase; color:var(--gold); margin-left:6px; vertical-align:1px}
.term input:checked + .term-in .term-tag{color:var(--gold-soft)}
.term-note{display:block; font-size:.78rem; line-height:1.45; color:var(--ink-soft); margin:9px 0 0}
.term-note svg{vertical-align:-2px; margin-right:4px; color:var(--ink-faint)}
.term-note b{color:var(--ink)}

/* ---------- sign in ---------- */
.login-body{display:flex; min-height:100vh; align-items:center; justify-content:center; padding:34px 18px}
.login-main{width:100%; max-width:432px}
.login-card{background:var(--paper); border:1px solid var(--line); border-radius:var(--r); box-shadow:var(--shadow); padding:30px 30px 24px}
.login-brand{display:flex; align-items:center; gap:12px; margin-bottom:22px}
.login-brand h1{font-size:1.32rem}
.login-card h2{font-size:1.5rem; margin-bottom:5px}
.login-sub{color:var(--ink-soft); font-size:.9rem; margin:0 0 18px}
.login-error{background:var(--danger-wash); color:var(--danger); border:1px solid #f0cfc9; border-radius:var(--r-sm); padding:9px 12px; font-size:.85rem; margin-bottom:14px}
.login-note{background:var(--ok-wash); color:var(--ok); border:1px solid #c9e3d5; border-radius:var(--r-sm); padding:9px 12px; font-size:.85rem; margin-bottom:14px}
.login-form{display:flex; flex-direction:column; gap:12px}
.field{display:flex; flex-direction:column; gap:6px; font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.field input{font:inherit; font-size:.95rem; letter-spacing:0; text-transform:none; color:var(--ink); font-weight:500; padding:11px 13px; border:1px solid var(--line-strong); border-radius:var(--r-sm); background:#fffdf8}
.field input:focus{outline:2px solid var(--gold-soft); outline-offset:1px; border-color:var(--gold)}
.login-btn{margin-top:6px; justify-content:center; padding:12px; width:100%}
.login-demo{margin-top:22px; border-top:1px dashed var(--line-strong); padding-top:14px; font-size:.82rem; color:var(--ink-soft)}
.login-demo b{display:block; font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); margin-bottom:8px}
.demo-row{display:flex; justify-content:space-between; gap:10px; padding:3px 0}
.demo-row code{font-family:var(--mono); font-size:.8rem; color:var(--ink)}
.login-demo p{margin:8px 0 0; font-size:.78rem; color:var(--ink-faint)}
.who{display:flex; align-items:center; gap:8px}
.topbar.staff .tabs a{padding:7px 12px; font-size:.85rem}
.topbar.staff .topbar-right{gap:8px}
.who.stack{flex-direction:column; align-items:flex-end; gap:4px; line-height:1.1; margin-left:2px}
.who.stack .who-name{font-size:.87rem}
.who.stack .signout{padding:2px 10px; font-size:.72rem; line-height:1.4}
.topbar-right .reader-pick{gap:8px}
.topbar-right .reader-pick select{max-width:174px; font-size:.83rem; padding:7px 30px 7px 11px}
.who-role{font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); font-weight:700}
.who-name{font-weight:600; font-size:.9rem; white-space:nowrap}
.signout{font:inherit; font-size:.76rem; font-weight:600; color:var(--ink-soft); background:none; border:1px solid var(--line-strong); border-radius:999px; padding:5px 10px; cursor:pointer; white-space:nowrap}
.signout:hover{color:var(--danger); border-color:#e2b8b1; background:var(--danger-wash)}
@media (max-width:760px){.who-role{display:none} .who-name{display:none}}
'''

# ----------------------------------------------------------------------------
# Templates. Page skeletons are Jinja strings; repeated pieces are Python
# helpers so the markup stays in one place.
# ----------------------------------------------------------------------------

BASE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }}</title>
<style>{{ css|safe }}</style>
</head>
<body>

<header class="topbar{{ ' staff' if staff else '' }}">
  <div class="topbar-in">
    <div class="brand">
      <div class="mark">SL</div>
      <div>
        <h1>Smart Library</h1>
        <div class="sub">System Analysis &amp; Design</div>
      </div>
    </div>
    <nav class="tabs" aria-label="Main">
      <a href="/" class="{{ 'active' if tab == 'catalog' else '' }}">Catalog</a>
      <a href="/borrowings" class="{{ 'active' if tab == 'borrowings' else '' }}">My borrowings</a>
      {% if staff %}
      <a href="/desk" class="{{ 'active' if tab == 'desk' else '' }}">Librarian desk</a>
      <a href="/dashboard" class="{{ 'active' if tab == 'dashboard' else '' }}">Dashboard</a>
      {% endif %}
    </nav>
    <div class="topbar-right">
      {% if not staff %}
      <details class="bell-wrap"{{ ' open' if bell_open else '' }}>
        <summary class="bell" aria-label="Notifications">{{ icon('bell', 19)|safe }}{% if notifs %}<span class="bell-count">{{ notifs|length }}</span>{% endif %}</summary>
        <div class="bell-panel">
          <div class="bell-head"><b>Notifications</b><span class="pill neutral">{{ notifs|length }} waiting</span></div>
          {% if notifs %}
          <div class="bell-list">
            {% for n in notifs %}
            <a class="bell-item" href="/borrowings?card={{ n.loan_id }}">
              <span class="bi-ic">{{ icon('book', 15)|safe }}</span>
              <span class="bi-body">
                <span class="bi-t">{{ n.title }} is ready for pickup</span>
                <span class="bi-m">Show pickup number <b class="mono">{{ n.pickup }}</b> at the desk</span>
              </span>
              <span class="bi-go">{{ icon('arrow', 14)|safe }}</span>
            </a>
            {% endfor %}
          </div>
          {% else %}
          <div class="bell-empty">Nothing waiting. When a reserved book comes back, its pickup number appears here.</div>
          {% endif %}
          <div class="bell-foot">A notification clears when the desk marks that pickup number as collected.</div>
        </div>
      </details>
      {% endif %}
      {% if staff %}
      <form class="reader-pick" method="post" action="/reader">
        <label for="readerSelect">View as</label>
        <select id="readerSelect" name="reader" onchange="this.form.submit()">
          {% for r in readers %}<option value="{{ r.id }}"{{ ' selected' if r.id == reader.id else '' }}>{{ r.name }}</option>{% endfor %}
        </select>
        <input type="hidden" name="next" value="{{ here }}">
        <noscript><button class="btn sm" type="submit">Switch</button></noscript>
      </form>
      {% endif %}
      <div class="who{{ ' stack' if staff else '' }}">
        {% if not staff %}<span class="who-role">Reader</span>{% endif %}
        <span class="who-name">{{ account.name }}</span>
        <form method="post" action="/logout"><button class="signout" type="submit">Sign out</button></form>
      </div>
    </div>
  </div>
</header>

<main>
  <div class="wrap">{{ content|safe }}</div>
</main>

<footer>
  <div class="wrap foot">
    <div>Smart Library &middot; course project for System Analysis and Design &middot; Flask + SQLite &middot; data in library.db</div>
    {% if staff %}
    <form method="post" action="/reset" onsubmit="return confirm('Reset the demo data and reseed the database?')">
      <button type="submit">Reset demo data</button>
    </form>
    {% endif %}
  </div>
</footer>

{% if msg %}<div id="toast" class="show auto">{{ icon('check', 16)|safe }}<span>{{ msg }}</span></div>{% endif %}
{{ modal|safe }}
{{ print_sheet|safe }}
</body>
</html>
"""

CATALOG = """
<div class="stack">
  <section class="hero card">
    <div>
      <p class="eyebrow">Reader home</p>
      <h2>Welcome back, {{ first }}</h2>
      <p class="who">{{ reader.program }} &middot; your shelf is built from what you borrowed and opened before, not from what everyone else is reading.</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{{ books_total }}</b><span>Titles</span></div>
      <div class="stat{{ ' alert' if full else '' }}"><b>{{ used }} <span class="of">/ {{ limit }}</span></b><span>Loans used</span></div>
      <div class="stat{{ ' alert' if attention else '' }}"><b>{{ attention }}</b><span>Attention</span></div>
    </div>
  </section>

  {{ banner|safe }}

  <section class="ask">
    <div class="section-head">
      <div>
        <p class="eyebrow">Ask the library</p>
        <h2>What are you in the mood for?</h2>
        <p class="sub">Type it in your own words. The assistant matches the words you use to the shelves, titles, authors and descriptions, then says why each book came up.</p>
      </div>
      <span class="pill neutral">rule based</span>
    </div>
    <form class="ask-form" method="get" action="/">
      <div class="search">
        {{ icon('search', 17)|safe }}
        <input name="ask" type="text" placeholder="a book about AI for beginners" value="{{ ask_text }}" aria-label="Ask for a book">
      </div>
      <button class="btn gold" type="submit">Find books</button>
    </form>
    {% if not ask_text %}
    <div class="ask-try">
      <span>Try</span>
      <a class="chip" href="/?ask=a book about AI for beginners">a book about AI for beginners</a>
      <a class="chip" href="/?ask=something short for the weekend">something short for the weekend</a>
      <a class="chip" href="/?ask=habits and how they work">habits and how they work</a>
    </div>
    {% else %}
    <div class="ask-out">
      <p class="ask-read">{{ icon('spark', 15)|safe }} <span>Read as: {{ ask_parsed }}</span></p>
      {% if ask_rows %}
      <div class="sim-list ask-list">{{ ask_rows|safe }}</div>
      {% else %}
      <p class="ask-none">Nothing in the catalog matched those words.</p>
      {% endif %}
      <details class="how"><summary>How the assistant answers</summary>
        <p>Your request is split into words. A word from a shelf's word list adds <code>10 points</code> to every book on that shelf, and a named topic (AI, habits, startups, space) adds <code>8</code> to books whose title or description mentions it.
        A word that appears in a book's title adds <code>7</code>, in its author <code>14</code>, in its description <code>4</code>. Asking for something short adds <code>6</code> to books under 320 pages, something long adds <code>5</code> to books over 450, and a beginner word adds <code>6</code> to books written as introductions.
        The highest total wins, ties go to the shorter book, and the line under each result is the reason that actually fired for it.</p>
      </details>
    </div>
    {% endif %}
  </section>

  <section class="rec">
    <div class="section-head">
      <div>
        <p class="eyebrow">Personalised</p>
        <h2>Recommended for you</h2>
        <p class="sub">Scored from {{ first }}&#39;s own borrowing and browsing history.</p>
      </div>
      <span class="pill neutral">{{ recs|length }} picks</span>
    </div>
    {{ fb_note|safe }}
    <div class="rec-grid">{{ rec_cards|safe }}</div>
    <details class="how"><summary>How these picks are scored</summary>
      <p>Every book you borrowed adds <code>3 points</code> to its genre, every book you opened adds <code>1.2</code>, and a small bonus goes to recent titles and to copies that are on the shelf right now.
      The catalog is then ranked by score and the top four appear here. No other reader&#39;s data is used, so a new reader still gets a sensible page, and each pick can be explained in one sentence.
      Your thumbs up add <code>4 points</code> to that book and lift its author and genre; a thumbs down hides it and pulls its genre down. The weights are the team&#39;s choice and would be tuned on real borrowing data.</p>
    </details>
  </section>

  <section>
    <form class="toolbar" method="get" action="/">
      <div class="search">
        {{ icon('search', 17)|safe }}
        <input id="search" name="q" type="search" placeholder="Search by title, author or genre" autocomplete="off" aria-label="Search the catalog" value="{{ q }}">
      </div>
      <div class="chips" id="chips">
        {% for g in genre_list %}<a class="chip{{ ' active' if g == genre else '' }}" href="{{ url_with(genre=(none if g == 'All' else g), q=(q or none)) }}">{{ g }}</a>{% endfor %}
      </div>
      <span class="count">{{ shown }} of {{ books_total }} titles</span>
      {% if genre and genre != 'All' %}<input type="hidden" name="genre" value="{{ genre }}">{% endif %}
    </form>
    <p class="limit-note">{{ icon('book', 14)|safe }} <span>You can have <b>{{ limit }} books out at a time</b>. Books with no copy left can be reserved and you join the waiting list.</span></p>
    <div class="grid" style="margin-top:14px">{{ book_cards|safe }}</div>
  </section>
</div>
"""

BORROWINGS = """
<div class="stack">
  <div class="section-head">
    <div>
      <p class="eyebrow">{{ reader.name }}</p>
      <h2>My borrowings</h2>
      <p class="sub">{{ used }} of {{ limit }} loans used &middot; loan period {{ terms }} picked at borrow &middot; late fine is 1% of the book price per day, never more than the price.</p>
    </div>
    <a class="btn ghost" href="/">{{ icon('arrow', 15)|safe }}Back to catalog</a>
  </div>
  {{ groups|safe }}
</div>
"""

DESK = """
<div class="stack"><section class="desk">
  <p class="eyebrow" style="color:var(--gold-soft)">Staff view</p>
  <h2>Librarian desk</h2>
  <p class="sub">The reader shows the pickup card on their phone. Type the number below, check the book and the reader, then hand it over.</p>
  <form class="desk-form" method="get" action="/desk" autocomplete="off">
    <input id="deskInput" name="pickup" placeholder="PU-0000" aria-label="Pickup number" value="{{ term }}">
    <button class="btn gold" type="submit">{{ icon('search', 15)|safe }}Look up</button>
  </form>
  {{ result|safe }}
  <div class="desk-queue">
    <h3>{{ icon('ticket', 15)|safe }}Tickets waiting for pickup<em class="pill neutral">{{ tickets|length }}</em></h3>
    {% if tickets %}
    <div class="qlist">
      {% for t in tickets %}
      <a class="qrow" href="/desk?pickup={{ t.number }}">
        <span class="qn">{{ t.number }}</span>
        <span class="qt">{{ t.title }}{% if t.reserved %} <span class="tag">reserved</span>{% endif %}</span>
        <span class="qr">{{ t.reader }}</span>
      </a>
      {% endfor %}
    </div>
    {% else %}
    <div class="desk-empty">No tickets waiting. Borrow a book from the catalog to create one.</div>
    {% endif %}
  </div>
  {% if queues %}
  <div class="desk-queue">
    <h3>{{ icon('book', 15)|safe }}Reservation queues<em class="pill neutral">{{ queues|length }}</em></h3>
    <div class="qlist">
      {% for qq in queues %}
      <div class="qrow qrow-static">
        <span class="qt">{{ qq.title }}</span>
        <span class="qr">{{ qq.n }} waiting &middot; next: {{ qq.next }}</span>
      </div>
      {% endfor %}
    </div>
    <p class="desk-hint">A returned copy is held for the first person in the queue and appears above as a pickup ticket.</p>
  </div>
  {% endif %}
</section></div>
"""

DASHBOARD = """
<div class="stack"><section class="card dash">
  <div class="dash-head">
    <div>
      <p class="eyebrow">Staff view</p>
      <h2>Dashboard</h2>
      <p class="sub">Live counts from the same SQLite tables the catalog and the desk use. Borrow, return or reserve and the report changes with it.</p>
    </div>
    <span class="pill neutral">{{ total }} loans on record</span>
  </div>
  <div class="kpis">
    <div class="kpi"><b>{{ active }}</b><span>Active loans</span><em>on loan or waiting for pickup</em></div>
    <div class="kpi{{ ' bad' if overdue else '' }}"><b>{{ overdue }}</b><span>Overdue loans</span><em>past the due date</em></div>
    <div class="kpi{{ ' warn' if queue_books else '' }}"><b>{{ queue_books }}</b><span>Books with a waiting list</span><em>readers queued for a copy</em></div>
  </div>
  <div class="dash-grid">
    <section class="dpanel">
      <h3>{{ icon('chart', 16)|safe }}Loans by genre</h3>
      <p class="dnote">Every loan on record, most borrowed first.</p>
      <div class="gbars">
        {% for g in genres %}
        <div class="gb-row">
          <span class="gb-name">{{ g.genre }}</span>
          <span class="gb-track"><i style="width:{{ g.pct }}%"></i></span>
          <span class="gb-n">{{ g.n }}</span>
        </div>
        {% endfor %}
      </div>
    </section>
    <section class="dpanel">
      <h3>{{ icon('book', 16)|safe }}Busiest readers</h3>
      <p class="dnote">Ranked by loans on record.</p>
      <div class="rlist">
        {% for it in readers %}
        <div class="r-row">
          <span class="r-rank">{{ loop.index }}</span>
          <span class="r-av">{{ it.reader.avatar }}</span>
          <span class="r-who"><b>{{ it.reader.name }}</b><em>{{ it.reader.program }}</em>
            <span class="r-bar"><i style="width:{{ it.pct }}%"></i></span></span>
          <span class="r-n">{{ it.total }}<em>{{ it.active }} out</em></span>
        </div>
        {% endfor %}
      </div>
    </section>
  </div>
  <p class="dash-foot">{{ icon('info', 14)|safe }}<span>Every number here is a SQL aggregate over the same tables the other pages read, so nothing can drift from what the rest of the app shows.</span></p>
</section></div>
"""


# ---------------------------------------------------------------------------
# Component helpers
# ---------------------------------------------------------------------------

def chip(av, queue):
    if av == 0:
        return ('out', ('Queue %d' % queue) if queue else '0 copies')
    if av == 1:
        return ('low', '1 copy left')
    return ('in', '%d copies' % av)


def book_action(b, r, cls=''):
    """One place decides what a book's button says and where it points."""
    c = (' ' + cls) if cls else ''
    av = available_of(b['id'])
    held = q("SELECT 1 FROM loans WHERE reader_id = ? AND book_id = ? AND status <> 'returned'",
             (r['id'], b['id']), one=True)
    res = q("SELECT * FROM reservations WHERE reader_id = ? AND book_id = ? AND status IN ('waiting','ready')",
            (r['id'], b['id']), one=True)
    if held:
        return '<button class="btn%s ghost" disabled>On your shelf</button>' % c
    if res:
        pos = queue_position(res)
        return '<button class="btn%s ghost" disabled>Reserved%s</button>' % (
            c, (' &middot; #%d' % pos) if pos else '')
    if av > 0:
        return '<a class="btn%s" href="%s">Borrow</a>' % (c, url_with(borrow=b['id']))
    return ('<form method="post" action="/reserve/%s" style="display:contents">'
            '<input type="hidden" name="next" value="%s">'
            '<button class="btn%s gold" type="submit">Reserve</button></form>'
            % (b['id'], html.escape(here_url()), c))


def rec_card(rec, r):
    b = rec['book']
    fb = feedback_map(r['id']).get(b['id'])
    open_href = url_with(book=b['id'])
    return (
        '<article class="rec-card">' + cover_html(b, href=open_href) +
        '<div class="rec-body">'
        '<div class="rt"><a href="' + open_href + '">' + html.escape(b['title']) + '</a></div>'
        '<div class="ra">' + html.escape(b['author']) + '</div>'
        '<div class="reason">' + icon('spark', 13) + '<span>' + html.escape(rec['reason']) + '</span></div>'
        '<div class="match"><div class="bar"><i style="width:%d%%"></i></div><span>%d%% match</span></div>' % (rec['match'], rec['match']) +
        '<div class="rec-foot">' + book_action(b, r, 'sm gold') +
        feedback_button(b, 'up', fb) + feedback_button(b, 'down', fb) +
        '</div></div></article>')


def feedback_button(b, direction, current):
    on = ' on ' + direction if current == direction else ''
    label = 'More like this' if direction == 'up' else 'Not for me'
    return ('<form method="post" action="/feedback" class="fb-form">'
            '<input type="hidden" name="book_id" value="%s">'
            '<input type="hidden" name="value" value="%s">'
            '<input type="hidden" name="next" value="%s">'
            '<button type="submit" class="fb-btn%s" title="%s" aria-label="%s" aria-pressed="%s">%s</button>'
            '</form>' % (b['id'], direction, here_url(), on, label, label,
                         'true' if current == direction else 'false',
                         icon('thumbUp' if direction == 'up' else 'thumbDown', 15)))


def book_card(b, r):
    av = available_of(b['id'])
    kind, text = chip(av, len(waiting_queue(b['id'])))
    open_href = url_with(book=b['id'])
    return ('<article class="book" data-book="%s">' % b['id'] + cover_html(b, href=open_href) +
            '<div class="bmeta">'
            '<div class="btitle"><a href="' + open_href + '">' + html.escape(b['title']) + '</a></div>'
            '<div class="bauthor">' + html.escape(b['author']) + '</div>'
            '<div class="brow"><span class="price">EGP %d</span><span class="avail %s">%s</span></div>'
            '</div>' % (b['price'], kind, text) +
            book_action(b, r, 'block') + '</article>')


def status_pill(loan):
    if loan['status'] == 'awaiting':
        return '<span class="pill warn">Awaiting pickup</span>'
    if loan['status'] == 'returned':
        return '<span class="pill neutral">Returned</span>'
    d = days_until(loan['due_on'])
    if d < 0:
        return '<span class="pill bad">%d day%s overdue</span>' % (-d, '' if d == -1 else 's')
    if d == 0:
        return '<span class="pill warn">Due today</span>'
    if d <= 3:
        return '<span class="pill warn">%d day%s left</span>' % (d, '' if d == 1 else 's')
    return '<span class="pill ok">%d days left</span>' % d


def loan_row(loan):
    b = book(loan['book_id'])
    d = days_until(loan['due_on'])
    fine = fine_of(loan)
    cls = ''
    if loan['status'] == 'collected':
        cls = ' is-overdue' if d < 0 else (' is-soon' if d <= 3 else '')
    tag = ' <span class="tag">reserved copy</span>' if loan['from_reservation'] else ''
    meta = ['<span>%s</span>' % html.escape(b['author']),
            '<span>Pickup <b class="mono">%s</b></span>' % html.escape(ticket_number(loan['id']))]
    meta.append('<span>Due <b>%s</b> &middot; %s loan</span>' % (fmt_date(loan['due_on']), term_label(loan['days'])))
    if loan['status'] == 'returned':
        meta.append('<span>Returned <b>%s</b></span>' % fmt_date(loan['returned_on'] or loan['due_on']))
    if fine:
        meta.append('<span class="fine">Late fine <b>EGP %d</b></span>' % fine)
    if loan['status'] == 'returned' and loan['fine_paid']:
        meta.append('<span>Fine paid <b>EGP %d</b></span>' % loan['fine_paid'])

    if loan['status'] == 'awaiting':
        actions = '<a class="btn sm gold" href="%s">%sPickup card</a>' % (
            url_with(card=loan['id']), icon('ticket', 14))
    elif loan['status'] == 'collected':
        actions = ('<a class="btn sm ghost" href="%s">%sCard</a>' % (url_with(card=loan['id']), icon('ticket', 14)) +
                   '<a class="btn sm danger" href="%s">Return</a>' % url_with(**{'return': loan['id']}))
    else:
        actions = '<a class="btn sm ghost" href="%s">Borrow again</a>' % url_with(borrow=b['id'])

    return ('<article class="loan%s">' % cls + cover_html(b) +
            '<div><div class="lt">' + html.escape(b['title']) + tag + '</div>'
            '<div class="lm">' + ''.join(meta) + '</div></div>'
            '<div class="lact">' + status_pill(loan) + actions + '</div></article>')


def ticket_number(loan_id):
    t = ticket_for(loan_id)
    return t['number'] if t else 'PU----'


def reservation_row(res, pos, qlen):
    b = book(res['book_id'])
    return ('<article class="loan is-reserved">' + cover_html(b) +
            '<div><div class="lt">' + html.escape(b['title']) + '</div>'
            '<div class="lm"><span>' + html.escape(b['author']) + '</span>'
            '<span>Position <b>#%d</b> of %d in the queue</span>' % (pos, qlen) +
            '<span>Reserved <b>%s</b></span></div></div>' % fmt_date(res['created_at'][:10]) +
            '<div class="lact"><span class="pill warn">Waiting &middot; #%d</span>' % pos +
            '<form method="post" action="/reservation/cancel">'
            '<input type="hidden" name="reservation_id" value="%d">' % res['id'] +
            '<input type="hidden" name="next" value="%s">' % here_url() +
            '<button class="btn sm danger" type="submit">Cancel</button></form></div></article>')


def ticket_html(loan, ticket):
    b = book(loan['book_id'])
    r = reader(loan['reader_id'])
    return (
        '<div class="ticket">'
        '<div class="tk-top"><div class="tk-brand">Smart Library<span>Pickup pass</span></div>'
        '<div class="tk-qr">' + qr_svg(ticket['number']) + '</div></div>'
        '<div class="tk-num"><span>Pickup number</span><strong>' + html.escape(ticket['number']) + '</strong></div>'
        '<div class="tk-book"><div class="t1">' + html.escape(b['title']) + '</div>'
        '<div class="t2">' + html.escape(b['author']) + '</div></div>'
        '<div class="tk-dash"></div>'
        '<div class="tk-meta">'
        '<div><span>Reader</span><b>' + html.escape(r['name']) + '</b></div>'
        '<div><span>Due back</span><b>' + fmt_date(loan['due_on']) + '</b></div>'
        '<div><span>Period</span><b>' + html.escape(term_label(loan['days'])) + '</b></div>'
        '</div>'
        '<div class="tk-note">' + icon('ticket', 15) +
        '<span>Show this card at the library desk. The librarian types the pickup number and hands you the book.</span>'
        '</div></div>')


def qr_svg(seed):
    N = 21
    h = hash_of(seed)
    cells = []

    def rnd():
        nonlocal h
        h = (h * 1103515245 + 12345) & 0xFFFFFFFF
        return h / 4294967296.0

    for y in range(N):
        for x in range(N):
            in_finder = (x < 8 and y < 8) or (x > N - 9 and y < 8) or (x < 8 and y > N - 9)
            if in_finder:
                continue
            if rnd() > 0.52:
                cells.append('<rect x="%d" y="%d" width="1" height="1"/>' % (x, y))

    def finder(ox, oy):
        return ('<rect x="%d.5" y="%d.5" width="7" height="7" fill="none" stroke="#0d2b26" stroke-width="1"/>'
                '<rect x="%d" y="%d" width="3" height="3"/>' % (ox, oy, ox + 2, oy + 2))

    return ('<svg width="62" height="62" viewBox="0 0 21 21" fill="#0d2b26" aria-hidden="true">' +
            ''.join(cells) + finder(0, 0) + finder(14, 0) + finder(0, 14) + '</svg>')


LOGIN = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sign in - Smart Library</title>
<style>{{ css|safe }}</style>
</head>
<body class="login-body">
<main class="login-main">
  <section class="login-card">
    <div class="brand login-brand">
      <div class="mark">SL</div>
      <div>
        <h1>Smart Library</h1>
        <div class="sub">System Analysis &amp; Design</div>
      </div>
    </div>
    <h2>Sign in</h2>
    <p class="login-sub">The catalog, your loans and the librarian desk are only open to signed-in accounts.</p>
    {% if error %}<div class="login-error">{{ error }}</div>{% endif %}
    {% if msg %}<div class="login-note">{{ msg }}</div>{% endif %}
    <form method="post" action="/login" class="login-form">
      <label class="field"><span>Username</span>
        <input name="username" value="{{ username }}" autocomplete="username" autofocus required></label>
      <label class="field"><span>Password</span>
        <input name="password" type="password" autocomplete="current-password" required></label>
      <input type="hidden" name="next" value="{{ next }}">
      <button class="btn gold login-btn" type="submit">Sign in</button>
    </form>
    <div class="login-demo">
      <b>Demo accounts</b>
      <div class="demo-row"><span>Reader</span><code>youssef / library123</code></div>
      <div class="demo-row"><span>Reader</span><code>mariam / library123</code></div>
      <div class="demo-row"><span>Librarian</span><code>hala / staff123</code></div>
      <p>Omar and Nour also sign in as readers, same password as Youssef.</p>
    </div>
  </section>
</main>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Modals (server rendered overlays, same markup as before)
# ---------------------------------------------------------------------------

def borrow_modal(b, r):
    av = available_of(b['id'])
    used = loans_used(r['id'])
    sug = suggest_term(b['pages'])
    est = reading_days(b['pages'])
    opts = ''
    for days, label in LOAN_TERMS:
        tag = '<span class="term-tag">suggested</span>' if days == sug else ''
        opts += ('<label class="term"><input type="radio" name="days" value="%d"%s>'
                 '<span class="term-in"><b>%s%s</b><em>due %s</em></span></label>'
                 % (days, ' checked' if days == sug else '', label, tag,
                    fmt_date(iso(date.today() + timedelta(days=days)))))
    return ('<div class="overlay"><div class="panel" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="borrow-body">' + cover_html(b) +
            '<div class="bb-detail">'
            '<p class="eyebrow">Borrow a book</p>'
            '<h3>' + html.escape(b['title']) + '</h3>'
            '<div class="byline">' + html.escape(b['author']) + ' &middot; ' + html.escape(b['genre']) +
            ' &middot; %d</div>' % b['year'] +
            '<p class="blurb">' + html.escape(b['blurb']) + '</p>'
            '<div class="facts">'
            '<div class="fact"><span>Book price</span><b>EGP %d</b></div>' % b['price'] +
            '<div class="fact"><span>Late fine</span><b>1%% / day</b></div>'
            '<div class="fact"><span>Copies on shelf</span><b>%d of %d</b></div>' % (av, b['copies']) +
            '<div class="fact"><span>Your loans</span><b>%d of %d</b></div>' % (used, LOAN_LIMIT) +
            '</div>'
            '<form method="post" action="/borrow/' + b['id'] + '" class="borrow-form">'
            '<input type="hidden" name="next" value="' + here_url() + '">'
            '<div class="terms">'
            '<span class="terms-label">Loan period</span>'
            '<div class="term-opts">' + opts + '</div>'
            '<p class="term-note">' + icon('clock', 14) +
            ' Suggested <b>%s</b>: %d pages is about %d days at %d pages a day, plus one spare day.'
            % (term_label(sug), b['pages'], est, PAGES_PER_DAY) +
            '</p>'
            '</div>'
            '<div class="bb-actions">'
            '<button class="btn gold" type="submit">' + icon('check', 15) + 'Confirm borrow</button>'
            '<a class="btn ghost" href="' + here_url() + '">Cancel</a>'
            '</div>'
            '</form>'
            '<div class="note-line">' + icon('info', 15) +
            '<span>Borrowing is free. The price is the book&#39;s value if it is lost or damaged, '
            'and it is the cap on any late fine.</span></div>'
            '</div></div></div></div>')


def limit_modal(r):
    held = q("SELECT * FROM loans WHERE reader_id = ? AND status <> 'returned' ORDER BY due_on", (r['id'],))
    rows = ''.join('<div class="stop-row"><span class="sr-t">%s</span><span class="sr-m">%s</span></div>'
                   % (html.escape(book(l['book_id'])['title']),
                      'waiting for pickup' if l['status'] == 'awaiting' else 'due ' + fmt_date(l['due_on']))
                   for l in held)
    return ('<div class="overlay"><div class="panel" style="max-width:520px" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="stop-body">'
            '<div class="stop-icon">' + icon('warn', 22) + '</div>'
            '<p class="eyebrow">Borrowing limit</p>'
            '<h3>You already have %d books out</h3>' % len(held) +
            '<p class="stop-text">The limit is <b>%d books at a time</b>, counting books on loan and books '
            'waiting for pickup. Return one of these first, then borrow again.</p>' % LOAN_LIMIT +
            '<div class="stop-list">' + rows + '</div>'
            '<div class="bb-actions"><a class="btn gold" href="/borrowings">Go to My borrowings</a>'
            '<a class="btn ghost" href="' + here_url() + '">Close</a></div>'
            '</div></div></div>')


def card_modal(loan):
    t = ticket_for(loan['id'])
    if not t:
        return ''
    return ('<div class="overlay"><div class="panel" style="max-width:540px" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="ticket-wrap">' + ticket_html(loan, t) +
            '<div class="tk-actions">'
            '<button class="btn gold" type="button" onclick="window.print()">' + icon('print', 15) + 'Print card</button>'
            '<a class="btn ghost" href="' + here_url() + '">Done</a>'
            '</div>'
            '<p class="small muted" style="text-align:center;max-width:34ch">Saved under My borrowings. '
            'Show the number at the desk and the librarian marks the book as collected.</p>'
            '</div></div></div>')


def return_modal(loan):
    b = book(loan['book_id'])
    fine = fine_of(loan)
    late = -days_until(loan['due_on'])
    label = ('Return and pay EGP %d' % fine) if fine else 'Return book'
    return ('<div class="overlay"><div class="panel" style="max-width:520px" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="stop-body">'
            '<p class="eyebrow">Return a book</p>'
            '<h3>' + html.escape(b['title']) + '</h3>'
            '<div class="byline" style="font-size:.85rem;color:var(--ink-soft)">' + html.escape(b['author']) + '</div>'
            '<div class="facts" style="margin-top:16px">'
            '<div class="fact"><span>Due back</span><b>' + fmt_date(loan['due_on']) + '</b></div>'
            '<div class="fact"><span>Days late</span><b>%d</b></div>' % (late if late > 0 else 0) +
            '<div class="fact"><span>Book price</span><b>EGP %d</b></div>' % b['price'] +
            '<div class="fact"><span>Late fine</span><b>%s</b></div>' % (('EGP %d' % fine) if fine else 'None') +
            '</div>'
            '<div class="note-line">' + icon('info', 15) +
            '<span>Fine is 1%% of the book price for every day late, never more than the price itself '
            '(EGP %d).</span></div>' % b['price'] +
            '<form method="post" action="/return/%d" class="bb-actions">' % loan['id'] +
            '<input type="hidden" name="next" value="' + here_url() + '">'
            '<button class="btn %s" type="submit">' % ('danger' if fine else 'gold') +
            icon('check', 15) + label + '</button>'
            '<a class="btn ghost" href="' + here_url() + '">Cancel</a></form>'
            '</div></div></div>')


def ask_row(item, r):
    """One assistant result: the book, the reason it matched, and the action button."""
    b = item['book']
    open_href = url_with(book=b['id'])
    return ('<article class="sim-row">' + cover_html(b, href=open_href) +
            '<div class="sim-body">'
            '<div class="sim-t"><a href="' + open_href + '">' + html.escape(b['title']) + '</a></div>'
            '<div class="sim-a">' + html.escape(b['author']) + ' &middot; ' + html.escape(b['genre']) +
            ' &middot; %d pages</div>' % b['pages'] +
            '<div class="sim-w">' + item['why'] + '</div>'
            '</div>' + book_action(b, r, 'sm') + '</article>')


def reserve_modal(res):
    b = book(res['book_id'])
    pos = queue_position(res)
    qlen = len(waiting_queue(b['id']))
    head = ('You are first in the queue' if pos == 1 else 'You are #%d in the queue' % pos)
    return ('<div class="overlay"><div class="panel" style="max-width:520px" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="stop-body">'
            '<div class="stop-icon ok">' + icon('book', 20) + '</div>'
            '<p class="eyebrow">Reserved</p>'
            '<h3>' + head + '</h3>'
            '<p class="stop-text">' + html.escape(b['title']) +
            ' has no copy on the shelf right now. You joined its waiting list.</p>'
            '<div class="facts" style="margin-top:16px">'
            '<div class="fact"><span>Copies</span><b>%d of %d out</b></div>' % (b['copies'], b['copies']) +
            '<div class="fact"><span>Waiting list</span><b>%d reader%s</b></div>' % (qlen, '' if qlen == 1 else 's') +
            '<div class="fact"><span>Your position</span><b>#%d</b></div>' % pos +
            '<div class="fact"><span>Book price</span><b>EGP %d</b></div>' % b['price'] +
            '</div>'
            '<div class="note-line">' + icon('info', 15) +
            '<span>When a copy comes back it is held for the first person in the queue, and that reader '
            'gets a pickup card. You can cancel the reservation from My borrowings.</span></div>'
            '<div class="bb-actions"><a class="btn gold" href="/borrowings">My borrowings</a>'
            '<a class="btn ghost" href="' + here_url() + '">Done</a></div>'
            '</div></div></div>')


def book_modal(b, r):
    av = available_of(b['id'])
    queue = len(waiting_queue(b['id']))
    sim = similar_to(b, 3)
    rows = ''
    for it in sim:
        sb = it['book']
        sav = available_of(sb['id'])
        open_href = url_with(book=sb['id'])
        rows += ('<article class="sim-row">' + cover_html(sb, href=open_href) +
                 '<div class="sim-body">'
                 '<div class="sim-t"><a href="' + open_href + '">' + html.escape(sb['title']) + '</a></div>'
                 '<div class="sim-a">' + html.escape(sb['author']) + '</div>'
                 '<div class="sim-w">' + it['why'] + ' &middot; ' +
                 (('%d on shelf' % sav) if sav > 0 else 'no copy left') + '</div>'
                 '</div>' + book_action(sb, r, 'sm') + '</article>')
    queue_line = ''
    if queue:
        queue_line = ('<p class="limit-note">' + icon('clock', 14) +
                      ' <span>%d reader%s waiting for this book.</span></p>'
                      % (queue, '' if queue == 1 else 's'))
    return ('<div class="overlay"><div class="panel" role="dialog" aria-modal="true">'
            '<a class="x" href="' + here_url() + '" aria-label="Close">' + icon('close', 15) + '</a>'
            '<div class="detail">'
            '<div class="detail-cover">' + cover_html(b) + '</div>'
            '<div class="detail-body">'
            '<p class="eyebrow">' + html.escape(b['genre']) + ' &middot; %d</p>' % b['year'] +
            '<h3>' + html.escape(b['title']) + '</h3>'
            '<div class="byline">' + html.escape(b['author']) + '</div>'
            '<p class="blurb">' + html.escape(b['blurb']) + '</p>'
            '<p class="why-line">' + icon('spark', 15) +
            '<span><b>Why this suits you:</b> ' + html.escape(why_suits(b, r)) + '</span></p>'
            '<div class="facts">'
            '<div class="fact"><span>Pages</span><b>%d</b></div>' % b['pages'] +
            '<div class="fact"><span>Reading time</span><b>about %d days</b></div>' % reading_days(b['pages']) +
            '<div class="fact"><span>Book price</span><b>EGP %d</b></div>' % b['price'] +
            '<div class="fact"><span>Copies on shelf</span><b>%d of %d</b></div>' % (av, b['copies']) +
            '<div class="fact"><span>Loan period</span><b>' + TERM_RANGE + '</b></div>' +
            '<div class="fact"><span>Late fine</span><b>1% / day, capped</b></div>'
            '</div>' + queue_line +
            '<div class="bb-actions">' + book_action(b, r, '') +
            '<a class="btn ghost" href="' + here_url() + '">Close</a></div>'
            '</div></div>'
            '<div class="similar">'
            '<div class="sim-head"><h4>Similar books</h4>'
            '<span class="sim-sub">Same genre first, then the closest by the same scoring idea.</span></div>'
            '<div class="sim-list">' + rows + '</div>'
            '</div></div></div>')


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

def url_with(**kw):
    """Current page URL with its filters kept and new parameters added."""
    params = {}
    if request.args.get('q'):
        params['q'] = request.args['q']
    if request.args.get('genre') and request.args['genre'] != 'All':
        params['genre'] = request.args['genre']
    if request.path == '/' and request.args.get('ask'):
        params['ask'] = request.args['ask']
    if request.path == '/desk' and request.args.get('pickup'):
        params['pickup'] = request.args['pickup']
    for k, v in kw.items():
        if v is None or v == '':
            params.pop(k, None)
        else:
            params[k] = v
    from urllib.parse import urlencode
    qs = urlencode(params)
    return request.path + ('?' + qs if qs else '')


def here_url():
    return url_with()


def safe_next(default='/'):
    n = request.values.get('next') or default
    if not n.startswith('/') or n.startswith('//'):
        return default
    return n


def with_msg(url, text):
    from urllib.parse import urlencode
    sep = '&' if '?' in url else '?'
    return url + sep + urlencode({'msg': text})


# ---------------------------------------------------------------------------
# Page rendering
# ---------------------------------------------------------------------------

def render_page(title, tab, content, modal='', print_sheet=''):
    r = current_reader()
    notifs = []
    for n in notifications_for(r['id']):
        b = book(n['book_id'])
        notifs.append({'loan_id': n['loan_id'], 'pickup': n['pickup'], 'title': b['title']})
    return render_template_string(
        BASE, title=title, tab=tab, content=content, css=CSS, icon=icon,
        reader=r, readers=all_readers(), notifs=notifs,
        staff=is_staff(), account=current_account(),
        msg=request.args.get('msg'), modal=modal, print_sheet=print_sheet,
        here=here_url(), bell_open=bool(request.args.get('bell')))


# ---------------------------------------------------------------------------
# Sign in. The session holds the account id; every other page needs it.
# ---------------------------------------------------------------------------

OPEN_PATHS = ('/login',)


@app.before_request
def require_login():
    """Nothing except the sign-in page is reachable without an account."""
    if request.path in OPEN_PATHS:
        return None
    if current_account() is None:
        if request.method == 'GET':
            target = request.full_path.rstrip('?') or '/'
            return redirect('/login?next=' + quote(target))
        return redirect('/login')
    return None


def staff_only():
    """Readers get sent back to the catalog from the staff pages."""
    if is_staff():
        return None
    return redirect(with_msg('/', 'The librarian desk and the dashboard need a staff account.'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_account() is not None:
        return redirect('/')
    error = ''
    username = ''
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        acc = q('SELECT * FROM accounts WHERE username = ?', (username,), one=True)
        if acc and check_password_hash(acc['password_hash'], password):
            session.clear()
            session['account'] = acc['id']
            if acc['role'] == 'reader':
                session['view_reader'] = acc['reader_id']
            return redirect(safe_next('/'))
        error = 'That username and password do not match an account.'
    return render_template_string(LOGIN, css=CSS, error=error, username=username,
                                  msg=request.args.get('msg'), next=safe_next('/'))


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect('/login')


def banner_html(r):
    mine = [l for l in q("SELECT * FROM loans WHERE reader_id = ? AND status = 'collected'", (r['id'],))]
    overdue = sorted([l for l in mine if days_until(l['due_on']) < 0], key=lambda l: l['due_on'])
    soon = sorted([l for l in mine if 0 <= days_until(l['due_on']) <= 3], key=lambda l: l['due_on'])
    if overdue:
        loan = overdue[0]
        b = book(loan['book_id'])
        d = -days_until(loan['due_on'])
        fine = fine_of(loan)
        extra = (' Late fine so far <b>EGP %d</b>.' % fine) if fine else ''
        more = (' %d more loan%s due this week.' % (len(soon), '' if len(soon) == 1 else 's')) if soon else ''
        return ('<div class="banner danger"><span class="dot"></span><div><b>%s</b> was due %d day%s ago.%s '
                'Bring it to the desk to clear the loan.%s</div><a href="/borrowings">My borrowings</a></div>'
                % (html.escape(b['title']), d, '' if d == 1 else 's', extra, more))
    if soon:
        loan = soon[0]
        b = book(loan['book_id'])
        d = days_until(loan['due_on'])
        when = 'today' if d == 0 else ('in %d day%s' % (d, '' if d == 1 else 's'))
        more = (' You have %d loans due this week.' % len(soon)) if len(soon) > 1 else ''
        return ('<div class="banner warn"><span class="dot"></span><div><b>%s</b> is due %s (%s).%s</div>'
                '<a href="/borrowings">My borrowings</a></div>'
                % (html.escape(b['title']), when, fmt_date(loan['due_on']), more))
    return ''


def feedback_note(r):
    fb = feedback_map(r['id'])
    ups = [book(i) for i, v in fb.items() if v == 'up']
    downs = [book(i) for i, v in fb.items() if v == 'down']
    if not ups and not downs:
        return ('<p class="fb-hint">' + icon('thumbUp', 13) +
                '<span>Use the thumbs on a pick to tune this list. It is stored for this reader only.</span></p>')
    tags = ''.join('<span class="tag up">Liked &middot; %s</span>' % html.escape(b['title']) for b in ups if b)
    tags += ''.join('<span class="tag down">Hidden &middot; %s</span>' % html.escape(b['title']) for b in downs if b)
    return ('<div class="fb-note">' + tags +
            '<form method="post" action="/feedback/clear" style="display:inline">'
            '<input type="hidden" name="next" value="' + here_url() + '">'
            '<button type="submit" class="linkbtn">Clear feedback</button></form></div>')


def desk_result(term):
    if not term:
        return ''
    loan = q('SELECT * FROM loans WHERE id = (SELECT loan_id FROM pickup_tickets WHERE number = ?)',
             (term.upper(),), one=True)
    if not loan:
        return ('<div class="desk-result"><div class="dcard"><div>'
                '<div class="dl">Pickup number</div><div class="dnum">%s</div>'
                '<div class="dv" style="font-size:.95rem;color:rgba(244,236,221,.75);margin-top:6px">'
                'No open ticket with that number. Check the card and try again.</div>'
                '</div></div></div>' % html.escape(term.upper()))
    b = book(loan['book_id'])
    r = reader(loan['reader_id'])
    if loan['status'] == 'awaiting':
        action = ('<form method="post" action="/desk/collect">'
                  '<input type="hidden" name="loan_id" value="%d">' % loan['id'] +
                  '<input type="hidden" name="pickup" value="%s">' % term.upper() +
                  '<input type="hidden" name="next" value="%s">' % here_url() +
                  '<button class="btn gold" type="submit">' + icon('check', 15) +
                  'Mark as collected</button></form>')
    elif loan['status'] == 'collected':
        action = '<span class="pill ok">Already collected</span>'
    else:
        action = '<span class="pill neutral">Already returned</span>'
    note = ''
    if loan['from_reservation']:
        note = ('<div class="dnote">' + icon('info', 13) +
                ' Held from the reservation queue: this copy was set aside for this reader when it came back.</div>')
    return ('<div class="desk-result"><div class="dcard"><div>'
            '<div class="dl">Pickup number</div><div class="dnum">%s</div>' % html.escape(term.upper()) +
            '<div class="dgrid">'
            '<div><div class="dl">Book</div><div class="dv">%s</div></div>' % html.escape(b['title']) +
            '<div><div class="dl">Reader</div><div class="dv">%s</div></div>' % html.escape(r['name']) +
            '<div><div class="dl">Due back</div><div class="dv">%s</div></div>' % fmt_date(loan['due_on']) +
            '</div>' + note + '</div><div>' + action + '</div></div></div>')


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/')
def catalog():
    r = current_reader()
    qtext = (request.args.get('q') or '').strip()
    genre = request.args.get('genre') or 'All'
    if genre not in GENRES + ['All']:
        genre = 'All'

    books = all_books()
    shown = [b for b in books
             if (genre == 'All' or b['genre'] == genre)
             and (not qtext or qtext.lower() in (b['title'] + ' ' + b['author'] + ' ' + b['genre']).lower())]

    mine = q("SELECT * FROM loans WHERE reader_id = ?", (r['id'],))
    used = loans_used(r['id'])
    due_soon = len([l for l in mine if l['status'] == 'collected' and 0 <= days_until(l['due_on']) <= 3])
    overdue_n = len([l for l in mine if l['status'] == 'collected' and days_until(l['due_on']) < 0])
    recs = recommendations(r, 4)

    ask_text = (request.args.get('ask') or '').strip()
    ask_rows = ''
    ask_parsed = ''
    if ask_text:
        found, ask_parsed = ask_books(ask_text, r)
        if found:
            ask_rows = ''.join(ask_row(x, r) for x in found)

    content = render_template_string(
        CATALOG, reader=r, first=r['name'].split(' ')[0], books_total=len(books),
        used=used, limit=LOAN_LIMIT, attention=overdue_n + due_soon,
        full=used >= LOAN_LIMIT, banner=banner_html(r),
        recs=recs, rec_cards=''.join(rec_card(x, r) for x in recs),
        fb_note=feedback_note(r), q=qtext, genre=genre,
        ask_text=ask_text, ask_rows=ask_rows, ask_parsed=ask_parsed,
        genre_list=['All'] + GENRES, shown=len(shown),
        book_cards=''.join(book_card(b, r) for b in shown),
        icon=icon, url_with=url_with)

    modal = ''
    print_sheet = ''
    if request.args.get('book'):
        b = book(request.args['book'])
        if b:
            modal = book_modal(b, r)
    elif request.args.get('borrow'):
        b = book(request.args['borrow'])
        if b:
            if loans_used(r['id']) >= LOAN_LIMIT:
                modal = limit_modal(r)
            elif available_of(b['id']) <= 0:
                modal = ''
            else:
                modal = borrow_modal(b, r)
    elif request.args.get('limit'):
        modal = limit_modal(r)
    elif request.args.get('card'):
        loan = q('SELECT * FROM loans WHERE id = ?', (request.args['card'],), one=True)
        if loan:
            modal = card_modal(loan)
            t = ticket_for(loan['id'])
            if t:
                print_sheet = ('<div id="print-sheet">' + ticket_html(loan, t) +
                               '<div class="print-note">Smart Library &middot; show this card at the library desk '
                               '&middot; due back ' + fmt_date(loan['due_on']) + '</div></div>')
    elif request.args.get('reserved'):
        res = q('SELECT * FROM reservations WHERE id = ?', (request.args['reserved'],), one=True)
        if res:
            modal = reserve_modal(res)

    return render_page('Smart Library - Catalog', 'catalog', content, modal, print_sheet)


@app.route('/borrowings')
def borrowings():
    r = current_reader()
    mine = sorted(q('SELECT * FROM loans WHERE reader_id = ?', (r['id'],)), key=lambda l: l['due_on'])
    awaiting = [l for l in mine if l['status'] == 'awaiting']
    on_loan = [l for l in mine if l['status'] == 'collected']
    returned = [l for l in mine if l['status'] == 'returned']
    reserved = [x for x in my_reservations(r['id']) if x['status'] == 'waiting']

    def group(title, items, empty_text, renderer):
        body = ''.join(renderer(x) for x in items) if items else (
            '<div class="empty" style="padding:16px 20px"><p class="small">%s</p></div>' % empty_text)
        return ('<section class="bgroup"><h3>%s<em>%d</em></h3>%s</section>' % (title, len(items), body))

    groups = group('Waiting for pickup', awaiting,
                   'Nothing waiting. Borrow a book and the pickup number appears here.', loan_row)
    groups += group('On loan', on_loan, 'No books on loan right now.', loan_row)
    groups += group('Reservations', reserved,
                    'No reservations. Reserve a book that has no copy left and you join its waiting list.',
                    lambda res: reservation_row(res, queue_position(res), len(waiting_queue(res['book_id']))))
    if returned:
        groups += group('Returned', returned, '', loan_row)

    content = render_template_string(BORROWINGS, reader=r, used=loans_used(r['id']),
                                     limit=LOAN_LIMIT, terms=TERM_RANGE, groups=groups, icon=icon)

    modal = ''
    print_sheet = ''
    if request.args.get('card'):
        loan = q('SELECT * FROM loans WHERE id = ?', (request.args['card'],), one=True)
        if loan:
            modal = card_modal(loan)
            t = ticket_for(loan['id'])
            if t:
                print_sheet = ('<div id="print-sheet">' + ticket_html(loan, t) +
                               '<div class="print-note">Smart Library &middot; show this card at the library desk '
                               '&middot; due back ' + fmt_date(loan['due_on']) + '</div></div>')
    elif request.args.get('return'):
        loan = q('SELECT * FROM loans WHERE id = ?', (request.args['return'],), one=True)
        if loan and loan['status'] == 'collected':
            modal = return_modal(loan)

    return render_page('Smart Library - My borrowings', 'borrowings', content, modal, print_sheet)


@app.route('/desk')
def desk():
    blocked = staff_only()
    if blocked:
        return blocked
    term = (request.args.get('pickup') or '').strip()
    rows = q("SELECT l.*, t.number AS number, t.id AS ticket_id FROM loans l "
             "JOIN pickup_tickets t ON t.loan_id = l.id WHERE l.status = 'awaiting' "
             "ORDER BY l.borrowed_on")
    tickets = [{'number': x['number'], 'title': book(x['book_id'])['title'],
                'reader': reader(x['reader_id'])['name'],
                'reserved': bool(x['from_reservation'])} for x in rows]
    queues = []
    for item in all_waiting_queues():
        queues.append({'title': item['book']['title'],
                       'n': len(item['queue']),
                       'next': reader(item['queue'][0]['reader_id'])['name']})
    content = render_template_string(DESK, term=term, result=desk_result(term),
                                     tickets=tickets, queues=queues, icon=icon)
    return render_page('Smart Library - Librarian desk', 'desk', content)


@app.route('/dashboard')
def dashboard():
    blocked = staff_only()
    if blocked:
        return blocked
    d = dashboard_data()
    max_g = d['genres'][0]['n'] if d['genres'] else 1
    for g in d['genres']:
        g['pct'] = int(round(g['n'] * 100.0 / max_g))
    max_r = max([x['total'] for x in d['readers']] or [1]) or 1
    for x in d['readers']:
        x['pct'] = int(round(x['total'] * 100.0 / max_r))
    content = render_template_string(DASHBOARD, icon=icon, **d)
    return render_page('Smart Library - Dashboard', 'dashboard', content)


# ---------------------------------------------------------------------------
# Actions (every one of them writes to SQLite, then redirects)
# ---------------------------------------------------------------------------

@app.route('/reader', methods=['POST'])
def switch_reader():
    if not is_staff():
        return redirect('/')
    rid = request.form.get('reader')
    if rid and reader(rid):
        session['view_reader'] = rid
    return redirect(safe_next())


@app.route('/borrow/<book_id>', methods=['POST'])
def borrow(book_id):
    r = current_reader()
    b = book(book_id)
    back = safe_next()
    if not b:
        return redirect(with_msg(back, 'That book is not in the catalog'))
    if loans_used(r['id']) >= LOAN_LIMIT:
        return redirect(back + ('&' if '?' in back else '?') + 'limit=1')
    if available_of(book_id) <= 0:
        return redirect(with_msg(back, 'No copy on the shelf. Reserve it instead.'))
    days = request.form.get('days', type=int)
    if days not in LOAN_DAYS:
        days = BORROW_DAYS
    try:
        due = iso(date.today() + timedelta(days=days))
        cur = get_db().execute(
            "INSERT INTO loans(reader_id, book_id, borrowed_on, due_on, days, status) "
            "VALUES (?,?,?,?,?, 'awaiting')",
            (r['id'], book_id, today_iso(), due, days))
        loan_id = cur.lastrowid
        number = new_pickup_number()
        get_db().execute("INSERT INTO pickup_tickets(loan_id, number, issued_on) VALUES (?,?,?)",
                         (loan_id, number, today_iso()))
        get_db().commit()
    except sqlite3.IntegrityError as exc:
        get_db().rollback()
        return redirect(with_msg(back, 'Could not borrow: %s' % exc))
    return redirect(with_msg(back + ('&' if '?' in back else '?') + 'card=%d' % loan_id,
                             'Borrowed. Pickup number %s' % number))


@app.route('/return/<int:loan_id>', methods=['POST'])
def return_book(loan_id):
    r = current_reader()
    back = safe_next('/borrowings')
    loan = q('SELECT * FROM loans WHERE id = ?', (loan_id,), one=True)
    if not loan or loan['status'] != 'collected':
        return redirect(with_msg(back, 'That loan is not open'))
    if loan['reader_id'] != r['id']:
        return redirect(with_msg(back, 'That loan belongs to another reader'))
    fine = fine_of(loan)
    db = get_db()
    db.execute("UPDATE loans SET status = 'returned', returned_on = ?, fine_paid = ? WHERE id = ?",
               (today_iso(), fine, loan_id))
    db.execute("UPDATE pickup_tickets SET collected_on = COALESCE(collected_on, ?) WHERE loan_id = ?",
               (today_iso(), loan_id))
    promoted = promote_next_in_queue(loan['book_id'], db)
    db.commit()
    if promoted:
        return redirect(with_msg(back, 'Returned. Copy held for %s (next in the queue)' % promoted))
    if fine:
        return redirect(with_msg(back, 'Returned: %s - fine EGP %d paid' % (book(loan['book_id'])['title'], fine)))
    return redirect(with_msg(back, 'Returned: %s' % book(loan['book_id'])['title']))


def promote_next_in_queue(book_id, db):
    """Hand a returned copy to the first reader in the queue. Returns their name or None."""
    queue = waiting_queue(book_id)
    if not queue:
        return None
    head = queue[0]
    if loans_used(head['reader_id']) >= LOAN_LIMIT:
        return None          # still in the queue, they just cannot hold another book yet
    due = iso(date.today() + timedelta(days=BORROW_DAYS))
    try:
        cur = db.execute(
            "INSERT INTO loans(reader_id, book_id, borrowed_on, due_on, days, status, from_reservation) "
            "VALUES (?,?,?,?,?, 'awaiting', ?)",
            (head['reader_id'], book_id, today_iso(), due, BORROW_DAYS, head['id']))
    except sqlite3.IntegrityError:
        return None
    loan_id = cur.lastrowid
    number = new_pickup_number()
    db.execute("INSERT INTO pickup_tickets(loan_id, number, issued_on) VALUES (?,?,?)",
               (loan_id, number, today_iso()))
    db.execute("UPDATE reservations SET status = 'ready', ready_at = ? WHERE id = ?",
               (today_iso(), head['id']))
    db.execute("INSERT INTO notifications(reader_id, loan_id, book_id, pickup, created_at) VALUES (?,?,?,?,?)",
               (head['reader_id'], loan_id, book_id, number, datetime.datetime.now().isoformat(timespec='seconds')))
    return reader(head['reader_id'])['name']


@app.route('/reserve/<book_id>', methods=['POST'])
def reserve(book_id):
    r = current_reader()
    back = safe_next()
    b = book(book_id)
    if not b:
        return redirect(with_msg(back, 'That book is not in the catalog'))
    if available_of(book_id) > 0:
        return redirect(with_msg(back, 'A copy is on the shelf, so you can borrow it'))
    if q("SELECT 1 FROM loans WHERE reader_id = ? AND book_id = ? AND status <> 'returned'",
         (r['id'], book_id), one=True):
        return redirect(with_msg(back, 'You already have this book'))
    if q("SELECT 1 FROM reservations WHERE reader_id = ? AND book_id = ? AND status IN ('waiting','ready')",
         (r['id'], book_id), one=True):
        return redirect(with_msg(back, 'You are already in this queue'))
    try:
        cur = get_db().execute(
            "INSERT INTO reservations(reader_id, book_id, created_at, status) VALUES (?,?,?, 'waiting')",
            (r['id'], book_id, datetime.datetime.now().isoformat(timespec='seconds')))
        get_db().commit()
    except sqlite3.IntegrityError as exc:
        get_db().rollback()
        return redirect(with_msg(back, 'Could not reserve: %s' % exc))
    res = q('SELECT * FROM reservations WHERE id = ?', (cur.lastrowid,), one=True)
    pos = queue_position(res) if res else None
    where = 'first in the queue' if pos == 1 else ('#%d in the queue' % pos if pos else 'on the waiting list')
    return redirect(with_msg('/borrowings', 'Reserved: %s. You are %s.' % (b['title'], where)))


@app.route('/reservation/cancel', methods=['POST'])
def cancel_reservation():
    r = current_reader()
    rid = request.form.get('reservation_id')
    get_db().execute("UPDATE reservations SET status = 'cancelled' "
                     "WHERE id = ? AND reader_id = ? AND status = 'waiting'", (rid, r['id']))
    get_db().commit()
    return redirect(safe_next('/borrowings'))


@app.route('/feedback', methods=['POST'])
def feedback():
    r = current_reader()
    book_id = request.form.get('book_id')
    value = request.form.get('value')
    if not book_id or not book(book_id):
        return redirect(safe_next())
    db = get_db()
    existing = q('SELECT value FROM feedback WHERE reader_id = ? AND book_id = ?', (r['id'], book_id), one=True)
    if existing and existing['value'] == value:
        db.execute('DELETE FROM feedback WHERE reader_id = ? AND book_id = ?', (r['id'], book_id))
    elif value in ('up', 'down'):
        db.execute('INSERT INTO feedback(reader_id, book_id, value, created_at) VALUES (?,?,?,?) '
                   'ON CONFLICT(reader_id, book_id) DO UPDATE SET value = excluded.value, created_at = excluded.created_at',
                   (r['id'], book_id, value, datetime.datetime.now().isoformat(timespec='seconds')))
    db.commit()
    return redirect(safe_next())


@app.route('/feedback/clear', methods=['POST'])
def clear_feedback():
    r = current_reader()
    get_db().execute('DELETE FROM feedback WHERE reader_id = ?', (r['id'],))
    get_db().commit()
    return redirect(safe_next())


@app.route('/desk/collect', methods=['POST'])
def desk_collect():
    if not is_staff():
        return redirect('/')
    loan_id = request.form.get('loan_id')
    number = (request.form.get('pickup') or '').upper()
    db = get_db()
    loan = q('SELECT * FROM loans WHERE id = ?', (loan_id,), one=True)
    if loan and loan['status'] == 'awaiting':
        db.execute("UPDATE loans SET status = 'collected' WHERE id = ?", (loan_id,))
        db.execute("UPDATE pickup_tickets SET collected_on = ? WHERE loan_id = ?", (today_iso(), loan_id))
        # collecting the card clears the reader's notification
        db.execute("UPDATE notifications SET cleared_at = ? WHERE loan_id = ? AND cleared_at IS NULL",
                   (datetime.datetime.now().isoformat(timespec='seconds'), loan_id))
        db.commit()
        name = reader(loan['reader_id'])['name']
        return redirect('/desk?pickup=' + number + '&msg=' +
                        quote('Collected: %s handed to %s' % (book(loan['book_id'])['title'], name)))
    return redirect('/desk?pickup=' + number)


@app.route('/reset', methods=['POST'])
def reset():
    if not is_staff():
        return redirect('/')
    db = g.pop('db', None)
    if db is not None:
        db.close()
    init_db(force=True)
    session.clear()
    return redirect('/login?msg=Demo+data+reset')


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------

app.jinja_env.globals['icon'] = icon
app.jinja_env.globals['url_with'] = url_with


# create and seed library.db on first run (safe to call every time)
init_db()


if __name__ == '__main__':
    print('Smart Library is running at http://127.0.0.1:5000')
    print('Database file: %s' % DB_PATH)
    app.run(host='127.0.0.1', port=5000, debug=False)

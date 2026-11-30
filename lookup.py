# -*- coding: utf-8 -*-
"""Lookup bibliographique via Open Library (ISBN 10/13) et Crossref (DOI)."""
import re
from typing import Optional

import requests

TIMEOUT = 15

ISBN_RE = re.compile(r"^(97[89]\d{10}|\d{9}[\dXx])$")


def normalize_isbn(raw: str) -> str:
    return re.sub(r"[^0-9Xx]", "", raw or "").upper()


def validate_isbn(isbn: str) -> bool:
    isbn = normalize_isbn(isbn)
    if not ISBN_RE.match(isbn):
        return False
    if len(isbn) == 13:
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(isbn))
        return total % 10 == 0
    # ISBN-10
    total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(isbn))
    return total % 11 == 0


def _clean_authors(authors):
    out = []
    for a in authors or []:
        if isinstance(a, dict):
            name = a.get("name")
        else:
            name = a
        if name:
            out.append(str(name))
    return "; ".join(out)


def lookup_isbn(isbn: str) -> Optional[dict]:
    """Interroge Open Library. Retourne un dict Book ou None."""
    isbn = normalize_isbn(isbn)
    if not validate_isbn(isbn):
        return None
    url = f"https://openlibrary.org/isbn/{isbn}.json"
    try:
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        data = r.json()
    except requests.RequestException:
        return None

    authors = []
    for aid in data.get("authors", []):
        key = aid.get("key") if isinstance(aid, dict) else aid
        if not key:
            continue
        try:
            ar = requests.get(f"https://openlibrary.org{key}.json", timeout=TIMEOUT)
            if ar.status_code == 200:
                authors.append(ar.json().get("name", ""))
        except requests.RequestException:
            continue

    work = {}
    for wid in data.get("works", []):
        key = wid.get("key") if isinstance(wid, dict) else wid
        if key:
            try:
                wr = requests.get(f"https://openlibrary.org{key}.json", timeout=TIMEOUT)
                if wr.status_code == 200:
                    work = wr.json()
                    break
            except requests.RequestException:
                continue

    publisher = data.get("publishers") or work.get("publishers") or []
    if isinstance(publisher, list):
        publisher = ", ".join(publisher)

    return {
        "title": data.get("title", ""),
        "authors": _clean_authors(authors),
        "publisher": publisher,
        "year": str(data.get("publish_date", ""))[:4] or None,
        "isbn10": isbn if len(isbn) == 10 else None,
        "isbn13": isbn if len(isbn) == 13 else None,
        "doi": None,
        "cover_url": f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg",
        "source": "Open Library",
    }


def lookup_doi(doi: str) -> Optional[dict]:
    """Interroge Crossref. Retourne un dict Book ou None."""
    doi = (doi or "").strip().removeprefix("https://doi.org/").removeprefix("http://doi.org/").removeprefix("doi:")
    if not doi:
        return None
    url = f"https://api.crossref.org/works/{doi}"
    try:
        r = requests.get(url, timeout=TIMEOUT,
                         headers={"User-Agent": "lab-library/1.0 (mailto:admin@example.org)"})
        if r.status_code != 200:
            return None
        msg = r.json().get("message", {})
    except requests.RequestException:
        return None

    year = msg.get("issued", {}).get("date-parts", [[None]])[0][0]
    isbn_list = [i for i in msg.get("ISBN", []) if validate_isbn(i)]
    isbn13 = next((i for i in isbn_list if len(normalize_isbn(i)) == 13), None)
    isbn10 = next((i for i in isbn_list if len(normalize_isbn(i)) == 10), None)

    return {
        "title": msg.get("title", [""])[0] or msg.get("container-title", [""])[0] or "",
        "authors": _clean_authors([
            f"{a.get('given', '')} {a.get('family', '')}".strip()
            for a in msg.get("author", []) if a.get("family")
        ]),
        "publisher": msg.get("publisher", ""),
        "year": str(year) if year else None,
        "isbn10": isbn10,
        "isbn13": isbn13,
        "doi": doi,
        "cover_url": None,
        "source": "Crossref",
    }

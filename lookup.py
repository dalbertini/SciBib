# -*- coding: utf-8 -*-
"""Lookup bibliographique via Open Library (ISBN 10/13), BnF (repli ISBN) et Crossref (DOI)."""
import re
import xml.etree.ElementTree as ET
from typing import Optional

import requests

TIMEOUT = 15

ISBN_RE = re.compile(r"^(97[89]\d{10}|\d{9}[\dXx])$")

SRW_NS = "http://www.loc.gov/zing/srw/"
DC_NS = "http://purl.org/dc/elements/1.1/"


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
    """ISBN : Open Library d'abord, puis catalogue général de la BnF en repli."""
    isbn = normalize_isbn(isbn)
    if not validate_isbn(isbn):
        return None
    return _openlibrary_isbn(isbn) or _bnf_isbn(isbn)


def _openlibrary_isbn(isbn: str) -> Optional[dict]:
    """Interroge Open Library. Retourne un dict Book ou None."""
    url = f"https://openlibrary.org/isbn/{isbn}.json"
    try:
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        data = r.json()
    except requests.RequestException:
        return None

    authors = []
    author_keys = [aid.get("key") if isinstance(aid, dict) else aid
                   for aid in data.get("authors", [])]
    author_keys = [k for k in author_keys if k]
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

    # Certains ouvrages (notamment scientifiques) rattachent les auteurs à
    # l'œuvre plutôt qu'à l'édition : on complète depuis le work si besoin.
    # Les clés d'auteurs existent en deux formats : {"key": ...} (ancien)
    # et {"author": {"key": ...}} (nouveau, « author_role »).
    def _author_key(a):
        if not isinstance(a, dict):
            return a if isinstance(a, str) else None
        return (a.get("author") or {}).get("key") or a.get("key")

    if not author_keys:
        author_keys = [k for k in (_author_key(a) for a in work.get("authors", [])) if k]

    for key in author_keys:
        if not key:
            continue
        try:
            ar = requests.get(f"https://openlibrary.org{key}.json", timeout=TIMEOUT)
            if ar.status_code == 200:
                authors.append(ar.json().get("name", ""))
        except requests.RequestException:
            continue

    # Dernier repli : mentions de contribution de l'édition (« M. Alexe
    # (Editor) »), sans requête supplémentaire. Mieux que rien.
    if not authors:
        authors = list(data.get("contributions") or [])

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
        "cover_url": f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg?default=false",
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
        "cover_url": (f"https://covers.openlibrary.org/b/isbn/{isbn13}-M.jpg?default=false"
                      if isbn13 else None),
        "source": "Crossref",
    }


def _bnf_clean_author(raw: str) -> str:
    """« Collin, Philippe (1975-....). Auteur du texte » -> « Philippe Collin »."""
    name = (raw or "").strip()
    if not name:
        return ""
    name = re.sub(r"\s*\([^)]*\)\s*", " ", name)          # dates / mentions
    name = re.sub(r"\.\s*[^.]*$", "", name).strip()        # rôle final
    if "," in name:                                        # « Nom, Prénom »
        last, _, first = name.partition(",")
        name = f"{first.strip()} {last.strip()}".strip()
    return re.sub(r"\s+", " ", name)


def _bnf_isbn(isbn: str) -> Optional[dict]:
    """Repli : catalogue général de la BnF (API SRU, données en réutilisation libre).

    Excellente couverture du dépôt légal français, y compris bandes dessinées.
    """
    query = f'bib.isbn all "{isbn}"'
    url = ("https://catalogue.bnf.fr/api/SRU?version=1.2"
           "&operation=searchRetrieve&recordSchema=dublincore"
           "&maximumRecords=5&query=" + requests.utils.quote(query))
    try:
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        root = ET.fromstring(r.content)
    except (requests.RequestException, ET.ParseError):
        return None

    n = root.find(f".//{{{SRW_NS}}}numberOfRecords")
    if n is None or not (n.text or "").strip().isdigit() or int(n.text) == 0:
        return None
    rec = root.find(f".//{{{SRW_NS}}}record")
    if rec is None:
        return None

    def dc(tag):
        el = rec.find(f".//{{{DC_NS}}}{tag}")
        return (el.text or "").strip() if el is not None and el.text else ""

    title = dc("title")
    if not title:
        return None
    title = title.split(" / ")[0].strip()  # « Titre / mentions de responsabilité »

    creators = [c.text for c in rec.findall(f".//{{{DC_NS}}}creator")
                if c is not None and c.text]
    authors = "; ".join(a for a in (_bnf_clean_author(c) for c in creators) if a)

    publisher = re.sub(r"\s*\([^)]*\)\s*$", "", dc("publisher"))
    year = (dc("date") or "")[:4]

    return {
        "title": title,
        "authors": authors,
        "publisher": publisher,
        "year": year or None,
        "isbn10": isbn if len(isbn) == 10 else None,
        "isbn13": isbn if len(isbn) == 13 else None,
        "doi": None,
        # La BnF ne diffuse pas d'images ; on tente la couverture communautaire
        # d'Open Library par ISBN (affichée seulement si elle existe réellement).
        "cover_url": f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg?default=false",
        "source": "BnF (catalogue général)",
    }

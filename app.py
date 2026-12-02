# -*- coding: utf-8 -*-
"""SciBib - bibliothèque scientifique du laboratoire : catalogue de livres et gestion des prêts.

Licence MIT (voir LICENSE) - alternative CeCILL compatible.
"""
import os
from datetime import date

# Charge automatiquement config.env s'il existe à côté du script
_BASE = os.path.dirname(os.path.abspath(__file__))
_CONF = os.path.join(_BASE, "config.env")
if os.path.exists(_CONF):
    with open(_CONF, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())
from functools import wraps
from flask import (Flask, render_template, request, redirect,
                  url_for, session, flash, abort, jsonify)

import db
import lookup
from translations import tr


def _existing_cover_url(url):
    """Retourne l'URL si la couverture existe vraiment, sinon None.

    Open Library renvoie une image vide (200 OK, GIF 1px) quand il n'a pas
    la couverture ; avec ?default=false il renvoie un vrai 404. On vérifie
    une seule fois à la saisie : les fiches sans couverture stockent NULL,
    aucun rechargement inutile côté navigateur ensuite.
    """
    if not url:
        return None
    try:
        import requests
        r = requests.head(url, timeout=5, allow_redirects=True)
        if r.status_code == 200 and "image" in (r.headers.get("Content-Type") or ""):
            return url
    except Exception:
        return url  # réseau indisponible : on garde l'URL, onerror couvrira au pire
    return None

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24).hex())
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme")
LOAN_DAYS = int(os.environ.get("LOAN_DAYS", "30"))
REMIND_SOON_DAYS = int(os.environ.get("REMIND_SOON_DAYS", "7"))

db.init_db()


def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


@app.context_processor
def inject_helpers():
    return {"tr": tr, "lang": session.get("lang", "fr"),
            "is_admin": bool(session.get("admin")),
            "today": date.today().isoformat()}


# ---- Public ---------------------------------------------------------------

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    office = request.args.get("office", "").strip()
    books = db.search_books(q, office) if (q or office) else db.search_books()
    return render_template("index.html", books=books, q=q, office=office,
                           offices=db.list_offices())


@app.route("/lang/<code>")
def set_lang(code):
    if code in ("fr", "en"):
        session["lang"] = code
    return redirect(request.referrer or url_for("index"))


@app.route("/book/<int:book_id>")
def book_detail(book_id):
    book = db.get_book(book_id)
    if not book:
        abort(404)
    loans = db.loan_history(book_id)
    return render_template("book.html", book=book, loans=loans)


# ---- Administration --------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(request.args.get("next") or url_for("admin"))
        flash(tr("wrong_password"), "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    books = db.search_books()
    return render_template("admin.html", books=books)


@app.route("/admin/lookup", methods=["POST"])
@admin_required
def admin_lookup():
    ident = request.form.get("identifier", "").strip()
    data = None
    if ident:
        if lookup.validate_isbn(ident):
            data = lookup.lookup_isbn(ident)
        if data is None:
            data = lookup.lookup_doi(ident)
    return jsonify({"found": data is not None, "data": data})


@app.route("/admin/add", methods=["GET", "POST"])
@admin_required
def admin_add():
    if request.method == "POST":
        fields = {k: request.form.get(k, "").strip() or None
                  for k in ("title", "authors", "publisher", "year", "isbn10",
                            "isbn13", "doi", "cover_url", "office", "owner",
                            "category", "notes")}
        if not fields["title"] or not fields["office"]:
            flash(tr("title") + " / " + tr("office") + " ?", "error")
            return redirect(url_for("admin_add"))
        fields["cover_url"] = _existing_cover_url(fields["cover_url"])
        book_id = db.add_book(**fields)
        flash(f"#{book_id} : {fields['title']}", "ok")
        return redirect(url_for("book_detail", book_id=book_id))
    return render_template("book_form.html", book=None, found=None)


@app.route("/admin/edit/<int:book_id>", methods=["GET", "POST"])
@admin_required
def admin_edit(book_id):
    book = db.get_book(book_id)
    if not book:
        abort(404)
    if request.method == "POST":
        fields = {k: request.form.get(k, "").strip() or None
                  for k in ("title", "authors", "publisher", "year", "isbn10",
                            "isbn13", "doi", "cover_url", "office", "owner",
                            "category", "notes")}
        fields["cover_url"] = _existing_cover_url(fields["cover_url"])
        db.update_book(book_id, **fields)
        flash("OK", "ok")
        return redirect(url_for("book_detail", book_id=book_id))
    return render_template("book_form.html", book=book, found=None)


@app.route("/admin/delete/<int:book_id>", methods=["POST"])
@admin_required
def admin_delete(book_id):
    db.delete_book(book_id)
    return redirect(url_for("admin"))


@app.route("/admin/loan/<int:book_id>", methods=["POST"])
@admin_required
def admin_loan(book_id):
    name = request.form.get("borrower_name", "").strip()
    email = request.form.get("borrower_email", "").strip()
    days = int(request.form.get("days") or LOAN_DAYS)
    if not name or not email:
        flash(tr("borrower_name") + " / " + tr("borrower_email") + " ?", "error")
    else:
        db.create_loan(book_id, name, email, days)
        flash("OK", "ok")
    return redirect(url_for("book_detail", book_id=book_id))


@app.route("/admin/return/<int:loan_id>", methods=["POST"])
@admin_required
def admin_return(loan_id):
    db.return_loan(loan_id)
    return redirect(request.referrer or url_for("admin_loans"))


@app.route("/admin/loans")
@admin_required
def admin_loans():
    return render_template("loans.html",
                           active=db.active_loans(),
                           history=db.loan_history())


@app.route("/admin/labels", methods=["GET", "POST"])
@admin_required
def admin_labels():
    """Sélection et impression des étiquettes QR à coller sur les livres."""
    books = db.search_books()
    if request.method == "POST":
        import io

        import qrcode
        import qrcode.image.svg

        selected_ids = {int(v) for v in request.form.getlist("book_ids")}
        selected = [b for b in books if b["id"] in selected_ids]
        base_url = request.host_url.rstrip("/")
        labels = []
        for b in selected:
            url = f"{base_url}/book/{b['id']}"
            img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage,
                              box_size=10, border=2)
            buf = io.BytesIO()
            img.save(buf)
            svg = buf.getvalue().decode("utf-8")
            # La déclaration XML est inutile (voire gênante) dans du HTML
            if svg.startswith("<?xml"):
                svg = svg.split("?>", 1)[1].strip()
            labels.append({"book": b, "qr": svg})
        if not labels:
            flash(tr("labels_none_selected"))
            return redirect(url_for("admin_labels"))
        return render_template("labels.html", labels=labels)
    return render_template("labels_select.html", books=books)


# ---- Paramètres admin -------------------------------------------------------

@app.route("/admin/settings")
@admin_required
def admin_settings():
    cfg = {
        "smtp_host": os.environ.get("SMTP_HOST", ""),
        "smtp_port": os.environ.get("SMTP_PORT", "587"),
        "smtp_user": os.environ.get("SMTP_USER", ""),
        "smtp_ssl": os.environ.get("SMTP_SSL", "0") in ("1", "true", "yes"),
        "smtp_tls": os.environ.get("SMTP_TLS", "1") not in ("0", "false", "no"),
        "mail_from": os.environ.get("MAIL_FROM", ""),
        "admin_email": os.environ.get("ADMIN_EMAIL", ""),
        "loan_days": os.environ.get("LOAN_DAYS", "30"),
        "remind_soon_days": os.environ.get("REMIND_SOON_DAYS", "7"),
        "library_url": os.environ.get("LIBRARY_URL", ""),
    }
    return render_template("settings.html", cfg=cfg,
                           dry_run_output=session.pop("dry_run_output", None))


@app.route("/admin/settings/test_mail", methods=["POST"])
@admin_required
def admin_settings_test_mail():
    import reminders
    to = request.form.get("to", "").strip()
    if not to:
        flash(tr("test_email_failed") + " : " + tr("borrower_email"))
        return redirect(url_for("admin_settings"))
    subject = "[SciBib] Test de configuration SMTP"
    body = (tr("test_email_body") +
            f"\n\nSciBib / {request.host_url}\n")
    try:
        reminders.send_mail(to, subject, body)
        flash(tr("test_email_sent").format(address=to))
    except Exception as e:  # noqa: BLE001
        flash(tr("test_email_failed") + f" : {e}")
    return redirect(url_for("admin_settings"))


@app.route("/admin/settings/dry_run", methods=["POST"])
@admin_required
def admin_settings_dry_run():
    import subprocess
    import sys
    script = os.path.join(_BASE, "reminders.py")
    try:
        proc = subprocess.run([sys.executable, script, "--dry-run"],
                              capture_output=True, text=True, timeout=60)
        out = (proc.stdout or "").strip()
        if proc.returncode != 0 and proc.stderr:
            out += ("\n---\n" + proc.stderr.strip())
        session["dry_run_output"] = out or tr("dry_run_empty")
    except Exception as e:  # noqa: BLE001
        session["dry_run_output"] = tr("test_email_failed") + f" : {e}"
    return redirect(url_for("admin_settings"))


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", "5000")), debug=False)

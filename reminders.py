# -*- coding: utf-8 -*-
"""Envoi des courriels de rappel pour les prêts arrivés à échéance.

À exécuter périodiquement (cron / Planificateur de tâches Windows), par ex. chaque matin :

    python reminders.py            (envoie les rappels et les marque comme envoyés)
    python reminders.py --dry-run  (affiche sans envoyer)

Configuration par variables d'environnement (voir config.env.example) :
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_TLS,
    MAIL_FROM, ADMIN_EMAIL, REMIND_SOON_DAYS, LIBRARY_URL, DB_PATH
"""
import os
import smtplib
import sys
from email.message import EmailMessage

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

import db

SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_TLS = os.environ.get("SMTP_TLS", "1") not in ("0", "false", "no")
SMTP_SSL = os.environ.get("SMTP_SSL", "0") in ("1", "true", "yes")
MAIL_FROM = os.environ.get("MAIL_FROM", "library@example.org")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")
REMIND_SOON_DAYS = int(os.environ.get("REMIND_SOON_DAYS", "7"))
LIBRARY_URL = os.environ.get("LIBRARY_URL", "http://localhost:5000")

SUBJECT = ("Rappel : livre à rendre - {title}"
           " / Reminder: book to return - {title}")
BODY = """\
Bonjour {name},

Le livre suivant emprunté à la bibliothèque du laboratoire arrive à échéance :

  Titre    : {title}
  Auteurs  : {authors}
  Bureau   : {office}
  Échéance : {due}

Merci de le rapporter dans le bureau indiqué, ou de répondre à ce courriel
pour prolonger le prêt.

--
This is an automated reminder from the laboratory library.
Catalogue : {url}

Hello {name},

The following laboratory library book is due for return:

  Title   : {title}
  Authors : {authors}
  Office  : {office}
  Due date: {due}

Please return it to the office above, or reply to this email to extend the loan.
"""


def send_mail(to: str, subject: str, body: str):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = MAIL_FROM
    msg["To"] = to
    msg.set_content(body)
    if SMTP_SSL:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as s:
            if SMTP_USER:
                s.login(SMTP_USER, SMTP_PASSWORD)
            s.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            if SMTP_TLS:
                s.starttls()
            if SMTP_USER:
                s.login(SMTP_USER, SMTP_PASSWORD)
            s.send_message(msg)


def main():
    dry = "--dry-run" in sys.argv
    if not SMTP_HOST and not dry:
        sys.exit("SMTP_HOST non configuré. Voir config.env.example.")

    db.init_db()
    loans = db.loans_due_soon(REMIND_SOON_DAYS, include_reminded_today=dry)
    if not loans:
        print("Aucun prêt à échéance proche (ou déjà rappelés aujourd'hui).")
        return

    for l in loans:
        subject = SUBJECT.format(title=l["title"])
        body = BODY.format(
            name=l["borrower_name"], title=l["title"], authors=l["authors"],
            office=l["office"], due=l["due_date"], url=LIBRARY_URL)
        if dry:
            print(f"[DRY] {l['borrower_email']} : {subject} (échéance {l['due_date']})")
        else:
            try:
                send_mail(l["borrower_email"], subject, body)
                db.mark_reminded(l["id"])
                print(f"Envoyé à {l['borrower_email']} : {subject}")
            except Exception as e:  # noqa: BLE001
                print(f"Échec pour {l['borrower_email']} : {e}")

    if ADMIN_EMAIL and not dry:
        summary = "\n".join(
            f"- {l['title']} ({l['office']}) : {l['borrower_name']} <{l['borrower_email']}>, échéance {l['due_date']}"
            for l in loans)
        try:
            send_mail(ADMIN_EMAIL, "Bibliothèque : prêts à échéance", summary)
        except Exception as e:  # noqa: BLE001
            print(f"Résumé admin non envoyé : {e}")


if __name__ == "__main__":
    main()

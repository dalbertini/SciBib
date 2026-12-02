# -*- coding: utf-8 -*-
"""Ordonnanceur des rappels : exécute reminders.py tous les jours à l'heure choisie.

Prévu pour tourner dans le conteneur Docker (service « reminders ») :
    REMIND_AT_HOUR=8  (défaut)  -> rappels chaque matin à 8h
Fonctionne aussi hors Docker :  python scheduler.py
"""
import logging
import os

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import reminders

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("scibib-scheduler")

HOUR = int(os.environ.get("REMIND_AT_HOUR", "8"))
MINUTE = int(os.environ.get("REMIND_AT_MINUTE", "0"))


def run_reminders():
    log.info("Lancement des rappels")
    try:
        reminders.main()
    except SystemExit as e:
        # reminders.py fait sys.exit() si SMTP_HOST est absent : on journalise
        # sans tuer l'ordonnanceur (le rappel sera retenté demain).
        log.warning("reminders.py a quitté : %s", e)
    except Exception:  # noqa: BLE001
        log.exception("Échec des rappels (nouvelle tentative demain)")


if __name__ == "__main__":
    sched = BlockingScheduler()
    sched.add_job(run_reminders, CronTrigger(hour=HOUR, minute=MINUTE),
                  id="reminders", misfire_grace_time=3600)
    log.info("Ordonnanceur démarré : rappels chaque jour à %02dh%02d", HOUR, MINUTE)
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Ordonnanceur arrêté")

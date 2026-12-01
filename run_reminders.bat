@echo off
REM Lancement des rappels SciBib par le Planificateur de tches Windows
REM Journalise chaque execution dans reminders.log
REM Adapte le chemin de python.exe a ta machine (o find where.exe python)
cd /d "%~dp0"
"C:\Users\dalbertini\AppData\Local\Programs\Python\Python39\python.exe" reminders.py >> "%~dp0reminders.log" 2>&1

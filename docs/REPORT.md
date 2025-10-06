HTML Report (fabreport)
=======================

Ziel
- Ein kompakter, klickbarer HTML‑Überblick für einen Pipeline‑Run.

CLI
- `python3 scripts/fabreport make runs/<run_id> -o reports/<run_id>.html`
- Wird automatisch von `scripts/run_e2e.sh` erzeugt → `runs/<id>/report.html` und Kopie in `reports/<id>.html`.

Inhalte
- Summary: Completed, Cycle Time, Validation PASS/FAIL, Global Loss
- Losses: Tabellen „per Scope“ und „per Name“
- Artifacts: Links zu allen JSON/CSV/Logs

Hinweise
- Der Report nutzt relative Links (Base-Tag) auf das Run‑Verzeichnis.
- Keine externen Abhängigkeiten; reines HTML/CSS.


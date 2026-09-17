# Coding-Agenten in normalen Softwareprojekten

Tägliche Beobachtung eines **festen, kuratierten Panels von 30 öffentlichen Projekten**. Je sechs aus Geoinformatik, wissenschaftlicher Software, Web, Entwicklerwerkzeugen und Systemsoftware. **06:37 Europe/Berlin**, bis 17. September 2027.

## Messung

Erfasst werden `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Copilot-Anweisungen, Cursor-Regeln und ausgewählte andere Agentenkonfigurationen. Verschachtelte Anweisungen in echten Projektteilen zählen ebenfalls. Test-Fixtures, Beispiele, Templates, vendorte Inhalte und Build-Verzeichnisse werden ausgeschlossen. Symlinks bleiben markiert; ihre Ziele werden nicht heruntergeladen.

Pro Projekt werden stabiler Repository-Identifier, unveränderlicher Baum-SHA, Dateipfad und Blob-SHA gesichert. Damit lassen sich Einführungen, Entfernungen und Änderungen **zwischen Beobachtungen** erkennen. Kurzzeitige Änderungen zwischen zwei Abrufen können unsichtbar bleiben. Das erste Auftreten im Tracker ist nicht das historische Einführungsdatum. Fremder Code wird nicht ausgeführt, Agentenanweisungen werden nicht befolgt. Inhalte der Dateien werden nicht heruntergeladen.

## Aussagegrenze

Dateien sind ein Indikator für Vorbereitung auf Agenten, **kein Nachweis für Nutzungshäufigkeit, Produktivität oder Entwicklerzahlen**. Keine repräsentative Zufallsstichprobe von GitHub. Die Auswahl erfolgte nach Fachgebiet, nicht nach vorhandenen Agentendateien, und bleibt in `config.json` nachvollziehbar. Fehlende oder abgeschnittene Bäume bleiben unbekannt. Die Gesamtquote wird nur bei vollständigem Panel berechnet.

Ergebnisse: `repositories_latest.csv`, `marker_evidence.csv`, `repository_history.csv`, `categories_latest.csv`. Der automatisch bereitgestellte Actions-Token reicht für öffentliche Reads; kein persönlicher Schlüssel nötig.

## Automatisch auf GitHub

Kein Download und kein eingeschalteter PC nötig. Code auf `main`, automatisch committene Beobachtungen auf `data`. [Berichte](https://github.com/Dolcruz/coding-agent-adoption-tracker/tree/data/reports) · [Läufe](https://github.com/Dolcruz/coding-agent-adoption-tracker/actions/workflows/collect.yml).

Die README auf `data` zeigt die letzte Auswertung. Gemeinsame Berichte: `SUMMARY.md`, `latest.json`, `daily.csv`, `source_coverage.csv`, HTML-Dashboard. Sieben-Tage-Vergleiche werden erst bei vollständigen passenden Messpunkten berechnet. GitHub-Zeitpläne können sich verzögern; tatsächliche Zeitpunkte bleiben gespeichert.

`observations/YYYY-MM-DD/*.json.gz` bleibt unveränderlich. Ein vollständiger Tageswert wird nicht von einem späteren Fehler verdrängt. Konfiguration und Messcode bilden die `protocol_id`; Änderungen erzeugen getrennte Reihen. Rohbelege bestehen aus Metadaten und unveränderlichen Baum-/Datei-IDs, nicht aus heruntergeladenem Fremdcode.

Fehler werden samt Teilergebnissen gespeichert und bleiben sichtbar. Kein falscher Nullwert; ein grüner Softwaretest beweist noch keine vollständige Abdeckung.

## Bedienung und Entwicklung

Sofortabruf: **Actions → Daily observation → Run workflow**. Stoppen durch Deaktivieren dieses Workflows; vorhandene Daten bleiben. Konfiguration: `config.json`. Sicherheit und Betriebsgrenzen: `SECURITY.md`.

Python 3.11+ Standardbibliothek. `python -m unittest discover -v` prüft auch einen echten Git-Speicher-/Wiederherstellungszyklus. GitHub Actions nutzt die für das Konto geltenden Kontingente; keine Dienste werden gekauft.

## Primärquellen

https://agents.md/

https://docs.github.com/en/rest/git/trees

https://docs.github.com/en/rest/repos/repos#get-a-repository

https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax

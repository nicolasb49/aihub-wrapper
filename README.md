# Lesewerk

Lokale Texterkennung für PDFs und iPhone-Fotos mit Docker Compose, Ollama und [GLM-OCR](https://ollama.com/library/glm-ocr). Der erste Start lädt die Container und das Modell (Q8, rund 1,8 GB). Die Modellgewichte bleiben in einem Docker-Volume.

```sh
docker compose up -d --build
```

[Lesewerk öffnen](http://localhost:8501) und ein PDF, HEIC/HEIF-, JPEG- oder PNG-Bild ablegen. Die App rendert PDF-Seiten in Reihenfolge und verarbeitet bei Fotos das Hauptbild. Der erkannte Text lässt sich bearbeiten, kopieren und als UTF-8-Textdatei herunterladen.

Pro Auftrag gelten 32 MiB und maximal 50 PDF-Seiten. Passwortgeschützte PDFs bitte vor dem Hochladen entsperren. Bei vielen Seiten kann die Verarbeitung auf der CPU mehrere Minuten dauern. Die Weboberfläche ist nur auf diesem Rechner erreichbar. Hochgeladene Dokumente und Ergebnisse werden von der Anwendung im Arbeitsspeicher verarbeitet.

Zum Beenden `docker compose down` ausführen. Für einen erneuten Start genügt `docker compose up -d`.

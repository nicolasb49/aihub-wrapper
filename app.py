import base64
import io
import warnings
from threading import Lock

import pypdfium2 as pdfium
import requests
from flask import Flask, jsonify, request
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener()
Image.MAX_IMAGE_PIXELS = 65_000_000
warnings.simplefilter("error", Image.DecompressionBombWarning)
app = Flask(__name__, static_url_path="/assets")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
processing = Lock()


class DocumentError(ValueError):
    pass


def document_images(data):
    if b"%PDF-" in data[:1024]:
        try:
            document = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as error:
            raise DocumentError("Das PDF ist beschädigt oder passwortgeschützt.") from error
        try:
            if not 1 <= len(document) <= 50:
                raise DocumentError("Bitte ein PDF mit 1 bis 50 Seiten auswählen.")
            for index in range(len(document)):
                page = document[index]
                try:
                    scale = min(3, 2400 / max(page.get_size()))
                    bitmap = page.render(scale=scale)
                    try:
                        yield bitmap.to_pil().copy()
                    finally:
                        bitmap.close()
                finally:
                    page.close()
        finally:
            document.close()
    else:
        with Image.open(io.BytesIO(data), formats=["HEIF", "JPEG", "PNG"]) as source:
            yield ImageOps.exif_transpose(source)


def recognize(image):
    image.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
    rgba = image.convert("RGBA")
    canvas = Image.new("RGB", rgba.size, "white")
    canvas.paste(rgba, mask=rgba.getchannel("A"))
    buffer = io.BytesIO()
    canvas.save(buffer, "PNG")
    payload = {
        "model": "glm-ocr:q8_0", "prompt": "Text Recognition:",
        "images": [base64.b64encode(buffer.getvalue()).decode("ascii")],
        "stream": False, "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 6144},
    }
    response = requests.post("http://ollama:11434/api/generate", json=payload, timeout=(10, 900))
    response.raise_for_status()
    result = response.json()
    if result.get("done_reason") == "length":
        raise DocumentError("Die Seite enthält zu viel Text. Bitte in Ausschnitten hochladen.")
    return result["response"].strip()


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Die Datei überschreitet das Limit von 32 MiB."), 413


@app.post("/api/read")
def read():
    if not processing.acquire(blocking=False):
        return jsonify(error="Ein Dokument wird bereits ausgelesen. Bitte gleich erneut versuchen."), 429
    try:
        images = document_images(request.get_data())
        try:
            pages = [recognize(image) for image in images]
        finally:
            images.close()
        return jsonify(pages=pages)
    except DocumentError as error:
        return jsonify(error=str(error)), 422
    except (UnidentifiedImageError, OSError, ValueError, pdfium.PdfiumError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        if isinstance(error, requests.RequestException):
            return jsonify(error="Das OCR-Modell ist nicht erreichbar oder konnte die Seite nicht verarbeiten."), 503
        return jsonify(error="Datei unlesbar. Bitte ein intaktes PDF, HEIC-, JPEG- oder PNG-Bild auswählen."), 422
    finally:
        processing.release()

import os
import re
import uuid
from flask import current_app
from PIL import Image
from config import Config


def slugify(text: str) -> str:
    """Транслитерация + slug из заголовка статьи."""
    translit = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
        "ё": "yo", "ж": "zh", "з": "z", "и": "i", "й": "j", "к": "k",
        "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
        "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
        "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "",
        "э": "e", "ю": "yu", "я": "ya",
    }
    text = text.lower()
    result = ""
    for ch in text:
        result += translit.get(ch, ch)
    result = re.sub(r"[^a-z0-9]+", "-", result).strip("-")
    return result or "article"


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def save_image(file_storage, folder: str = "news") -> str:
    """Сохраняет загруженное изображение, возвращает имя файла."""
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    dest_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], folder)
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, filename)
    img = Image.open(file_storage)
    img.save(path)
    return f"{folder}/{filename}"

import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

def read_json(file_path: Path):
    if not file_path.exists() or file_path.stat().st_size == 0:
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error in {file_path}: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error reading {file_path}: {e}")
        return []

def write_json(file_path: Path, data):
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logger.error(f"Error writing to {file_path}: {e}")
        raise

# Bu kod, JSON dosyalarını güvenli bir şekilde okuyup yazmak için yardımcı işlevler sağlar.
# Hataları günlüğe kaydeder ve boş veya bozuk dosyalarla başa çıkabilir.
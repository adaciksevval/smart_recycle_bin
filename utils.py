import hashlib
import json
import os
from datetime import datetime

def get_file_hash(filepath):
    """
    Calculates the SHA-256 hash of a given file.
    Returns None if the file does not exist.
    """
    if not os.path.exists(filepath):
        return None
    
    sha256_hash = hashlib.sha256()

    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def load_metadata(metadata_path):
    """
    Reads the metadata.json file and returns it as a Python dictionary.
    Returns an empty dictionary if the file is missing or empty.
    """
    if not os.path.exists(metadata_path) or os.path.getsize(metadata_path) == 0:
        return {}
    
    try:
        with open(metadata_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        print("[WARNING] metadata.json is corrupted or invalid. Initializing a clean dictionary.")
        return {}

def save_metadata(metadata_path, data):
    """
    Writes the given dictionary data to metadata.json in a human-readable, indented format.
    """
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def get_timestamp():
    """
    Generates a standard timestamp string for file naming and logging.
    Example output: 2026-05-17_14-30-00 (Custom format to avoid OS path character limits)
    """
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
import time
import os
import shutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Az önce yazdığımız kendi modüllerimizi içeri aktarıyoruz
from utils import get_file_hash, load_metadata, save_metadata, get_timestamp
from delta_manager import DeltaManager

# Dizin sabitleri
WATCHED_DIR = "watched_folder"
VERSIONS_DIR = ".versions"
SNAPSHOTS_DIR = os.path.join(VERSIONS_DIR, "latest_snapshots")
DELTAS_DIR = os.path.join(VERSIONS_DIR, "deltas")
METADATA_FILE = os.path.join(VERSIONS_DIR, "metadata.json")

# Gerekli klasörlerin var olduğundan emin olalım
os.makedirs(WATCHED_DIR, exist_ok=True)
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
os.makedirs(DELTAS_DIR, exist_ok=True)

class SmartRecycleHandler(FileSystemEventHandler):
    """
    Listens for file system events in the watched folder.
    Implements debouncing to prevent multiple triggers from text editors.
    """
    def __init__(self):
        self.last_modified = {}
        # Debounce delay: Wait 1 second before accepting a new save event for the same file
        self.debounce_seconds = 1.0 

    def on_modified(self, event):
        # Klasör değişikliklerini yoksay, sadece dosyalara odaklan
        if event.is_directory:
            return
        
        filepath = event.src_path
        filename = os.path.basename(filepath)
        
        # --- DEBOUNCING MECHANISM (FİLTRELEME) ---
        # Text editors often save files in chunks or create temp files, triggering multiple events.
        current_time = time.time()
        if filepath in self.last_modified:
            if current_time - self.last_modified[filepath] < self.debounce_seconds:
                return # Ignore this event, it's too soon
        self.last_modified[filepath] = current_time

        # Add a tiny delay to ensure the OS has completely finished writing the file
        time.sleep(0.1)

        print(f"[MONITOR] Change detected in: {filename}")
        self.process_file(filepath, filename)

    def process_file(self, filepath, filename):
        current_hash = get_file_hash(filepath)
        if not current_hash:
            return

        metadata = load_metadata(METADATA_FILE)
        if "files" not in metadata:
            metadata["files"] = {}

        snapshot_path = os.path.join(SNAPSHOTS_DIR, filename)

        # CASE 1: YENİ DOSYA (NEW FILE)
        if filename not in metadata["files"]:
            print(f"[INFO] New file detected. Creating initial snapshot for {filename}.")
            shutil.copy2(filepath, snapshot_path)
            
            metadata["files"][filename] = {
                "type": "text",
                "current_version": 1,
                "history": [
                    {
                        "version": 1,
                        "timestamp": get_timestamp(),
                        "delta_file": None, # İlk dosya olduğu için yama yok
                        "hash": current_hash
                    }
                ]
            }
            save_metadata(METADATA_FILE, metadata)
            return

        # CASE 2: DEĞİŞTİRİLMİŞ DOSYA (MODIFIED FILE - REVERSE DELTA LOGIC)
        file_data = metadata["files"][filename]
        last_version_info = file_data["history"][-1]

        # Eğer hash aynıysa dosya içeriği değişmemiştir (sadece 'touch' edilmiş olabilir)
        if last_version_info["hash"] == current_hash:
            return

        new_version_num = file_data["current_version"] + 1
        timestamp = get_timestamp()
        
        # Yama dosyasının adını standartlaştırıyoruz (Örn: notes.txt_v2_to_v1.diff)
        diff_filename = f"{filename}_v{new_version_num}_to_v{file_data['current_version']}_{timestamp}.diff"
        diff_path = os.path.join(DELTAS_DIR, diff_filename)

        print(f"[INFO] Processing version {new_version_num} for {filename}...")

        # Adım 1: Yeni dosyadan -> Eski snapshot'a giden TERS yamayı üret
        success = DeltaManager.create_reverse_diff(filepath, snapshot_path, diff_path)
        
        if success:
            # Adım 2: Snapshot'ı yeni dosya ile güncelle (En güncel hali saklıyoruz)
            shutil.copy2(filepath, snapshot_path)

            # Adım 3: JSON Veritabanını güncelle
            file_data["current_version"] = new_version_num
            file_data["history"].append({
                "version": new_version_num,
                "timestamp": timestamp,
                "delta_file": diff_path,
                "hash": current_hash
            })
            save_metadata(METADATA_FILE, metadata)
            print(f"[SUCCESS] Version {new_version_num} saved. Patch: {diff_filename}")

def start_monitoring():
    """Starts the watchdog observer."""
    event_handler = SmartRecycleHandler()
    observer = Observer()
    # Sadece watched_folder içini izliyoruz, alt klasörleri yoksayıyoruz (recursive=False)
    observer.schedule(event_handler, WATCHED_DIR, recursive=False)
    observer.start()
    
    print(f"[*] Started monitoring '{WATCHED_DIR}' folder...")
    print("[*] Press Ctrl+C to stop.")
    
    try:
        while True:
            time.sleep(1) # İşlemciyi yormamak için ana iş parçacığını uyutuyoruz
    except KeyboardInterrupt:
        observer.stop()
        print("\n[*] Monitoring stopped.")
    observer.join()

if __name__ == "__main__":
    start_monitoring()
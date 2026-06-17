import argparse
import sys
import os
from monitor import start_monitoring
from rollback import rollback_file, rollback_folder_to_last # Buraya yeni fonksiyonu ekledik
from utils import load_metadata

METADATA_FILE = os.path.join(".versions", "metadata.json")

def show_history(filename):
    metadata = load_metadata(METADATA_FILE)
    if "files" not in metadata or filename not in metadata["files"]:
        print(f"[ERROR] No version history found for '{filename}'.")
        return

    file_data = metadata["files"][filename]
    current_version = file_data["current_version"]
    history = file_data["history"]

    print(f"\n--- Version History for '{filename}' ---")
    print(f"Current Active Version: v{current_version}")
    print("-" * 50)
    
    for entry in reversed(history):
        v = entry["version"]
        timestamp = entry["timestamp"]
        patch = entry["delta_file"] if entry["delta_file"] else "Base Snapshot (Full Copy)"
        print(f"[v{v}] - Saved at: {timestamp}")
        print(f"       Path: {patch}")
        print("-" * 50)
    print("\n")

def main():
    parser = argparse.ArgumentParser(
        description="Smart Recycle Bin - OS Level File Versioning System (Reverse Delta)",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    subparsers.add_parser("start", help="Starts the watchdog monitor daemon")
    
    history_parser = subparsers.add_parser("history", help="Shows version logs")
    history_parser.add_argument("filename")
    
    rb_parser = subparsers.add_parser("rollback", help="Triggers specific file rollback")
    rb_parser.add_argument("filename")
    rb_parser.add_argument("--v", type=int, required=True)

    # İŞTE YENİ KLASÖR BAZLI GERİ ALMA KOMUTUMUZ
    subparsers.add_parser("undo", help="Rolls back the ENTIRE FOLDER to the last version")

    args = parser.parse_args()

    if args.command == "start":
        start_monitoring()
    elif args.command == "history":
        show_history(args.filename)
    elif args.command == "rollback":
        rollback_file(args.filename, args.v)
    elif args.command == "undo":
        rollback_folder_to_last() # Yeni komut tetikleniyor
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
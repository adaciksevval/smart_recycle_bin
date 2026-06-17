import os
import shutil
from utils import load_metadata, get_file_hash
from delta_manager import DeltaManager

# Dizin sabitleri
WATCHED_DIR = "watched_folder"
VERSIONS_DIR = ".versions"
SNAPSHOTS_DIR = os.path.join(VERSIONS_DIR, "latest_snapshots")
METADATA_FILE = os.path.join(VERSIONS_DIR, "metadata.json")

def rollback_file(filename, target_version):
    """
    Restores a file to a specific older version by applying reverse patches sequentially.
    Works on a temporary copy to prevent corrupting the latest snapshot in case of failure.
    """
    metadata = load_metadata(METADATA_FILE)

    # 1. Validation Checks (Doğrulama Kontrolleri)
    if "files" not in metadata or filename not in metadata["files"]:
        print(f"[ERROR] File '{filename}' not found in version history.")
        return False

    file_data = metadata["files"][filename]
    current_version = file_data["current_version"]
    history = file_data["history"]

    if target_version >= current_version:
        print(f"[ERROR] Target version (v{target_version}) must be older than the current version (v{current_version}).")
        return False
    if target_version < 1:
        print("[ERROR] Invalid version number.")
        return False

    # 2. Get the target hash for data integrity verification
    target_hash = None
    for entry in history:
        if entry["version"] == target_version:
            target_hash = entry["hash"]
            break

    if not target_hash:
        print(f"[ERROR] Version {target_version} does not exist in history.")
        return False

    snapshot_path = os.path.join(SNAPSHOTS_DIR, filename)
    if not os.path.exists(snapshot_path):
        print(f"[ERROR] Latest snapshot for '{filename}' is missing.")
        return False

    # 3. Create a temporary working copy (Geçici dosya oluştur)
    temp_working_file = os.path.join(VERSIONS_DIR, f"temp_{filename}")
    shutil.copy2(snapshot_path, temp_working_file)

    print(f"[INFO] Starting rollback for '{filename}' from v{current_version} to v{target_version}...")

    # 4. Apply patches sequentially in reverse 
    # Example: To go from V5 to V3, we apply the patch of V5, then the patch of V4.
    success = True
    for v in range(current_version, target_version, -1):
        # Find the delta_file for version 'v'
        delta_file = None
        for entry in history:
            if entry["version"] == v:
                delta_file = entry["delta_file"]
                break

        if not delta_file or not os.path.exists(delta_file):
            print(f"[ERROR] Patch file missing for version {v}. Rollback aborted.")
            success = False
            break

        print(f"[*] Applying patch to revert from v{v} to v{v-1}...")
        if not DeltaManager.apply_patch(temp_working_file, delta_file):
            print(f"[ERROR] Failed to apply patch for version {v}.")
            success = False
            break

    # 5. Verification and Finalization (Doğrulama ve Tamamlama)
    if success:
        restored_hash = get_file_hash(temp_working_file)
        if restored_hash == target_hash:
            print(f"[SUCCESS] Integrity check passed. Hash matches perfectly.")
            
            # Move the restored file back to the user's watched folder
            target_filepath = os.path.join(WATCHED_DIR, filename)
            shutil.move(temp_working_file, target_filepath)
            
            print(f"[SUCCESS] File '{filename}' successfully rolled back to v{target_version}.")
            print("[INFO] Note: If the monitor is running, it will detect this restore as a NEW modification (like 'git revert').")
            return True
        else:
            print(f"[ERROR] Integrity check failed! Expected {target_hash}, got {restored_hash}.")
            success = False

    # 6. Cleanup on failure (Hata durumunda geçici dosyayı temizle)
    if not success and os.path.exists(temp_working_file):
        os.remove(temp_working_file)
        print("[INFO] Temporary files cleaned up. Your original files are safe.")
    
    return False

# Bu dosyayı tek başına test etmek için geçici bir blok:
if __name__ == "__main__":
    
    pass
def rollback_folder_to_last():
    """
    Rolls back every file in the watched folder to its immediate previous version.
    Fulfills the 'Roll back the folder to the last version' requirement.
    """
    metadata = load_metadata(METADATA_FILE)
    if "files" not in metadata or not metadata["files"]:
        print("[INFO] No files found in the version history.")
        return False

    print("[INFO] Initiating folder-wide rollback to the previous state...")
    all_success = True

    for filename, file_data in metadata["files"].items():
        current_v = file_data["current_version"]
        if current_v > 1:
            print(f"\n[*] Processing folder rollback for: '{filename}'")
            if not rollback_file(filename, current_v - 1):
                all_success = False
        else:
            print(f"[-] '{filename}' is already at its base version (v1). Skipping.")

    if all_success:
        print("\n[SUCCESS] The entire folder was successfully rolled back to the last version.")
    else:
        print("\n[WARNING] Folder rollback completed with some errors.")
        
    return all_success
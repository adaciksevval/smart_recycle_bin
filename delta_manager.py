import subprocess
import os

class DeltaManager:
    """
    Handles OS-level diff and patch operations using the subprocess module.
    Implements the Reverse Delta architecture to save disk space.
    """

    @staticmethod
    def create_reverse_diff(current_file, snapshot_file, diff_output_path):
        try:
            # text=True parametresini KALDIRDIK. 
            # Python'un Windows satır sonu (CRLF) eklemesini engellemek için
            # işletim sisteminden (diff) gelen saf/ham veriyi okuyoruz.
            result = subprocess.run(
                ["diff", "-u", current_file, snapshot_file],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            if result.returncode == 2:
                print(f"[ERROR] Diff creation failed: {result.stderr.decode('utf-8', errors='ignore')}")
                return False
            
            if result.returncode == 0:
                print("[INFO] No changes detected. Patch discarded.")
                return False

            # Gelen saf veriyi (binary formatında) doğrudan diske yazıyoruz ("wb")
            # Böylece Windows araya girip satır sonlarını bozamıyor!
            with open(diff_output_path, "wb") as f_out:
                f_out.write(result.stdout)

            return True

        except Exception as e:
            print(f"[SYSTEM ERROR] Exception in create_reverse_diff: {e}")
            return False

    @staticmethod
    def apply_patch(target_file, patch_file):
        try:
            # patch komutuna '--binary' parametresi ekledikkk 
            # Bu, platformlar arası (Windows-Linux) satır sonu farklılıklarını görmezden gelmesini sağlar.
            result = subprocess.run(
                ["patch", "--binary", target_file, "-i", patch_file],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8"
            )

            if result.returncode == 0:
                print(f"[SUCCESS] Patch successfully applied to {target_file}.")
                return True
            else:
                print(f"[ERROR] Patch application failed!")
                print(f"--- Patch Tool Output ---\n{result.stdout}\n{result.stderr}")
                return False

        except Exception as e:
            print(f"[SYSTEM ERROR] Exception in apply_patch: {e}")
            return False
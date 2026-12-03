import os
import sys
import flet as ft

# Pastikan root workspace masuk ke sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from frontend.main_app import main

if __name__ == "__main__":
    runner = getattr(ft, "app", None) or getattr(ft, "run", None)
    if callable(runner):
        # Jalankan aplikasi Flet dengan assets folder untuk uploads foto
        runner(main, assets_dir="uploads")

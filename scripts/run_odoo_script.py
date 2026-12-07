"""
Launcher: menjalankan sebuah script Python di dalam `odoo-bin shell` (env Odoo tersedia sebagai `env`).

Pemakaian (dari folder E:\\tubes-crm):
    .\\venv\\Scripts\\python.exe scripts\\run_odoo_script.py scripts\\seed_uniqlo_crm.py
    .\\venv\\Scripts\\python.exe scripts\\run_odoo_script.py scripts\\test_uniqlo_crm.py

Database diambil dari `db_name` di odoo.conf (tubes_crm).
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        sys.exit("Pemakaian: python scripts/run_odoo_script.py <script.py>")
    script = Path(sys.argv[1]).resolve()
    header = (
        f"SCRIPT_DIR = r'{script.parent}'\n"
        f"PROJECT_ROOT = r'{ROOT}'\n"
    )
    source = header + script.read_text(encoding="utf-8")
    cmd = [
        sys.executable, str(ROOT / "odoo" / "odoo-bin"), "shell",
        "-c", str(ROOT / "odoo.conf"),
        "--no-http", "--log-level=warn",
    ]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    result = subprocess.run(cmd, input=source, text=True, encoding="utf-8", env=env)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()

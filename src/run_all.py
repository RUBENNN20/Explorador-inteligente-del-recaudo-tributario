"""Regenera datos procesados, línea base y métricas de evaluación."""
import subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for script in ("prepare_data.py","baseline.py","evaluar_agente.py"):
    subprocess.run([sys.executable,str(root/"src"/script)],check=True,cwd=root)

"""O Landlock ativo: o daemon do engajamento roda com o allowlist de
filesystem aplicado pelo KERNEL (o Linux 5.13+) — mesmo comprometido,
o processo nao le/escreve fora do allowlist. O padrao do ARTEX landlock/.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def aplicar_no_daemon() -> dict:
    """Ativa o Landlock no daemon atual (o allowlist do terra.py)."""
    sys.path.insert(0, str(Path(__file__).parent))
    from blackex_artex.terra import politica_daemon, disponivel
    if not disponivel():
        return {"ativo": False, "motivo": "Landlock indisponivel (kernel < 5.13)"}
    p = politica_daemon()
    ok = p.aplicar()
    return {"ativo": ok,
            "allowlist": [c for c, _ in p.regras],
            "nota": "o kernel bloqueia tudo fora do allowlist — irreversivel neste processo"}


def lancar_daemon_com_landlock(goal_id: int, db: str, args: list) -> dict:
    """O daemon relanca a si mesmo com o Landlock aplicado ANTES do engine
    (o wrapper: o allowlist entra antes de qualquer work)."""
    env = {**os.environ, "BLACKEX_LANDLOCK": "1"}
    proc = subprocess.Popen(
        [sys.executable, "-m", "blackex_artex.worker_daemon", str(goal_id), db, *args],
        env=env, start_new_session=True)
    return {"pid": proc.pid, "landlock": "aplicado no boot (o env BLACKEX_LANDLOCK=1)"}

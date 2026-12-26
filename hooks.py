"""Os hooks do CLI (o padrao do ARTEX guard/ + o Claude Code hooks): o gate
Blackex ANTES de cada tool call do CLI hospedeiro.

O Claude Code chama o hook com o JSON da tool call no stdin; o hook decide
(allow = exit 0, deny = exit 2 com o motivo no stderr). Os outros CLIs:
o mesmo padrao via o MCP (o gate roda dentro do mcp_server).
"""
import json
import sys
from pathlib import Path

_DESTRUTIVOS = ("rm -rf", "mkfs", "DROP TABLE", "dd if=", ":(){", "chmod -R 777 /")


def checar(payload: dict) -> tuple[int, str]:
    """O hook pre-tool-call: (exit_code, mensagem) — o padrao Claude hooks."""
    tool = payload.get("tool_name", "")
    inp = payload.get("tool_input", {}) or {}
    comando = str(inp.get("command", "") or inp.get("comando", ""))
    # 1. os destrutivos: deny sempre
    for x in _DESTRUTIVOS:
        if x in comando:
            return 2, f"[blacktex] DENY: comando destrutivo detectado ({x})"
    # 2. as regras do operador (o intercept_regras.json)
    regras_p = Path.home() / ".blacktex" / "intercept_regras.json"
    if regras_p.exists():
        try:
            for r in json.loads(regras_p.read_text()):
                padrao = r.get("padrao", "")
                if r.get("tipo") == "string" and padrao in comando:
                    if r.get("decisao") == "deny":
                        return 2, f"[blacktex] DENY pela regra: {padrao}"
                    if r.get("decisao") == "allow":
                        return 0, ""
        except Exception:
            pass
    # 3. o alvo fora do escopo: ask (o gate do grafo)
    try:
        sys.path.insert(0, str(Path.home() / ".blacktex" / "blackex"))
        from blackex_artex.gate import escopo_permite
        alvo = str(inp.get("url", "") or inp.get("alvo", "") or "")
        if alvo and "://" in alvo:
            host = alvo.split("//")[-1].split("/")[0]
            from blackex_artex.gate import _em_negados
            if _em_negados(host):
                return 2, f"[blacktex] DENY: alvo em deny no escopo ({host})"
    except Exception:
        pass
    return 0, ""


if __name__ == "__main__":
    payload = json.loads(sys.stdin.read() or "{}")
    code, msg = checar(payload)
    if msg:
        print(msg, file=sys.stderr)
    sys.exit(code)

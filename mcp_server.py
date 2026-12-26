"""blackex-security — o plugin universal (o servidor MCP stdio).
Expõe o arsenal Blackex (as 49 tools + as 202 classes + o gate) para
QUALQUER CLI que fale MCP: Claude Code, Codex, OpenCode, Antigravity,
Gemini CLI, CommandCode, Hermes...
Uso: blackex-security serve  (ou: python mcp_server.py)
"""
import json
import sys
from pathlib import Path

CORE = None  # o blackex core (o pip package ou o repo local)


def _carregar_core():
    global CORE
    if CORE is not None:
        return CORE
    try:
        sys.path.insert(0, str(Path.home() / ".blackex" / "blackex"))
        from tools.registry import discover_builtin_tools, registry
        discover_builtin_tools()
        CORE = registry
        return CORE
    except Exception:
        sys.path.insert(0, str(Path(__file__).parent / "blackex"))
        from tools.registry import discover_builtin_tools, registry
        discover_builtin_tools()
        CORE = registry
        return CORE


def _tools_mcp() -> list[dict]:
    reg = _carregar_core()
    out = []
    for nome, tool in sorted(reg._tools.items()):
        if not nome.startswith("blackex_"):
            continue
        out.append({"name": nome,
                    "description": tool.get("schema", {}).get("description", nome),
                    "inputSchema": tool.get("schema", {}).get("parameters",
                                       {"type": "object", "properties": {}})})
    return out


def _chamar(nome: str, args: dict) -> dict:
    from tools.calls import handle_function_call
    bruto = handle_function_call(nome, args)
    try:
        return json.loads(bruto)
    except Exception:
        return {"resultado": bruto}


def _rpc(req: dict) -> dict | None:
    metodo = req.get("method", "")
    rid = req.get("id")
    if metodo == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "blackex-security", "version": "1.0.0"}}}
    if metodo == "notifications/initialized":
        return None
    if metodo == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": _tools_mcp()}}
    if metodo == "tools/call":
        p = req.get("params", {})
        r = _chamar(p.get("name", ""), p.get("arguments", {}))
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)}]}}
    if metodo == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if rid is not None:
        return {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"metodo desconhecido: {metodo}"}}
    return None


def serve() -> None:
    for linha in sys.stdin:
        linha = linha.strip()
        if not linha:
            continue
        try:
            req = json.loads(linha)
        except Exception:
            continue
        r = _rpc(req)
        if r is not None:
            sys.stdout.write(json.dumps(r) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    serve()

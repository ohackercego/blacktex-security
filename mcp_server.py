"""blacktex-security — o plugin universal (o servidor MCP stdio).
Expõe o arsenal Blacktex (as 49 tools + as 202 classes + o gate) para
QUALQUER CLI que fale MCP: Claude Code, Codex, OpenCode, Antigravity,
Gemini CLI, CommandCode, Hermes...
Uso: blacktex-security serve  (ou: python mcp_server.py)
"""
import json
import os
import sys

def python_cmd() -> str:
    """O python certo (o Windows: python; o Linux: python3)"""
    return sys.executable or "python3"

def config_dir() -> Path:
    """O ~/.blacktex universal (o Windows: %USERPROFILE%\\.blacktex)"""
    return Path.home() / ".blacktex"
from pathlib import Path

CORE = None  # o blacktex core (o pip package ou o repo local)


def _carregar_core():
    global CORE
    if CORE is not None:
        return CORE
    try:
        sys.path.insert(0, str(Path.home() / ".blacktex" / "blacktex"))
        from tools.registry import discover_builtin_tools, registry
        discover_builtin_tools()
        CORE = registry
        return CORE
    except Exception:
        sys.path.insert(0, str(Path(__file__).parent / "blacktex"))
        from tools.registry import discover_builtin_tools, registry
        discover_builtin_tools()
        CORE = registry
        return CORE


def _tools_mcp() -> list[dict]:
    reg = _carregar_core()
    out = []
    for nome, tool in sorted(reg._tools.items()):
        if not nome.startswith("blacktex_"):
            continue
        schema = getattr(tool, "schema", None) or {}
        out.append({"name": nome,
                    "description": schema.get("description", nome),
                    "inputSchema": schema.get("parameters",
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
            "serverInfo": {"name": "blacktex-security", "version": "1.0.0"}}}
    if metodo == "notifications/initialized":
        return None
    if metodo == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": _tools_mcp() + _extras()}}
    if metodo == "tools/call":
        p = req.get("params", {})
        nome = p.get("name", "")
        if nome.startswith("blacktex_hackbot_") or nome in ("blacktex_memoria_sugerir", "blacktex_jepa_prever", "blacktex_sourceintel", "blacktex_ratelimit"):
            r = _chamar_extra(nome, p.get("arguments", {}))
        else:
            r = _chamar(nome, p.get("arguments", {}))
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)}]}}
    if metodo == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if rid is not None:
        return {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"metodo desconhecido: {metodo}"}}
    return None


# As tools extras do arsenal (o que o registry do core nao cobre direto):
# - o Hackbot (o relatorio de licoes + o ensinar)
# - a memoria preditiva (sugerir/evitar)
# - o jepa (o Mundo)
# - o sourceintel (extrair rotas/segredos do codigo)
# - o llmpool (o rate limit + o failover)
def _extras() -> list[dict]:
    return [
        {"name": "blacktex_hackbot_relatorio",
         "description": "O relatorio de licoes do Hackbot: o que funcionou, o que falhou, com taxas — o aprendizado de todos os pentests",
         "inputSchema": {"type": "object", "properties": {"contexto": {"type": "string"}}}},
        {"name": "blacktex_memoria_sugerir",
         "description": "A memoria preditiva: as tecnicas ordenadas pela eficacia historica para o contexto (sem token de LLM)",
         "inputSchema": {"type": "object", "properties": {"contexto": {"type": "string"}}}},
        {"name": "blacktex_jepa_prever",
         "description": "O modelo preditivo: registra a forma da resposta e detecta o desvio (a mudanca de comportamento do alvo)",
         "inputSchema": {"type": "object", "properties": {"rota": {"type": "string"}, "corpo": {"type": "string"}, "status": {"type": "integer"}}}},
        {"name": "blacktex_sourceintel",
         "description": "A extracao de rotas/endpoints e segredos embutidos no codigo-fonte do alvo",
         "inputSchema": {"type": "object", "properties": {"codigo": {"type": "string"}}}},
        {"name": "blacktex_intercept_rule",
     "description": "O intercept do ARTEX: regra de aprovacao por string, regex ou argv prefix (1-8 tokens) — o gate pergunta antes do comando casar; cada decisao fica registrada (human/rule/model/system/turbo)",
     "inputSchema": {"type": "object", "properties": {"tipo": {"type": "string", "enum": ["string", "regex", "argv"]}, "padrao": {"type": "string"}, "decisao": {"type": "string", "enum": ["ask", "allow", "deny"]}}}},
    {"name": "blacktex_intercept_check",
     "description": "O teste do intercept: o comando casaria com alguma regra? O que o gate faria (ask/allow/deny) e quem decide",
     "inputSchema": {"type": "object", "properties": {"comando": {"type": "string"}, "argv": {"type": "array", "items": {"type": "string"}}}}},
    {"name": "blacktex_turbo_mode",
     "description": "O TURBO MODE do ARTEX (Control without slowing down): as aprovacoes automaticas dentro do escopo aprovado, o deny sempre bloqueia, cada decisao registrada como decided_by: turbo",
     "inputSchema": {"type": "object", "properties": {"on": {"type": "boolean"}}}},
    {"name": "blacktex_bridge",
     "description": "O chatbridge inbound: o pedido com a attribution da EMPRESA — a RoE e o escopo ligam automaticamente, o engajamento nasce com a attribution no grafo",
     "inputSchema": {"type": "object", "properties": {"empresa": {"type": "string"}, "alvo": {"type": "string"}, "pedido": {"type": "string"}}, "required": ["empresa", "alvo", "pedido"]}},
    {"name": "blacktex_landlock",
     "description": "O Landlock ativo: o allowlist de filesystem aplicado pelo KERNEL no daemon (o Linux 5.13+) — mesmo comprometido, o processo nao sai do allowlist",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "blacktex_hook_check",
     "description": "O hook pre-tool-call universal: testa se um comando/tool call passaria no gate (os destrutivos, as regras do operador, o escopo)",
     "inputSchema": {"type": "object", "properties": {"comando": {"type": "string"}, "alvo": {"type": "string"}}}},
    {"name": "blacktex_ratelimit",
         "description": "O rate limiter por provedor: 20/s e 40/min por padrao, personalizavel pelo env BLACKEX_RATELIMIT_<NOME>",
         "inputSchema": {"type": "object", "properties": {"provedor": {"type": "string"}}}},
    ]


def _chamar_extra(nome: str, args: dict) -> dict:
    from pathlib import Path as _P
    db = str(_P.home() / ".blacktex" / "blacktex_grafos.db")
    if nome == "blacktex_hackbot_relatorio":
        from blacktex_artex.hackbot import Hackbot
        return {"relatorio": Hackbot(db).relatorio_licoes(args.get("contexto", "web:site"))}
    if nome == "blacktex_memoria_sugerir":
        from blacktex_artex.memoria import MemoriaPreditiva
        return {"sugestoes": MemoriaPreditiva(db).sugerir(args.get("contexto", "web:site"))}
    if nome == "blacktex_jepa_prever":
        from blacktex_artex.finais import Mundo
        return Mundo().observar(args.get("rota", ""), args.get("corpo", ""), int(args.get("status", 200)))
    if nome == "blacktex_sourceintel":
        from blacktex_artex.finais import extrair_fonte
        return extrair_fonte(args.get("codigo", ""))
    if nome == "blacktex_intercept_rule":
        from blacktex_artex.intercept import registrar_regra
        return registrar_regra(args.get("tipo", "string"), args.get("padrao", ""), args.get("decisao", "ask"))
    if nome == "blacktex_intercept_check":
        from blacktex_artex.intercept import checar_comando
        return checar_comando(args.get("comando", ""), args.get("argv"))
    if nome == "blacktex_turbo_mode":
        from tools.blacktex_engagement_tools import blacktex_turbo
        return json.loads(blacktex_turbo({"on": bool(args.get("on", True))}))
    if nome == "blacktex_bridge":
        import chatbridge as _cb
        return _cb.bridge(args)
    if nome == "blacktex_landlock":
        import landlock_activate as _ll
        return _ll.aplicar_no_daemon()
    if nome == "blacktex_hook_check":
        import hooks as _hk
        code, msg = _hk.checar({"tool_input": {"command": args.get("comando", ""), "url": args.get("alvo", "")}})
        return {"exit": code, "decisao": "allow" if code == 0 else "deny", "mensagem": msg}
    if nome == "blacktex_ratelimit":
        from blacktex_artex.llmpool import rate_limit_do_env
        rl = rate_limit_do_env(args.get("provedor", "nvidia"))
        return {"por_segundo": rl.por_segundo, "por_minuto": rl.por_minuto}
    return {"erro": "extra desconhecido"}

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
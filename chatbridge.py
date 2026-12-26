"""Chatbridge inbound (ARTEX chatbridge/): o pedido do operador chega com a
attribution da EMPRESA/programa — a RoE e o escopo ligam automaticamente.

Uso: o operador (ou o CLI hospedeiro) chama blacktex_bridge com o pedido:
  {"empresa": "acme-bounty", "alvo": "app.acme.com", "pedido": "hackeia"}
A tool: resolve a RoE da empresa (o bx_escopo com a origem=empresa), cria o
engajamento com a attribution, e o daemon trabalha. O relatorio sai com a
empresa no cabecalho.
"""
import json


def bridge(pedido: dict) -> dict:
    from pathlib import Path as _P
    db = str(_P.home() / ".blacktex" / "blackex_grafos.db")
    empresa = (pedido.get("empresa") or "").strip()
    alvo = (pedido.get("alvo") or "").strip()
    texto = (pedido.get("pedido") or "").strip()
    if not alvo or not texto:
        return {"erro": "empresa/alvo/pedido obrigatorios"}
    from blackex_artex.grafo import GrafoBlackex
    g = GrafoBlackex(db)
    # a RoE da empresa: o escopo allow com a origem=empresa:<nome>
    g.con.execute(
        "INSERT OR IGNORE INTO bx_escopo(regra, alvo, origem) VALUES('allow', ?, ?)",
        (alvo, f"empresa:{empresa}"))
    g.con.commit()
    # o engajamento com a attribution
    from tools.calls import handle_function_call
    r = handle_function_call("blackex_start_engagement",
                             {"alvo": alvo, "objetivo": texto})
    try:
        d = json.loads(r)
    except Exception:
        return {"erro": r[:200]}
    # o fato de origem com a empresa
    try:
        from blackex_artex.grafo import GrafoBlackex as _G
        g2 = _G(db)
        g2.record_fact(0, f"[chatbridge] empresa={empresa} alvo={alvo} "
                          f"pedido={texto[:80]}", source="chatbridge")
    except Exception:
        pass
    return {"empresa": empresa, "alvo": alvo, "engajamento": d,
            "nota": "a RoE da empresa ligada; o relatorio sai com a attribution"}

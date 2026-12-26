# blacktex-security — o plugin universal de pentest autorizado

O arsenal Blacktex (as 202 classes + o gate + a evidência + o Hackbot) dentro de
QUALQUER CLI de IA: Claude Code, Codex, OpenCode, Antigravity, Gemini, Hermes.

## Instalação
```bash
git clone https://github.com/ohackercego/blacktex-security.git
cd blacktex-security
python3 install.py     # registra o MCP server em todos os CLIs encontrados
```
Ou manualmente (o MCP stdio):
```bash
claude mcp add --transport stdio --scope user blacktex-security -- python3 $(pwd)/mcp_server.py
```

## A doutrina
O plugin fornece o CONTEXTO de autorização (a RoE do operador, o escopo) para
o CLI que o hospeda. O que bloqueia é código: o gate RoE, o deny, o egresso.
Use apenas contra sistemas que você tem autorização para testar.

## Origens
- [ARTEX](https://github.com/BaaRai/ARTEX) (AGPL-3.0) · [Decepticon](https://github.com/BitterSecurity/Decepticon) (Apache 2.0) · [Hermes](https://github.com/NousResearch/hermes-agent) (MIT)

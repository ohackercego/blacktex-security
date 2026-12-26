"""O instalador universal: registra o blacktex-security em TODOS os CLIs."""
import json
import os
import shutil
from pathlib import Path

HOME = Path.home()
CMD = [str(Path(__file__).parent / "mcp_server.py")]

CLIS = {
    "claude": {  # Claude Code: ~/.claude.json (user scope)
        "arquivo": HOME / ".claude.json",
        "caminho": lambda d: d.setdefault("mcpServers", {}),
        "entry": {"type": "stdio", "command": "python" if os.name == "nt" else "python3", "args": CMD},
    },
    "codex": {  # Codex: ~/.codex/config.toml
        "toml": (HOME / ".codex" / "config.toml",
                 """[mcp_servers.blacktex-security]
command = "python3"
args = [\\"%s\\"]
tool_timeout_sec = 3600""" % CMD[0]),
    },
    "opencode": {  # ~/.config/opencode/opencode.json
        "arquivo": HOME / ".config" / "opencode" / "opencode.json",
        "caminho": lambda d: d.setdefault("mcp", {}).setdefault("blacktex-security", {}),
        "entry": {"type": "local", "command": ["python" if os.name == "nt" else "python3", *CMD],
                  "timeout": {"execution": 3600000}},
    },
    "antigravity": {  # ~/.gemini/config/mcp_config.json
        "arquivo": HOME / ".gemini" / "config" / "mcp_config.json",
        "caminho": lambda d: d.setdefault("mcp", {}).setdefault("servers", {}).setdefault(
            "blacktex-security", {}),
        "entry": {"type": "local", "command": ["python" if os.name == "nt" else "python3", *CMD]},
    },
    "gemini": {  # o mesmo arquivo do antigravity
        "arquivo": HOME / ".gemini" / "config" / "mcp_config.json",
        "caminho": lambda d: d.setdefault("mcp", {}).setdefault("servers", {}).setdefault(
            "blacktex-security", {}),
        "entry": {"type": "local", "command": ["python" if os.name == "nt" else "python3", *CMD]},
    },
    "hermes": {  # ~/.hermes/config.yaml (o bloco mcp_servers do hermes)
        "yaml": (HOME / ".hermes" / "config.yaml",
                 """mcp_servers:
  blacktex-security:
    command: python3
    args: ["%s"]""" % CMD[0]),
    },
}


def main() -> None:
    instalados = []
    for nome, spec in CLIS.items():
        try:
            if "arquivo" in spec:
                arq = spec["arquivo"]
                arq.parent.mkdir(parents=True, exist_ok=True)
                d = json.loads(arq.read_text()) if arq.exists() else {}
                spec["caminho"](d).update(spec["entry"])
                arq.write_text(json.dumps(d, indent=2))
            elif "toml" in spec:
                arq, bloco = spec["toml"]
                arq.parent.mkdir(parents=True, exist_ok=True)
                atual = arq.read_text() if arq.exists() else ""
                if "blacktex-security" not in atual:
                    arq.write_text(atual + "\n" + bloco + "\n")
            elif "yaml" in spec:
                arq, bloco = spec["yaml"]
                if arq.exists() and "blacktex-security" in arq.read_text():
                    instalados.append(nome)
                    continue
                arq.parent.mkdir(parents=True, exist_ok=True)
                atual = arq.read_text() if arq.exists() else ""
                arq.write_text(atual + "\n" + bloco + "\n")
            instalados.append(nome)
        except Exception as e:
            print(f"  {nome}: falhou ({type(e).__name__}: {e})")
    print("blacktex-security instalado em:", ", ".join(instalados))


if __name__ == "__main__":
    main()

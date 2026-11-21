import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .agent import Agent

BASE_DIR = Path(__file__).resolve().parent.parent


def load_config():
    with open(BASE_DIR / "config.yaml", encoding="utf-8") as file:
        return yaml.safe_load(file)


def show_tool(name, args):
    detail = args.get("name") or args.get("query") or args.get("path") or ""
    print(f"  · {name} {detail}".rstrip())


def main():
    load_dotenv(BASE_DIR / ".env")
    agent = Agent(load_config(), BASE_DIR)

    print(f"Litron listo con {agent.config['models'][0]['name']}. Comandos: /reset, /notas, /skills, /mcp, /salir")

    for server, status in agent.mcp.status.items():
        print(f"  MCP {server}: {status}")

        if status.startswith("error"):
            print("  Revisa las líneas anteriores: el servidor escribe ahí su error al fallar.")

    try:
        while True:
            try:
                text = input("\nTú > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if not text:
                continue

            match text:
                case "/salir":
                    break

                case "/reset":
                    agent.reset()
                    print("Conversación reiniciada.")

                case "/notas":
                    print("\n".join(agent.vault.list_notes()) or "(sin notas)")

                case "/skills":
                    for item in agent.skills.catalog():
                        print(f"- {item['name']}: {item['description']}")

                case "/mcp":
                    for server, status in agent.mcp.status.items():
                        print(f"- {server}: {status}")

                    for name in agent.mcp.routes:
                        print(f"    {name}")

                    if not agent.mcp.status:
                        print("(sin servidores MCP configurados)")

                case _:
                    try:
                        reply = agent.run(text, on_tool=show_tool)
                        print("\nLitron > " + reply)

                        if agent.last_model != agent.config["models"][0]["name"]:
                            print(f"  (respondió {agent.last_model})")

                    except Exception as error:
                        print(f"Error: {error}", file=sys.stderr)

    finally:
        agent.close()


if __name__ == "__main__":
    main()

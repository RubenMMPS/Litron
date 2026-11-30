import sys
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .agent import Agent

BASE_DIR = Path(__file__).resolve().parent.parent
AFFIRMATIVE = ("s", "si", "sí", "y", "yes")


def load_config():
    with open(BASE_DIR / "config.yaml", encoding="utf-8") as file:
        return yaml.safe_load(file)


def show_tool(name, args):
    detail = args.get("name") or args.get("query") or args.get("path") or ""
    print(f"  · {name} {detail}".rstrip())


def ask(summary):
    print("\n" + summary)
    try:
        answer = input("¿Permitirlo? [s/N] > ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in AFFIRMATIVE


def stamp_label(path):
    try:
        return datetime.strptime(path.stem, "%Y%m%d-%H%M%S-%f").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return path.stem


def show_backups(vault, name):
    try:
        found = vault.backups(name)
    except ValueError as error:
        return f"error: {error}"
    if not found:
        return "no hay copias de esa nota"
    return "\n".join(f"{number}: {stamp_label(path)}" for number, path in enumerate(found, start=1))


def undo(vault, name, number):
    try:
        found = vault.backups(name)
        if not found:
            return "no hay copias de esa nota"
        if not 1 <= number <= len(found):
            return f"elige un número entre 1 y {len(found)}"
        chosen = vault.restore(name, number - 1)
    except (ValueError, FileNotFoundError) as error:
        return f"error: {error}"
    return f"restaurada la copia del {stamp_label(chosen)}; la versión anterior también quedó guardada"


def main():
    load_dotenv(BASE_DIR / ".env")
    agent = Agent(load_config(), BASE_DIR, confirm=ask)
    print(
        f"Litron listo con {agent.config['models'][0]['name']}. "
        "Comandos: /reset, /notas, /skills, /mcp, /copias, /deshacer, /salir"
    )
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

            command, _, rest = text.partition(" ")

            match command:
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

                case "/copias":
                    print(
                        show_backups(agent.vault, rest.strip())
                        if rest.strip()
                        else "uso: /copias <nota>"
                    )

                case "/deshacer":
                    parts = rest.split()

                    if not parts:
                        print("uso: /deshacer <nota> [número de copia]")
                        continue

                    number = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                    print(undo(agent.vault, parts[0], number))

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

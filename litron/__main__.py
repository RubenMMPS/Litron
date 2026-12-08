import sys
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .agent import Agent
from .sessions import short
from .voice import Voice

BASE_DIR = Path(__file__).resolve().parent.parent
AFFIRMATIVE = ("s", "si", "sí", "y", "yes")


def load_config():
    with open(BASE_DIR / "config.yaml", encoding="utf-8") as file:
        return yaml.safe_load(file)


def show_event(event):
    match event["type"]:
        case "tool.start":
            args = event["args"]
            detail = args.get("name") or args.get("query") or args.get("path") or ""
            print(f"  · {event['name']} {detail}".rstrip())
        case "notice":
            print(f"  ({event['text']})")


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


def format_sessions(items, current_id, limit=15):
    rows = []
    for number, item in enumerate(items[:limit], start=1):
        mark = " (actual)" if item["id"] == current_id else ""
        when = item["updated"].replace("T", " ")[:16]
        rows.append(f"{number}: {when}  {item['title']}  [{len(item['turns'])} turnos]{mark}")
    if len(items) > limit:
        rows.append(f"... y {len(items) - limit} más")
    return "\n".join(rows) or "no hay conversaciones guardadas"


def format_recap(data, count=2):
    rows = []
    for turn in data["turns"][-count:]:
        rows.append(f"  Tú: {short(turn['user'], 120)}\n  Litron: {short(turn['reply'], 160)}")
    return "\n".join(rows)


def resume_session(agent, ref):
    try:
        items = agent.sessions.list()
        session_id = agent.sessions.resolve(ref, items)
        data = agent.resume(session_id)
    except (ValueError, FileNotFoundError) as error:
        return f"error: {error}"
    return f"Conversación retomada: {data['title']} ({len(data['turns'])} turnos). Últimos mensajes:\n{format_recap(data)}"


def search_sessions(agent, query):
    found = agent.sessions.search(query)
    if not found:
        return "sin resultados"
    ids = [item["id"] for item in agent.sessions.list()]
    return "\n".join(f"{ids.index(item['id']) + 1}: {item['title']} — {item['snippet']}" for item in found)


def title_session(agent, title):
    if not title:
        return "uso: /titulo <texto>"
    if not agent.turns:
        return "esta conversación aún no tiene mensajes guardados"
    agent.sessions.set_title(agent.session_id, title)
    return "título actualizado"


def delete_session(agent, ref, confirm):
    try:
        session_id = agent.sessions.resolve(ref)
    except ValueError as error:
        return f"error: {error}"
    if session_id == agent.session_id and agent.turns:
        return "no puedes borrar la conversación actual; usa /nueva primero"
    data = agent.sessions.load(session_id)
    title = data["title"] if data else session_id
    if not confirm(f"Se borrará para siempre la conversación: {title}"):
        return "cancelado"
    return "conversación borrada" if agent.sessions.delete(session_id) else "no existía"


def project_terms(agent):
    names = [note.split("/")[-1] for note in agent.vault.list_notes() if note.startswith("proyectos/")]
    return names


def start_voice(agent):
    voice = Voice(agent.config.get("voice"), BASE_DIR, terms=lambda: project_terms(agent))
    print("Cargando los modelos de voz (la primera vez se descargan)...")
    voice.load()
    return voice


def hear(voice):
    print("  Grabando... pulsa Enter cuando termines.")
    try:
        return voice.listen(lambda: input())
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


def speak(voice, reply):
    try:
        voice.speak(reply)
    except Exception as error:
        print(f"  (voz: {error})")


def main():
    load_dotenv(BASE_DIR / ".env")
    agent = Agent(load_config(), BASE_DIR, confirm=ask)
    print(
        f"Litron listo con {agent.config['models'][0]['name']}. "
        "Comandos: /nueva, /sesiones, /continuar, /buscar, /titulo, /borrar, /voz, /texto, /notas, /skills, /mcp, /copias, /deshacer, /salir"
    )
    for server, status in agent.mcp.status.items():
        print(f"  MCP {server}: {status}")
        if status.startswith("error"):
            print("  Revisa las líneas anteriores: el servidor escribe ahí su error al fallar.")
    saved = len(agent.sessions.list())
    if saved:
        print(f"Hay {saved} conversaciones guardadas (/sesiones). Empiezas una nueva.")
    engine = None
    voice = None
    try:
        while True:
            try:
                text = input("\nTú (Enter = hablar) > " if voice else "\nTú > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            spoken = False
            if not text and voice:
                text = hear(voice)
                spoken = True
                if not text:
                    print("  No he oído nada.")
                    continue
                print(f"Tú (voz) > {text}")
            if not text:
                continue
            command, _, rest = ("", "", text) if spoken else text.partition(" ")
            rest = rest.strip()
            match command:
                case "/salir":
                    break
                case "/reset" | "/nueva":
                    agent.reset()
                    print("Nueva conversación. La anterior queda guardada.")
                case "/sesiones":
                    print(format_sessions(agent.sessions.list(), agent.session_id))
                case "/continuar":
                    print(resume_session(agent, rest) if rest else "uso: /continuar <número o id> (mira /sesiones)")
                case "/buscar":
                    print(search_sessions(agent, rest) if rest else "uso: /buscar <texto>")
                case "/titulo":
                    print(title_session(agent, rest))
                case "/borrar":
                    print(delete_session(agent, rest, ask) if rest else "uso: /borrar <número o id>")
                case "/voz":
                    try:
                        engine = engine or start_voice(agent)
                        voice = engine
                        agent.voice_mode = True
                        print("Modo voz activado: pulsa Enter para hablar y Enter para terminar. /texto lo desactiva.")
                    except Exception as error:
                        voice = None
                        agent.voice_mode = False
                        print(f"error: {error}")
                case "/texto":
                    voice = None
                    agent.voice_mode = False
                    print("Modo texto.")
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
                    print(show_backups(agent.vault, rest) if rest else "uso: /copias <nota>")
                case "/deshacer":
                    parts = rest.split()
                    if not parts:
                        print("uso: /deshacer <nota> [número de copia]")
                    else:
                        number = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                        print(undo(agent.vault, parts[0], number))
                case _:
                    try:
                        reply = agent.run(text, on_event=show_event)
                        print("\nLitron > " + reply)
                        if agent.last_model != agent.config["models"][0]["name"]:
                            print(f"  (respondió {agent.last_model})")
                        for model, reason in agent.failures:
                            print(f"  ({model} falló: {reason})")
                        if voice:
                            speak(voice, reply)
                    except Exception as error:
                        print(f"Error: {error}", file=sys.stderr)
    finally:
        agent.close()


if __name__ == "__main__":
    main()

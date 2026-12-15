import json

from .base import tool

NAME = {"type": "string", "description": "Ruta de la nota sin extensión, por ejemplo proyectos/inspiria"}
TEXT = {"type": "string", "description": "Contenido en markdown"}

SPECS = [
    tool("list_notes", "Lista todas las notas de la memoria.", {}, []),
    tool("read_note", "Lee una nota de la memoria.", {"name": NAME}, ["name"]),
    tool(
        "search_notes",
        "Busca texto en todas las notas de la memoria.",
        {"query": {"type": "string", "description": "Texto a buscar"}},
        ["query"],
    ),
    tool("note_links", "Devuelve los enlaces [[...]] de una nota y las notas que la enlazan.", {"name": NAME}, ["name"]),
    tool(
        "write_note",
        "Crea una nota nueva o reemplaza una existente por completo (el reemplazo requiere confirmación de Rubén). Usa [[enlaces]] para conectarla con otras notas.",
        {"name": NAME, "content": TEXT},
        ["name", "content"],
    ),
    tool(
        "append_note",
        "Añade contenido al final de una nota, creándola si no existe.",
        {"name": NAME, "content": TEXT},
        ["name", "content"],
    ),
    tool(
        "replace_in_note",
        "Cambia un fragmento exacto de una nota por otro texto, sin tocar el resto (requiere confirmación de Rubén). Lee antes la nota y copia el fragmento tal cual; con new vacío lo elimina.",
        {
            "name": NAME,
            "old": {"type": "string", "description": "Fragmento exacto a sustituir, único en la nota"},
            "new": {"type": "string", "description": "Texto nuevo"},
        },
        ["name", "old", "new"],
    ),
    tool(
        "delete_note",
        "Borra una nota de la memoria (requiere confirmación de Rubén y deja una copia recuperable). Úsala solo cuando Rubén pida borrar esa nota.",
        {"name": NAME},
        ["name"],
    ),
]


def list_notes(agent, args):
    return "\n".join(agent.vault.list_notes()) or "(sin notas)"


def read_note(agent, args):
    return agent.vault.read(args["name"])


def search_notes(agent, args):
    return "\n".join(agent.vault.search(args["query"])) or "(sin resultados)"


def note_links(agent, args):
    out = agent.vault.links(args["name"])
    back = agent.vault.backlinks(args["name"])
    return json.dumps({"enlaza_a": out, "enlazada_desde": back}, ensure_ascii=False)


def write_note(agent, args):
    return agent.write_note(args["name"], args["content"])


def append_note(agent, args):
    return "añadido a: " + agent.vault.append(args["name"], args["content"])


def replace_in_note(agent, args):
    return agent.replace_in_note(args["name"], args["old"], args.get("new", ""))


def delete_note(agent, args):
    return agent.delete_note(args["name"])


HANDLERS = {
    "list_notes": list_notes,
    "read_note": read_note,
    "search_notes": search_notes,
    "note_links": note_links,
    "write_note": write_note,
    "append_note": append_note,
    "replace_in_note": replace_in_note,
    "delete_note": delete_note,
}

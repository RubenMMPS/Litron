from .base import tool

SPECS = [
    tool(
        "load_skill",
        "Carga las instrucciones completas de una skill del catálogo.",
        {"name": {"type": "string", "description": "Nombre de la skill"}},
        ["name"],
    ),
]


def load_skill(agent, args):
    return agent.skills.load(args["name"])


HANDLERS = {"load_skill": load_skill}

from .base import tool

PROJECT = {"type": "string", "description": "Nombre del proyecto, por ejemplo litrovegas"}
STATE = {"type": "string", "enum": ["idea", "en-curso", "pausado", "terminado"]}
PRIORITY = {"type": "string", "enum": ["alta", "media", "baja"]}
STACK = {"type": "string", "description": "Tecnologías, separadas por comas"}
UPDATE_FIELDS = ("state", "priority", "stack", "repo", "objective", "current_status")

SPECS = [
    tool(
        "project_list",
        "Resume todos los proyectos personales: estado, prioridad, última actualización, próximo paso y último avance.",
        {},
        [],
    ),
    tool(
        "project_create",
        "Crea un proyecto personal nuevo con el formato de seguimiento y lo añade al índice.",
        {
            "name": PROJECT,
            "objective": {"type": "string", "description": "Qué es o qué busca el proyecto"},
            "stack": STACK,
            "priority": PRIORITY,
            "state": STATE,
        },
        ["name"],
    ),
    tool(
        "project_log",
        "Registra un avance con la fecha de hoy en un proyecto.",
        {"name": PROJECT, "text": {"type": "string", "description": "Qué se hizo"}},
        ["name", "text"],
    ),
    tool(
        "project_update",
        "Cambia campos de un proyecto: estado, prioridad, stack, repositorio, objetivo o estado actual. Solo se modifican los campos indicados.",
        {
            "name": PROJECT,
            "state": STATE,
            "priority": PRIORITY,
            "stack": STACK,
            "repo": {"type": "string", "description": "URL del repositorio"},
            "objective": {"type": "string", "description": "Nuevo objetivo"},
            "current_status": {"type": "string", "description": "Descripción de dónde está el proyecto ahora"},
        },
        ["name"],
    ),
    tool(
        "project_step",
        "Añade un próximo paso a un proyecto (action add) o marca uno como completado (action done).",
        {
            "name": PROJECT,
            "action": {"type": "string", "enum": ["add", "done"]},
            "text": {"type": "string", "description": "Texto del paso; para done basta con una parte del texto"},
        },
        ["name", "action", "text"],
    ),
    tool(
        "project_adopt",
        "Adapta una nota de proyecto antigua al formato de seguimiento sin perder su contenido.",
        {"name": PROJECT},
        ["name"],
    ),
]


def project_list(agent, args):
    return agent.projects.summary()


def project_create(agent, args):
    return agent.projects.create(
        args["name"],
        args.get("objective", ""),
        args.get("stack", ""),
        args.get("priority", "media"),
        args.get("state", "idea"),
    )


def project_log(agent, args):
    return agent.projects.log(args["name"], args["text"])


def project_update(agent, args):
    return agent.projects.update(args["name"], **{key: args[key] for key in UPDATE_FIELDS if key in args})


def project_step(agent, args):
    return agent.projects.step(args["name"], args["action"], args["text"])


def project_adopt(agent, args):
    return agent.projects.adopt(args["name"])


HANDLERS = {
    "project_list": project_list,
    "project_create": project_create,
    "project_log": project_log,
    "project_update": project_update,
    "project_step": project_step,
    "project_adopt": project_adopt,
}

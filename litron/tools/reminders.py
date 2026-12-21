from datetime import datetime

from ..reminders import label
from .base import tool

SPECS = [
    tool(
        "set_reminder",
        "Programa un recordatorio que avisará a Rubén con una notificación en su móvil. Indica la hora exacta en when (AAAA-MM-DD HH:MM, hora local, calculada desde la fecha actual) o, si es algo relativo como 'en 20 minutos', usa in_minutes. Después dile a Rubén la hora exacta que has programado.",
        {
            "text": {"type": "string", "description": "Qué hay que recordar"},
            "when": {"type": "string", "description": "Fecha y hora exactas, formato AAAA-MM-DD HH:MM"},
            "in_minutes": {"type": "integer", "description": "Minutos desde ahora (alternativa a when)"},
        },
        ["text"],
    ),
    tool("list_reminders", "Lista los recordatorios pendientes, numerados.", {}, []),
    tool(
        "cancel_reminder",
        "Cancela un recordatorio pendiente por su número en list_reminders.",
        {"number": {"type": "integer", "description": "Número del recordatorio en list_reminders"}},
        ["number"],
    ),
]


def set_reminder(agent, args):
    reminders = agent.resources.reminders
    moment = reminders.add(args["text"], args.get("when"), args.get("in_minutes"))
    return f"recordatorio guardado para {label(moment)}: {args['text']}"


def list_reminders(agent, args):
    return f"Ahora: {label(datetime.now())}\n" + agent.resources.reminders.describe()


def cancel_reminder(agent, args):
    entry = agent.resources.reminders.cancel(int(args["number"]))
    return f"cancelado: {label(entry['when'])} — {entry['text']}"


HANDLERS = {"set_reminder": set_reminder, "list_reminders": list_reminders, "cancel_reminder": cancel_reminder}

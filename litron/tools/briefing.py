from ..briefing import build
from .base import tool

SPECS = [
    tool(
        "daily_briefing",
        "Devuelve el resumen del día de Rubén: recordatorios de hoy y próximos, pendientes del diario de hoy y de ayer, y proyectos en curso con su próximo paso. Úsala cuando pregunte qué tiene hoy, qué tiene pendiente o por su resumen del día.",
        {},
        [],
    ),
]


def daily_briefing(agent, args):
    resources = agent.resources
    return build(agent.vault, agent.projects, resources.reminders)["text"]


HANDLERS = {"daily_briefing": daily_briefing}

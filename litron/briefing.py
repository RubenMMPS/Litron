import re
from datetime import datetime, timedelta

from .projects import section_lines

WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)
LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
CHECKBOX = re.compile(r"^\[[ xX]\]\s*")
DIARY = "diario"
DIARY_LIMIT = 8
PROJECT_LIMIT = 6
UPCOMING_LIMIT = 3
UPCOMING_DAYS = 7
SPOKEN_ITEMS = 3


def plain(text):
    return LINK.sub(lambda match: match.group(2) or match.group(1).split("/")[-1], text).strip()


def date_label(day):
    return f"{WEEKDAYS[day.weekday()]} {day.day} de {MONTHS[day.month - 1]} de {day.year}"


def greeting(hour):
    if 6 <= hour < 13:
        return "Buenos días"
    if 13 <= hour < 21:
        return "Buenas tardes"
    return "Buenas noches"


def diary_pending(vault, day):
    name = f"{DIARY}/{day.isoformat()}"
    if not vault.exists(name):
        return []
    items = []
    for line in section_lines(vault.read(name), "Pendiente"):
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        body = stripped[2:].strip()
        if body[:3].lower() == "[x]":
            continue
        text = plain(CHECKBOX.sub("", body))
        if text:
            items.append(text)
    return items[:DIARY_LIMIT]


def reminder_items(reminders, today):
    due, upcoming = [], []
    horizon = today + timedelta(days=UPCOMING_DAYS)
    for entry in reminders.pending():
        day = entry["when"].date()
        hour = entry["when"].strftime("%H:%M")
        if day < today:
            due.append(f"{entry['when'].strftime('%d/%m')} {hour} · {entry['text']} (vencido)")
        elif day == today:
            due.append(f"{hour} · {entry['text']}")
        elif day <= horizon:
            upcoming.append(f"{WEEKDAYS[day.weekday()]} {hour} · {entry['text']}")
    return due, upcoming[:UPCOMING_LIMIT]


def project_items(projects):
    rows = projects.overview()[:PROJECT_LIMIT]
    return [f"{row['name']}: {row['next'] or 'sin próximo paso'}" for row in rows]


def build(vault, projects, reminders, now=None):
    now = now or datetime.now()
    today = now.date()
    due, upcoming = reminder_items(reminders, today)
    candidates = [
        ("Recordatorios de hoy", due),
        ("Próximos recordatorios", upcoming),
        ("Pendientes de hoy", diary_pending(vault, today)),
        ("Pendientes de ayer", diary_pending(vault, today - timedelta(days=1))),
        ("Proyectos en curso", project_items(projects)),
    ]
    sections = [{"title": title, "items": items} for title, items in candidates if items]
    hello = greeting(now.hour)
    label = date_label(today)
    return {
        "greeting": hello,
        "date": label,
        "sections": sections,
        "summary": summary(candidates),
        "text": written(hello, label, sections),
        "spoken": spoken(hello, candidates),
    }


def written(hello, label, sections):
    lines = [f"{hello}. Hoy es {label}."]
    if not sections:
        lines.append("No tienes recordatorios ni pendientes apuntados.")
    for section in sections:
        lines.append("")
        lines.append(f"{section['title']}:")
        lines += [f"- {item}" for item in section["items"]]
    return "\n".join(lines)


def count(number, singular, plural):
    return f"{number} {singular if number == 1 else plural}"


def summary(candidates):
    due, _, today, yesterday, projects = (items for _, items in candidates)
    parts = []
    if due:
        parts.append(count(len(due), "recordatorio", "recordatorios"))
    pending = len(today) + len(yesterday)
    if pending:
        parts.append(count(pending, "pendiente", "pendientes"))
    if projects:
        parts.append(count(len(projects), "proyecto en curso", "proyectos en curso"))
    return " · ".join(parts) or "Nada pendiente apuntado"


def listing(items):
    return "; ".join(item.replace(" · ", ", ").rstrip(".") for item in items[:SPOKEN_ITEMS])


def project_phrase(item):
    name, _, step = item.partition(": ")
    if step == "sin próximo paso":
        return f"Tu proyecto en curso con más prioridad es {name}."
    return f"Tu proyecto en curso con más prioridad es {name}, y su siguiente paso es {step.rstrip('.')}."


def spoken(hello, candidates):
    due, upcoming, today, yesterday, projects = (items for _, items in candidates)
    parts = [f"{hello}."]
    if due:
        parts.append(f"Tienes {count(len(due), 'recordatorio', 'recordatorios')} para hoy: {listing(due)}.")
    if today:
        parts.append(f"En el diario de hoy {count(len(today), 'pendiente', 'pendientes')}: {listing(today)}.")
    if yesterday:
        parts.append(f"De ayer {'queda' if len(yesterday) == 1 else 'quedan'}: {listing(yesterday)}.")
    if projects:
        parts.append(project_phrase(projects[0]))
    if len(parts) == 1:
        parts.append("No tienes nada pendiente apuntado para hoy.")
    return " ".join(parts)

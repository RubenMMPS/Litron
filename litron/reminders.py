import re
import threading
from datetime import datetime, timedelta

NOTE = "recordatorios"
HEADER = "# Recordatorios\n\nCada línea es un recordatorio: `- [ ] AAAA-MM-DD HH:MM — texto`. Al avisarte se marca con [x].\n"
LINE = re.compile(r"^- \[([ xX])\] (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) [—-] (.+?)\s*$")
FORMAT = "%Y-%m-%d %H:%M"
WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MAX_TEXT = 300


def parse_when(value):
    cleaned = str(value).strip().replace("T", " ")[:16]
    try:
        return datetime.strptime(cleaned, FORMAT)
    except ValueError:
        raise ValueError("la hora debe tener el formato AAAA-MM-DD HH:MM, por ejemplo 2026-12-20 09:00")


def label(moment):
    return f"{WEEKDAYS[moment.weekday()]} {moment.strftime(FORMAT)}"


class Reminders:
    def __init__(self, vault):
        self.vault = vault
        self.lock = threading.RLock()

    def entries(self):
        if not self.vault.exists(NOTE):
            return []
        found = []
        for line in self.vault.read(NOTE).splitlines():
            match = LINE.match(line)
            if match:
                found.append(
                    {"line": line, "done": match.group(1) != " ", "when": parse_when(match.group(2)), "text": match.group(3)}
                )
        return found

    def pending(self):
        return sorted((entry for entry in self.entries() if not entry["done"]), key=lambda entry: entry["when"])

    def due(self, now=None):
        now = now or datetime.now()
        return [entry for entry in self.pending() if entry["when"] <= now]

    def add(self, text, when=None, in_minutes=None, now=None):
        now = now or datetime.now()
        text = " ".join(str(text).split())[:MAX_TEXT]
        if not text:
            raise ValueError("falta el texto del recordatorio")
        if in_minutes is not None and str(in_minutes).strip() != "":
            minutes = int(float(in_minutes))
            if minutes < 1:
                raise ValueError("in_minutes debe ser al menos 1")
            moment = (now + timedelta(minutes=minutes)).replace(second=0, microsecond=0)
        elif when:
            moment = parse_when(when)
        else:
            raise ValueError("indica when (AAAA-MM-DD HH:MM) o in_minutes")
        if moment < now.replace(second=0, microsecond=0):
            raise ValueError(f"esa hora ya pasó; ahora es {label(now)}")
        with self.lock:
            if not self.vault.exists(NOTE):
                self.vault.write(NOTE, HEADER)
            self.vault.append(NOTE, f"- [ ] {moment.strftime(FORMAT)} — {text}")
        return moment

    def replace_line(self, old, new):
        with self.lock:
            content = self.vault.read(NOTE)
            lines = content.split("\n")
            if old not in lines:
                return False
            index = lines.index(old)
            if new is None:
                del lines[index]
            else:
                lines[index] = new
            self.vault.write(NOTE, "\n".join(lines))
            return True

    def mark_done(self, entry):
        return self.replace_line(entry["line"], entry["line"].replace("- [ ]", "- [x]", 1))

    def cancel(self, number):
        pending = self.pending()
        if not 1 <= number <= len(pending):
            raise ValueError(f"elige un número entre 1 y {len(pending)}" if pending else "no hay recordatorios pendientes")
        entry = pending[number - 1]
        self.replace_line(entry["line"], None)
        return entry

    def describe(self):
        pending = self.pending()
        if not pending:
            return "(no hay recordatorios pendientes)"
        return "\n".join(f"{number}. {label(entry['when'])} — {entry['text']}" for number, entry in enumerate(pending, start=1))

import re
import unicodedata
from datetime import date

STATES = ("idea", "en-curso", "pausado", "terminado")
PRIORITIES = ("alta", "media", "baja")
FIELD_ORDER = ("estado", "prioridad", "stack", "repo", "actualizado")
FOLDER = "proyectos"
STEPS = "Próximos pasos"
LOG = "Registro"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n?", re.S)
STEP_OPEN = re.compile(r"^- \[ \] (.*)$")

TEMPLATE_BODY = """# {title}

## Objetivo
{objective}

## Estado actual

## Próximos pasos

## Registro
"""


def ascii_text(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def squash(text):
    return re.sub(r"[^a-z0-9]", "", ascii_text(text))


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", ascii_text(text)).strip("-")


def split_note(text):
    match = FRONTMATTER.match(text)
    if not match:
        return None, text
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        if key.strip():
            fields[key.strip()] = value.strip()
    return fields, text[match.end():]


def join_note(fields, body):
    ordered = [key for key in FIELD_ORDER if key in fields]
    ordered += [key for key in fields if key not in FIELD_ORDER]
    head = "\n".join(f"{key}: {fields[key]}".rstrip() for key in ordered)
    return f"---\n{head}\n---\n{body}"


def section_bounds(lines, heading):
    marker = f"## {heading}"
    start = next((i for i, line in enumerate(lines) if line.strip() == marker), None)
    if start is None:
        return None
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## "):
            end = i
            break
    return start, end


def append_line(body, heading, line):
    lines = body.split("\n")
    bounds = section_bounds(lines, heading)
    if bounds is None:
        return f"{body.rstrip(chr(10))}\n\n## {heading}\n{line}\n"
    start, end = bounds
    insert = end
    while insert > start + 1 and lines[insert - 1].strip() == "":
        insert -= 1
    lines.insert(insert, line)
    return "\n".join(lines)


def replace_section(body, heading, content):
    lines = body.split("\n")
    bounds = section_bounds(lines, heading)
    block = [f"## {heading}", content.strip(), ""]
    if bounds is None:
        return f"{body.rstrip(chr(10))}\n\n" + "\n".join(block)
    start, end = bounds
    lines[start:end] = block
    return "\n".join(lines)


def ensure_section(body, heading):
    if section_bounds(body.split("\n"), heading) is None:
        return f"{body.rstrip(chr(10))}\n\n## {heading}\n"
    return body


def section_lines(body, heading):
    lines = body.split("\n")
    bounds = section_bounds(lines, heading)
    if bounds is None:
        return []
    return lines[bounds[0] + 1:bounds[1]]


def check_choice(value, allowed, label):
    if value not in allowed:
        raise ValueError(f"{label} debe ser uno de: {', '.join(allowed)}")


class Projects:
    def __init__(self, vault, index_note="index", today=None):
        self.vault = vault
        self.index_note = index_note
        self.today = today or date.today

    def stamp(self):
        return self.today().isoformat()

    def names(self):
        prefix = FOLDER + "/"
        return [note for note in self.vault.list_notes() if note.startswith(prefix)]

    def locate(self, name):
        target = squash(name.split("/")[-1])
        if not target:
            return None
        for note in self.names():
            if squash(note.split("/")[-1]) == target:
                return note
        return None

    def need(self, name):
        note = self.locate(name)
        if note is None:
            known = ", ".join(n.split("/", 1)[1] for n in self.names()) or "ninguno"
            raise ValueError(f"no existe el proyecto '{name}'. Proyectos: {known}")
        return note

    def load(self, name):
        note = self.need(name)
        fields, body = split_note(self.vault.read(note))
        if fields is None:
            raise ValueError(f"{note} no tiene el formato de seguimiento; ejecuta project_adopt primero")
        return note, fields, body

    def save(self, note, fields, body):
        fields["actualizado"] = self.stamp()
        self.vault.write(note, join_note(fields, body))

    def create(self, name, objective="", stack="", priority="media", state="idea"):
        slug = slugify(name)
        if not slug:
            raise ValueError("el nombre del proyecto está vacío")
        existing = self.locate(name)
        if existing:
            raise ValueError(f"ya existe {existing}; usa project_update, project_log o project_step")
        check_choice(state, STATES, "state")
        check_choice(priority, PRIORITIES, "priority")
        today = self.stamp()
        fields = {"estado": state, "prioridad": priority, "stack": stack.strip(), "repo": "", "actualizado": today}
        body = TEMPLATE_BODY.format(title=name.strip(), objective=objective.strip())
        body = append_line(body, LOG, f"- {today}: proyecto creado")
        note = f"{FOLDER}/{slug}"
        self.vault.write(note, join_note(fields, body))
        summary = " ".join(objective.split()) or "sin descripción"
        self.vault.append(self.index_note, f"- [[{note}]]: {summary}")
        return f"creado {note} (estado {state}, prioridad {priority}) y añadido al índice"

    def log(self, name, text):
        if not text.strip():
            raise ValueError("el texto del avance está vacío")
        note, fields, body = self.load(name)
        body = append_line(body, LOG, f"- {self.stamp()}: {' '.join(text.split())}")
        self.save(note, fields, body)
        return f"avance registrado en {note}"

    def update(self, name, state=None, priority=None, stack=None, repo=None, objective=None, current_status=None):
        note, fields, body = self.load(name)
        changes = []
        if state is not None:
            check_choice(state, STATES, "state")
            fields["estado"] = state
            changes.append("estado")
        if priority is not None:
            check_choice(priority, PRIORITIES, "priority")
            fields["prioridad"] = priority
            changes.append("prioridad")
        if stack is not None:
            fields["stack"] = stack.strip()
            changes.append("stack")
        if repo is not None:
            fields["repo"] = repo.strip()
            changes.append("repo")
        if objective is not None:
            body = replace_section(body, "Objetivo", objective)
            changes.append("objetivo")
        if current_status is not None:
            body = replace_section(body, "Estado actual", current_status)
            changes.append("estado actual")
        if not changes:
            raise ValueError("no se indicó ningún campo que cambiar")
        self.save(note, fields, body)
        return f"actualizado {note}: {', '.join(changes)}"

    def step(self, name, action, text):
        if not text.strip():
            raise ValueError("el texto del paso está vacío")
        note, fields, body = self.load(name)
        if action == "add":
            body = append_line(body, STEPS, f"- [ ] {text.strip()}")
            self.save(note, fields, body)
            return f"paso añadido a {note}"
        if action != "done":
            raise ValueError("action debe ser 'add' o 'done'")
        lines = body.split("\n")
        bounds = section_bounds(lines, STEPS)
        open_steps = []
        if bounds:
            needle = text.lower().strip()
            for i in range(bounds[0] + 1, bounds[1]):
                match = STEP_OPEN.match(lines[i])
                if not match:
                    continue
                open_steps.append(match.group(1))
                if needle in match.group(1).lower():
                    lines[i] = f"- [x] {match.group(1)}"
                    self.save(note, fields, "\n".join(lines))
                    return f"paso completado en {note}: {match.group(1)}"
        pending = "; ".join(open_steps) if open_steps else "no hay pasos abiertos"
        raise ValueError(f"ningún paso abierto coincide con '{text}'. Pasos abiertos: {pending}")

    def adopt(self, name):
        note = self.need(name)
        original = self.vault.read(note)
        fields, _ = split_note(original)
        if fields is not None:
            return f"{note} ya tiene el formato de seguimiento"
        body = ensure_section(original, STEPS)
        body = append_line(body, LOG, f"- {self.stamp()}: nota adaptada al formato de seguimiento")
        fields = {"estado": "en-curso", "prioridad": "media", "stack": "", "repo": "", "actualizado": self.stamp()}
        self.vault.write(note, join_note(fields, body))
        return f"{note} adaptado conservando todo su contenido; estado en-curso y prioridad media por defecto"

    def overview(self):
        rows = []
        for note in self.names():
            fields, body = split_note(self.vault.read(note))
            if fields is None or fields.get("estado") != "en-curso":
                continue
            next_step = next(
                (m.group(1) for m in map(STEP_OPEN.match, section_lines(body, STEPS)) if m),
                None,
            )
            rows.append({"name": note.split("/", 1)[1], "priority": fields.get("prioridad", ""), "next": next_step})
        order = {priority: position for position, priority in enumerate(PRIORITIES)}
        rows.sort(key=lambda row: order.get(row["priority"], len(order)))
        return rows

    def summary(self):
        rows = []
        for note in self.names():
            label = note.split("/", 1)[1]
            fields, body = split_note(self.vault.read(note))
            if fields is None:
                rows.append(f"{label} | SIN FORMATO de seguimiento (usa project_adopt)")
                continue
            updated = fields.get("actualizado", "")
            try:
                age = f" ({(self.today() - date.fromisoformat(updated)).days} días)"
            except ValueError:
                age = ""
            next_step = next(
                (m.group(1) for m in map(STEP_OPEN.match, section_lines(body, STEPS)) if m),
                "ninguno",
            )
            entries = [line[2:] for line in section_lines(body, LOG) if line.startswith("- ")]
            rows.append(
                " | ".join(
                    [
                        label,
                        f"estado={fields.get('estado', '')}",
                        f"prioridad={fields.get('prioridad', '')}",
                        f"actualizado={updated}{age}",
                        f"próximo={next_step}",
                        f"último={entries[-1] if entries else 'ninguno'}",
                    ]
                )
            )
        return "\n".join(rows) or "(no hay proyectos)"

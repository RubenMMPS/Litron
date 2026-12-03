import json
import re
from datetime import datetime
from pathlib import Path

ID_PATTERN = re.compile(r"[\w-]+")
TITLE_LIMIT = 60


def short(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


class Sessions:
    def __init__(self, root):
        self.root = Path(root)

    def path(self, session_id):
        if not ID_PATTERN.fullmatch(session_id or ""):
            raise ValueError("identificador de conversación no válido")
        return self.root / f"{session_id}.jsonl"

    def new_id(self):
        base = datetime.now().strftime("%Y%m%d-%H%M%S")
        candidate, counter = base, 1
        while self.path(candidate).exists():
            counter += 1
            candidate = f"{base}-{counter}"
        return candidate

    def append(self, session_id, record):
        self.root.mkdir(parents=True, exist_ok=True)
        with self.path(session_id).open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def records(self, session_id):
        path = self.path(session_id)
        if not path.is_file():
            return []
        found = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                found.append(record)
        return found

    def load(self, session_id):
        turns, summary, upto, title, updated = [], "", 0, "", ""
        records = self.records(session_id)
        for record in records:
            match record.get("type"):
                case "turn":
                    if isinstance(record.get("user"), str) and isinstance(record.get("reply"), str):
                        turns.append(record)
                        updated = str(record.get("time") or updated)
                case "summary":
                    if isinstance(record.get("text"), str):
                        summary = record["text"]
                        upto = record.get("upto") if isinstance(record.get("upto"), int) else 0
                case "title":
                    if isinstance(record.get("text"), str) and record["text"].strip():
                        title = record["text"].strip()
        if not turns:
            return None
        return {
            "id": session_id,
            "title": title or short(turns[0]["user"], TITLE_LIMIT),
            "turns": turns,
            "summary": summary,
            "upto": max(0, min(upto, len(turns))),
            "updated": updated,
        }

    def list(self):
        if not self.root.is_dir():
            return []
        items = []
        for path in self.root.glob("*.jsonl"):
            data = self.load(path.stem)
            if data:
                items.append(data)
        return sorted(items, key=lambda item: (item["updated"], item["id"]), reverse=True)

    def resolve(self, ref, items=None):
        items = self.list() if items is None else items
        ref = (ref or "").strip()
        if not ref:
            raise ValueError("indica un número o un identificador")
        if ref.isdigit() and len(ref) <= 3:
            number = int(ref)
            if not 1 <= number <= len(items):
                raise ValueError(f"elige un número entre 1 y {len(items)}" if items else "no hay conversaciones guardadas")
            return items[number - 1]["id"]
        matches = [item["id"] for item in items if item["id"].startswith(ref)]
        if len(matches) != 1:
            raise ValueError("ninguna conversación coincide" if not matches else "varias conversaciones coinciden")
        return matches[0]

    def set_title(self, session_id, title):
        self.append(session_id, {"type": "title", "time": datetime.now().isoformat(timespec="seconds"), "text": title})

    def search(self, query, limit=10):
        words = query.lower().split()
        if not words:
            return []
        found = []
        for item in self.list():
            for turn in item["turns"]:
                text = turn["user"] + "\n" + turn["reply"]
                if all(word in text.lower() for word in words):
                    position = text.lower().find(words[0])
                    start = max(0, position - 40)
                    found.append({"id": item["id"], "title": item["title"], "snippet": short(text[start : start + 120], 110)})
                    break
            if len(found) >= limit:
                break
        return found

    def delete(self, session_id):
        path = self.path(session_id)
        if not path.is_file():
            return False
        path.unlink()
        return True

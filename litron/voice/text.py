import re

WIKI_LINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
URL = re.compile(r"https?://\S+")
HEADING = re.compile(r"^\s*#+\s*", re.M)
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+", re.M)
EMOJI = re.compile("[\U00010000-\U0010ffff☀-➿️‍]")
SENTENCE_END = (".", "!", "?", "…")
TRUNCATED_NOTE = "El resto lo tienes en pantalla."


def truncate(text, limit):
    if len(text) <= limit:
        return text
    cut = max(text.rfind(mark, 0, limit) for mark in SENTENCE_END)
    head = text[: cut + 1] if cut > limit // 3 else text[:limit].rsplit(" ", 1)[0] + "."
    return f"{head} {TRUNCATED_NOTE}"


def speakable(text, limit=700):
    text = WIKI_LINK.sub(lambda match: match.group(1).strip().split("/")[-1], text)
    text = MARKDOWN_LINK.sub(r"\1", text)
    text = URL.sub("enlace", text)
    text = HEADING.sub("", text)
    text = BULLET.sub("", text)
    for mark in ("**", "__", "`", "*"):
        text = text.replace(mark, "")
    text = EMOJI.sub("", text.replace(" | ", ", "))
    lines = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if not line:
            continue
        lines.append(line if line.endswith(SENTENCE_END) else line.rstrip(":;,") + ".")
    return truncate(" ".join(lines), limit)


def apply_replacements(text, replacements):
    for wrong, right in (replacements or {}).items():
        text = re.sub(rf"\b{re.escape(wrong)}\b", right, text, flags=re.IGNORECASE)
    return text

import asyncio
from datetime import datetime, timedelta

TITLE = "Recordatorio de Litron"
BRIEFING_TITLE = "Resumen del día"
BRIEFING_WINDOW = timedelta(hours=4)


def tick(reminders, push, now=None):
    due = reminders.due(now or datetime.now())
    if not due or push.count() == 0:
        return 0
    fired = 0
    for entry in due:
        if push.send(TITLE, entry["text"]) > 0:
            reminders.mark_done(entry)
            fired += 1
    return fired


def briefing_tick(build, push, state_file, at, now=None):
    now = now or datetime.now()
    start = datetime.combine(now.date(), at)
    if not start <= now < start + BRIEFING_WINDOW:
        return False
    today = now.date().isoformat()
    if state_file.is_file() and state_file.read_text(encoding="utf-8").strip() == today:
        return False
    if push.count() == 0:
        return False
    if push.send(BRIEFING_TITLE, build(now)["summary"]) == 0:
        return False
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(today, encoding="utf-8")
    return True


async def run(reminders, push, interval, briefing=None):
    while True:
        try:
            await asyncio.to_thread(tick, reminders, push)
            if briefing:
                await asyncio.to_thread(briefing_tick, push=push, **briefing)
        except Exception:
            pass
        await asyncio.sleep(interval)

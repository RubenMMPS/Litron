import asyncio
from datetime import datetime

TITLE = "Recordatorio de Litron"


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


async def run(reminders, push, interval):
    while True:
        try:
            await asyncio.to_thread(tick, reminders, push)
        except Exception:
            pass
        await asyncio.sleep(interval)

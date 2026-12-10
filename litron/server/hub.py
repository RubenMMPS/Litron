import threading
import uuid

from ..agent import Agent, Busy

MAX_IDLE_CONVERSATIONS = 50


class Pending:
    def __init__(self, summary):
        self.summary = summary
        self.done = threading.Event()
        self.allow = False


class Hub:
    def __init__(self, config, base_dir):
        server = config.get("server") or {}
        self.config = config
        self.confirm_timeout = server.get("confirm_timeout", 120)
        self.root = Agent(config, base_dir)
        self.conversations = {}
        self.pending = {}
        self.guard = threading.Lock()

    def make_confirm(self, agent):
        def confirm(summary):
            ident = uuid.uuid4().hex[:12]
            pending = Pending(summary)
            with self.guard:
                self.pending[ident] = pending
            agent.emit({"type": "confirm.request", "id": ident, "summary": summary})
            answered = pending.done.wait(self.confirm_timeout)
            with self.guard:
                self.pending.pop(ident, None)
            allow = answered and pending.allow
            agent.emit({"type": "confirm.resolved", "id": ident, "allow": allow, "timeout": not answered})
            return allow

        return confirm

    def answer(self, ident, allow):
        with self.guard:
            pending = self.pending.get(ident)
        if pending is None:
            return False
        pending.allow = allow
        pending.done.set()
        return True

    def prune(self):
        idle = [key for key, agent in self.conversations.items() if not agent.turns]
        for key in idle[: max(0, len(self.conversations) - MAX_IDLE_CONVERSATIONS)]:
            self.conversations.pop(key, None)

    def open(self, session_id=None):
        with self.guard:
            if session_id and session_id in self.conversations:
                return self.conversations[session_id]
        agent = self.root.fork()
        agent.confirm = self.make_confirm(agent)
        if session_id:
            agent.resume(session_id)
        with self.guard:
            self.conversations[agent.session_id] = agent
            self.prune()
        return agent

    def forget(self, session_id):
        with self.guard:
            self.conversations.pop(session_id, None)

    def busy(self):
        lock = self.root.resources.lock
        if lock.acquire(blocking=False):
            lock.release()
            return False
        return True

    def start(self, agent, text, voice, push):
        def work():
            agent.voice_mode = voice
            try:
                agent.run(text, on_event=push)
            except Busy as error:
                push({"type": "error", "code": "busy", "message": str(error)})
            except Exception as error:
                push({"type": "error", "code": "failed", "message": str(error)})
            finally:
                push(None)

        threading.Thread(target=work, daemon=True).start()

    def close(self):
        self.root.close()

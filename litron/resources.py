import threading

from .mcp_client import McpManager
from .memory import Vault
from .projects import Projects
from .reminders import Reminders
from .sessions import Sessions
from .skills import Skills
from .tools import TOOLS


class Resources:
    def __init__(self, config, base_dir):
        self.config = config
        self.vault = Vault(base_dir / config["vault_path"])
        self.skills = Skills(base_dir / config["skills_path"])
        self.projects = Projects(self.vault, config.get("index_note", "index"))
        self.reminders = Reminders(self.vault)
        self.active_model = None
        self.mcp = McpManager(config.get("mcp_servers"))
        self.tools = TOOLS + self.mcp.specs
        self.sessions = Sessions(base_dir / config.get("sessions_path", "sessions"))
        self.lock = threading.RLock()

    def close(self):
        self.mcp.close()

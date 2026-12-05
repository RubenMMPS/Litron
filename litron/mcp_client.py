import asyncio
import re
import sys
import threading

from mcp import Client, StdioServerParameters

CONNECT_TIMEOUT = 30
CALL_TIMEOUT = 60
MAX_RESULT_CHARS = 8000
NAME_PATTERN = re.compile(r"[^a-zA-Z0-9_-]")
DROPPED_KEYS = {"title", "additionalProperties"}


def describe(error):
    children = getattr(error, "exceptions", None)
    if children:
        return "; ".join(describe(child) for child in children)
    return str(error) or type(error).__name__


def clean_schema(node):
    if isinstance(node, list):
        return [clean_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    cleaned = {}
    for key, value in node.items():
        if key in DROPPED_KEYS:
            continue
        if key == "properties" and isinstance(value, dict):
            cleaned[key] = {name: clean_schema(sub) for name, sub in value.items()}
        else:
            cleaned[key] = clean_schema(value)
    return cleaned


class McpManager:
    def __init__(self, servers):
        self.configs = list(servers or [])
        self.specs = []
        self.routes = {}
        self.status = {}
        self.tasks = []
        self.stopper = None
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        if self.configs:
            self.run(self.start(), CONNECT_TIMEOUT * len(self.configs) + 5)

    def run(self, coroutine, timeout):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout)

    async def start(self):
        self.stopper = asyncio.Event()
        for config in self.configs:
            name = config.get("name", "server")
            ready = self.loop.create_future()
            task = asyncio.create_task(self.serve(config, ready))
            self.tasks.append(task)
            try:
                await asyncio.wait_for(ready, CONNECT_TIMEOUT)
            except BaseException as error:
                if isinstance(error, asyncio.CancelledError):
                    raise
                self.status[name] = f"error: {describe(error)}"
                task.cancel()

    async def serve(self, config, ready):
        name = config.get("name", "server")
        try:
            allow = config.get("allow")
            if not allow:
                raise ValueError("falta la lista 'allow' con las herramientas permitidas")
            command = sys.executable if config["command"] == "python" else config["command"]
            params = StdioServerParameters(
                command=command,
                args=[str(arg) for arg in config.get("args", [])],
                env=config.get("env"),
            )
            async with Client(params) as client:
                listing = await client.list_tools()
                self.status[name] = self.register(name, client, listing.tools, set(allow))
                ready.set_result(None)
                await self.stopper.wait()
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.status[name] = f"error: {describe(error)}"
            if not ready.done():
                ready.set_exception(error)

    def register(self, server, client, tools, allow):
        found = set()
        for tool in tools:
            if tool.name not in allow:
                continue
            found.add(tool.name)
            exposed = NAME_PATTERN.sub("_", f"{server}__{tool.name}")[:64]
            self.routes[exposed] = (client, tool.name)
            schema = tool.input_schema or {"type": "object", "properties": {}}
            self.specs.append(
                {
                    "type": "function",
                    "function": {
                        "name": exposed,
                        "description": f"[{server}] {tool.description or ''}".strip(),
                        "parameters": clean_schema(schema),
                    },
                }
            )
        summary = f"{len(found)} herramientas"
        missing = sorted(allow - found)
        if missing:
            summary += f" (no existen en el servidor: {', '.join(missing)})"
        return summary

    def owns(self, name):
        return name in self.routes

    def call(self, name, args):
        client, tool = self.routes[name]
        return self.run(self.acall(client, tool, args), CALL_TIMEOUT)

    async def acall(self, client, tool, args):
        result = await client.call_tool(tool, args)
        parts = [item.text for item in result.content if getattr(item, "type", "") == "text"]
        text = "\n".join(parts) or "(sin contenido)"
        if getattr(result, "is_error", False):
            text = "error: " + text
        return text[:MAX_RESULT_CHARS]

    async def shutdown(self):
        if self.stopper is not None:
            self.stopper.set()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    def close(self):
        try:
            if self.configs:
                self.run(self.shutdown(), 5)
        except (Exception, KeyboardInterrupt):
            pass
        self.loop.call_soon_threadsafe(self.loop.stop)

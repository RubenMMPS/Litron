from . import notes, projects, skills

MODULES = (notes, skills, projects)
TOOLS = [spec for module in MODULES for spec in module.SPECS]
HANDLERS = {name: handler for module in MODULES for name, handler in module.HANDLERS.items()}

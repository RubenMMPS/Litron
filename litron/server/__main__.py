import os
import secrets
from pathlib import Path

import uvicorn
import yaml
from dotenv import load_dotenv

from .app import create_app, web_directory

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def main():
    load_dotenv(BASE_DIR / ".env")
    with open(BASE_DIR / "config.yaml", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    settings = config.get("server") or {}
    token = os.environ.get("LITRON_TOKEN")
    if not token:
        token = secrets.token_urlsafe(32)
        print("No hay LITRON_TOKEN en .env; uso uno temporal solo para esta ejecución:")
        print(f"  LITRON_TOKEN={token}")
        print("Añádelo a .env para que no cambie.")
    app = create_app(config, BASE_DIR, token=token)
    host, port = settings.get("host", "127.0.0.1"), settings.get("port", 8765)
    if web_directory(config, BASE_DIR) is not None:
        print(f"Web de Litron en http://{host}:{port}")
    else:
        print("Solo API: la web no está compilada (cd web; npm install; npm run build).")
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()

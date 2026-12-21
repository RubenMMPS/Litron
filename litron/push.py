import base64
import importlib.util
import json
import threading
from pathlib import Path

DEFAULT_CONTACT = "mailto:litron@example.com"
GONE = {404, 410}


def push_available():
    return importlib.util.find_spec("pywebpush") is not None


class PushService:
    def __init__(self, folder, contact=DEFAULT_CONTACT, sender=None):
        self.folder = Path(folder)
        self.contact = contact
        self.sender = sender
        self.lock = threading.RLock()
        self.private_path = self.folder / "vapid_private.pem"
        self.subscriptions_path = self.folder / "subscriptions.json"

    def available(self):
        return self.sender is not None or push_available()

    def ensure_keys(self):
        with self.lock:
            if self.private_path.is_file():
                return
            from py_vapid import Vapid

            self.folder.mkdir(parents=True, exist_ok=True)
            vapid = Vapid()
            vapid.generate_keys()
            vapid.save_key(str(self.private_path))

    def public_key(self):
        from cryptography.hazmat.primitives import serialization
        from py_vapid import Vapid

        self.ensure_keys()
        vapid = Vapid.from_file(str(self.private_path))
        raw = vapid.public_key.public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    def subscriptions(self):
        with self.lock:
            if not self.subscriptions_path.is_file():
                return []
            try:
                return json.loads(self.subscriptions_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return []

    def save(self, items):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.subscriptions_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    def count(self):
        return len(self.subscriptions())

    def subscribe(self, subscription):
        endpoint = subscription.get("endpoint")
        keys = subscription.get("keys") or {}
        if not endpoint or not keys.get("p256dh") or not keys.get("auth"):
            raise ValueError("suscripción incompleta")
        with self.lock:
            items = [item for item in self.subscriptions() if item["endpoint"] != endpoint]
            items.append({"endpoint": endpoint, "keys": {"p256dh": keys["p256dh"], "auth": keys["auth"]}})
            self.save(items)

    def unsubscribe(self, endpoint):
        with self.lock:
            items = self.subscriptions()
            kept = [item for item in items if item["endpoint"] != endpoint]
            if len(kept) != len(items):
                self.save(kept)
            return len(kept) != len(items)

    def send(self, title, body):
        items = self.subscriptions()
        if not items:
            return 0
        self.ensure_keys()
        sender = self.sender
        if sender is None:
            from pywebpush import webpush

            sender = webpush
        payload = json.dumps({"title": title, "body": body}, ensure_ascii=False)
        delivered = 0
        for item in items:
            try:
                sender(
                    subscription_info=item,
                    data=payload,
                    vapid_private_key=str(self.private_path),
                    vapid_claims={"sub": self.contact},
                    ttl=3600,
                )
                delivered += 1
            except Exception as error:
                response = getattr(error, "response", None)
                if getattr(response, "status_code", None) in GONE:
                    self.unsubscribe(item["endpoint"])
        return delivered

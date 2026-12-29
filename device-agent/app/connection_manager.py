"""Select only configured endpoints; discovery and provider adapters are later phases."""

from dataclasses import replace
import json
import logging

from app.identity import save

from app.master_trust import https_origin


class EndpointRotation:
    def __init__(self):
        self.last_ready = None
        self.failed = set()
        self.cache_path = None
        self.master_id = None

    def ready(self, origin):
        self.last_ready = origin
        self.failed.clear()
        if self.cache_path is not None:
            record = {"master_id": self.master_id, "origin": origin}
            try:
                if self.cache_path.is_symlink():
                    raise ValueError("Invalid route cache")
                save(self.cache_path, record)
            except (OSError, ValueError):
                logging.warning("Verified Master route cache unavailable")

    def load(self, settings, pinned):
        if pinned is None or self.master_id == pinned["master_id"]:
            return
        self.cache_path = settings.home / "state/master-route.json"
        self.master_id = pinned["master_id"]
        self.last_ready = None
        try:
            if (
                self.cache_path.is_symlink() or not self.cache_path.is_file()
                or self.cache_path.stat().st_mode & 0o077
                or self.cache_path.stat().st_size > 1024
            ):
                return
            record = json.loads(self.cache_path.read_text())
            if record["master_id"] == self.master_id:
                self.last_ready = https_origin(record["origin"])
        except (OSError, ValueError, KeyError, TypeError):
            # This cache is only a preference; never an authority.
            pass

    def failed_at(self, origin):
        self.failed.add(origin)

    def choose(self, settings, state, pinned):
        if not pinned:
            # Legacy credentials remain bound to their original origin.
            if state["origin"] != settings.origin:
                raise ValueError("Legacy Master origin changed")
            return settings
        self.load(settings, pinned)
        values = [settings.origin, *settings.candidates]
        if state["origin"].startswith("https://"):
            values.append(state["origin"])
        origins = list(dict.fromkeys(https_origin(x) for x in values))
        if self.last_ready in origins:
            origins.remove(self.last_ready)
            origins.insert(0, self.last_ready)
        if all(url in self.failed for url in origins):
            self.failed.clear()
        endpoint = next(url for url in origins if url not in self.failed)
        return replace(settings, origin=endpoint)

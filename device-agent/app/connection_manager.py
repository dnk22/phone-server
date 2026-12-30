"""Rotate approved authorities and transient scoped dial candidates."""

from dataclasses import replace
import json
import logging
import time

from app.identity import save

from app.master_trust import https_origin


class EndpointRotation:
    def __init__(self):
        self.last_ready = None
        self.failed = set()
        self.cache_path = None
        self.master_id = None

    @staticmethod
    def key(target):
        if isinstance(target, str):
            return target
        if target.dial_host is None:
            return target.origin
        return (target.origin, target.dial_host, target.dial_port,
                target.route_source, target.route_interface)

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

    def failed_at(self, target):
        self.failed.add(self.key(target))

    def choose(self, settings, state, pinned, hints=()):
        if not pinned:
            # Legacy credentials remain bound to their original origin.
            if state.get("origin", settings.origin) != settings.origin:
                raise ValueError("Legacy Master origin changed")
            return settings
        self.load(settings, pinned)
        values = [settings.origin, *settings.candidates]
        if state.get("origin", "").startswith("https://"):
            values.append(state["origin"])
        origins = list(dict.fromkeys(https_origin(x) for x in values))
        if self.last_ready in origins:
            origins.remove(self.last_ready)
            origins.insert(0, self.last_ready)
        routes = []
        if settings.usb_reverse_enabled and settings.origin.startswith("https://"):
            routes.append(replace(settings, origin=https_origin(settings.origin),
                                  dial_host="127.0.0.1", dial_port=18443,
                                  route_source="usb_reverse"))
        approved = {https_origin(x) for x in (settings.origin, *settings.candidates)}
        for hint in hints[:8]:
            if (hint.expires > time.monotonic() and hint.origin in approved
                    and hint.master_id == pinned["master_id"]):
                routes.append(replace(settings, origin=hint.origin,
                                      dial_host=hint.address, dial_port=hint.port,
                                      route_source="discovery", route_interface=hint.interface,
                                      dial_expires=hint.expires))
        routes.extend(replace(settings, origin=url) for url in origins)
        keys = {self.key(r) for r in routes}
        self.failed.intersection_update(keys)
        if keys <= self.failed:
            self.failed.clear()
        return next(r for r in routes if self.key(r) not in self.failed)

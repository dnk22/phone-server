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
        self.last_route = None
        self.cache_path = None
        self.master_id = None

    @staticmethod
    def key(target):
        if isinstance(target, str):
            return target
        if target.dial_host is None:
            return target.origin
        return (target.origin, target.dial_host, target.dial_port,
                target.route_source, target.route_interface, target.dial_source)

    def ready(self, origin, target=None):
        self.last_route = target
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
        if self.master_id is not None:
            self.failed.clear()
        self.cache_path = settings.home / "state/master-route.json"
        self.master_id = pinned["master_id"]
        self.last_ready = None
        self.last_route = None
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

    def preferred_before_discovery(self, settings, state, pinned):
        """Try USB or a verified LAN preference before opening mDNS.
        Public/overlay routes cannot skip the higher-priority LAN discovery.
        Cached dial hints remain subject to TTL/interface and TLS proof.
        """
        if not pinned:
            return None
        self.load(settings, pinned)
        if settings.usb_reverse_enabled and settings.origin.startswith("https://"):
            usb = replace(settings, origin=https_origin(settings.origin), dial_host="127.0.0.1",
                          dial_port=18443, route_source="usb_reverse")
            if self.key(usb) not in self.failed:
                return usb
        approved = {https_origin(x) for x in (settings.origin, *settings.candidates)}
        last = self.last_route
        if (last and last.route_source == "discovery" and last.origin in approved
                and settings.discovery_enabled and last.route_interface == settings.discovery_interface
                and last.dial_expires and last.dial_expires > time.monotonic()
                and self.key(last) not in self.failed):
            return replace(settings, origin=last.origin, dial_host=last.dial_host, dial_port=last.dial_port,
                           route_source=last.route_source, route_interface=last.route_interface,
                           dial_expires=last.dial_expires)
        if self.last_ready in approved and self.last_ready in settings.lan_origins and self.last_ready not in self.failed:
            target = replace(settings, origin=self.last_ready)
            from app.overlay_route import overlay_ip
            from urllib.parse import urlsplit
            host = urlsplit(target.origin).hostname
            if host.endswith(".ts.net"):
                return None
            try:
                overlay_ip(host)
            except ValueError:
                return target
        return None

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
        from app.overlay_route import approved_route, overlay_ip
        from urllib.parse import urlsplit

        def known_overlay_authority(url):
            host = urlsplit(url).hostname
            if host.endswith(".ts.net"):
                return True
            try:
                overlay_ip(host)
                return True
            except ValueError:
                return False

        overlay = approved_route(settings, state, pinned)
        routes = [r for r in routes if r.route_source == "usb_reverse" or not known_overlay_authority(r.origin)]
        # Explicit private provider authority is never dialed through the
        # generic origin list when the local provider profile is absent.
        origins = [url for url in origins if not known_overlay_authority(url)]
        if overlay:
            # Discovery and explicitly configured LAN endpoints precede WAN.
            # Never retry the overlay authority through generic DNS fallback.
            lan = [url for url in origins if url in settings.lan_origins and url != overlay.origin]
            others = [url for url in origins if url not in lan and url != overlay.origin]
            routes.extend(replace(settings, origin=url) for url in lan)
            routes.append(overlay)
            routes.extend(replace(settings, origin=url) for url in others)
        else:
            routes.extend(replace(settings, origin=url) for url in origins)
        if not routes:
            raise ValueError("No approved Master route")
        keys = {self.key(r) for r in routes}
        self.failed.intersection_update(keys)
        if keys <= self.failed:
            self.failed.clear()
        return next(r for r in routes if self.key(r) not in self.failed)

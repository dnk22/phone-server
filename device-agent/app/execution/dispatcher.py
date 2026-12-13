from app.modules.logs import tail
from app.modules.services import restart, status


def dispatch(action, params, settings, cache):
    if not isinstance(params, dict):
        raise ValueError("Invalid parameters")
    if action == "service.restart" and params == {"service": "sshd"}:
        return restart(settings)
    if action == "service.status" and set(params) == {"service"}:
        return status(params["service"])
    if action == "logs.tail" and set(params) == {"service", "lines"}:
        return tail(**params)
    keys = {
        "device.info": "device",
        "device.health": "health",
        "network.status": "network",
        "service.list": "services",
    }
    if not params and action in keys:
        return cache[keys[action]]
    if not params and action == "agent.version":
        return {"version": cache["device"]["version"]}
    raise ValueError("Unsupported action")

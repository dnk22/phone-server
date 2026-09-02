from app.core.config import Settings


def resolve_master_url(settings: Settings) -> str:
    return settings.master_url

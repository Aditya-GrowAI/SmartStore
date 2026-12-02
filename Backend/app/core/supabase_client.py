from functools import lru_cache
from typing import Optional
from app.core.config import get_settings


@lru_cache
def get_supabase_admin_client():
    """
    Returns an authenticated Supabase admin client using SUPABASE_SERVICE_ROLE_KEY
    when both SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are configured.
    Never exposed to frontend.
    """
    settings = get_settings()
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        return None
    from supabase import create_client
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)


def create_supabase_auth_user(email: str, password: str, metadata: Optional[dict] = None) -> Optional[str]:
    """Creates a user in Supabase Auth if configured and returns their auth UUID."""
    client = get_supabase_admin_client()
    if not client:
        return None
    res = client.auth.admin.create_user({
        "email": email,
        "password": password,
        "email_confirm": True,
        "user_metadata": metadata or {},
    })
    return str(res.user.id) if res and res.user else None

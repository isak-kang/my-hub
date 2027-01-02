from app.config.components.base import BaseConfig


class SessionConfig(BaseConfig):
    """Login session cookie, read as ``get_settings().session``.

    ``SESSION_COOKIE_SECURE=false`` only for local development over http: the
    cookie then drops ``Secure`` and the ``__Host-`` prefix.
    """

    session_cookie_secure: bool = True

from app.config.components.base import BaseConfig


class GoogleConfig(BaseConfig):
    """Google OAuth client, read as ``get_settings().google``.

    The secret lives only in ``.env``. ``GOOGLE_REDIRECT_URI`` must match the
    value registered in Google Cloud Console.
    """

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:5173/api/auth/google/callback"

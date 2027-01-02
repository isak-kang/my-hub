from app.config.components.base import BaseConfig
from app.config.shared.environment import Environment


class AppConfig(BaseConfig):
    app_name: str = "My Hub"
    app_env: Environment = Environment.LOCAL
    debug: bool = False
    # The browser origin of the web app. Login redirects go here and state-changing requests
    # must carry exactly this Origin (CSRF check). No trailing slash.
    app_base_url: str = "http://localhost:5173"

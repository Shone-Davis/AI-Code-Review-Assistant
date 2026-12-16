import os
import base64
import logging
from github import GithubIntegration, Github

logger = logging.getLogger(__name__)


def _load_private_key() -> str:

    encoded = os.getenv("GITHUB_PRIVATE_KEY_B64")
    if encoded:
        return base64.b64decode(encoded).decode("utf-8")

    path = os.getenv("GITHUB_PRIVATE_KEY_PATH", "./private-key.pem")
    try:
        with open(path, "r") as f:
            return f.read()
    except FileNotFoundError:
        raise ValueError(
            f"No private key. Set GITHUB_PRIVATE_KEY_B64, or put the .pem at {path}"
        )


def get_installation_token(installation_id: int) -> str:
    app_id = os.getenv("GITHUB_APP_ID")
    if not app_id:
        raise ValueError("GITHUB_APP_ID is not set")

    integration = GithubIntegration(app_id, _load_private_key())
    token = integration.get_access_token(installation_id).token
    logger.info(
        f"Generated installation token for installation {installation_id}")
    return token


def get_github_client(installation_id: int) -> Github:
    return Github(login_or_token=get_installation_token(installation_id))

import os
import logging
from github import GithubIntegration, Github

logger = logging.getLogger(__name__)


def get_installation_token(installation_id: int) -> str:
    app_id = os.getenv("GITHUB_APP_ID")
    private_key_path = os.getenv(
        "GITHUB_PRIVATE_KEY_PATH", "./private-key.pem")

    if not app_id:
        raise ValueError("GITHUB_APP_ID is not set in .env")

    try:
        with open(private_key_path, "r") as f:
            private_key = f.read()
    except FileNotFoundError:
        raise ValueError(
            f"Private key file not found at {private_key_path}."
            "Make sure private-key.pem is in your project root and"
            "GITHUB_PRIVATE_KEY_PATH is set correctly in .env"
        )

    # Creates a JWT signed with our private key
    integration = GithubIntegration(
        app_id,
        private_key,
    )
    # returns the short-lived installation token( expires in 1 hour)
    token = integration.get_access_token(installation_id).token
    logger.info(
        f"Generated installation token for installation {installation_id}")
    return token


def get_github_client(installation_id: int) -> Github:
    """
    Returns an authenticated PyGitHub client.

    Usage:
    gh = get_github_client(installation_id)
    repo = gh.get_repo("owner/repo-name")
    pr = repo.get_pull(pr_number)

    """
    token = get_installation_token(installation_id)
    return Github(login_or_token=token)

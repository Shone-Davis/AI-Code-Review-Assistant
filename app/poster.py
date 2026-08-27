"""
Post AI-generated review comments to GitHub pull requests.
"""
import logging
from app.github_auth import get_github_client

logger = logging.getLogger(__name__)


def post_review_comments(repo_full_name: str, pr_number: int, installation_id: int, comments: list[dict]) -> bool:

    if not comments:
        logger.info("No comments to post , skipping review submission")
        return True

    gh = get_github_client(installation_id)
    repo = gh.get_repo(repo_full_name)
    pr = repo.get_pull(pr_number)

    formatted = []
    for c in comments:
        severity_emoji = {
            "error": "🔴",
            "warning": "🟡",
            "info": "🔵"
        }.get(c.get("severity", "info"), "🔵")

        formatted.append({
            "path": c["file"],
            "line": c["line"],
            "body": f"{severity_emoji} **{c['severity'].upper()}**: {c['comment']}"
        })
    try:
        pr.create_review(
            body="AI Code Review complete. See inline comments below.",
            event="COMMENT",
            comments=formatted
        )
        logger.info(
            f"Posted {len(formatted)} comment(s) to PR #{pr_number}"
            f"in {repo_full_name}"
        )
        return True

    except Exception as e:
        logger.error(f"Failed to post review to Github: {e}")
        return False

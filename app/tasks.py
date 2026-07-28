import os
import logging
from dotenv import load_dotenv
from celery import Celery

load_dotenv()

logger = logging.getLogger(__name__)

celery_app = Celery(
    "tasks",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
)


@celery_app.task(bind=True, max_retries=3)
def review_pr_task(self, repo_full_name: str, pr_number: int, installation_id: int):

    from app.review import review_pr

    logger.info(
        f"Worker picked up review job: PR #{pr_number} in {repo_full_name}")

    try:
        comments = review_pr(repo_full_name, pr_number, installation_id)
        logger.info(f"Review complete — {len(comments)} comment(s) generated")
        return {"status": "complete", "comments": comments}

    except Exception as exc:
        logger.error(f"Review task failed: {exc}")
        raise self.retry(exc=exc, countdown=60)

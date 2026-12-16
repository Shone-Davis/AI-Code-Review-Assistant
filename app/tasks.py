"""
Process PR reviews, persist results, and post comments to GitHub.
"""
import os
import logging
from datetime import datetime, timezone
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
    """Process a PR review, save results, and post comments to GitHub."""

    from app.review import review_pr
    from flask import Flask
    from app.database import db, database_url
    from app.models import PullRequestReview, ReviewComment
    from app.poster import post_review_comments

    flask_app = Flask(__name__)
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
    flask_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(flask_app)

    with flask_app.app_context():
        review = PullRequestReview(
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            installation_id=installation_id,
            status="processing"
        )
        db.session.add(review)
        db.session.commit()

        try:
            comments = review_pr(repo_full_name, pr_number, installation_id)

            for c in comments:
                comment = ReviewComment(
                    review_id=review.id,
                    file_path=c["file"],
                    line_number=c["line"],
                    severity=c["severity"],
                    comment_text=c["comment"]
                )
                db.session.add(comment)

            posted = post_review_comments(
                repo_full_name,
                pr_number,
                installation_id,
                comments
            )

            review.status = "complete" if posted else "failed"
            review.completed_at = datetime.now(timezone.utc)
            db.session.commit()

            logger.info(
                f"Review complete - {len(comments)} comment(s) saved and posted")
            return {"status": "complete", "comment_count": len(comments)}

        except Exception as exc:
            review.status = "failed"
            db.session.commit()
            logger.error(f"Review task failed: {exc}")
            raise self.retry(exc=exc, countdown=60)

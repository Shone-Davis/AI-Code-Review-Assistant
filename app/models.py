"""
Database models for PR reviews and generated comments.
"""
from datetime import datetime, timezone
import uuid
from app.database import db


def generate_uuid():
    return str(uuid.uuid4())


class PullRequestReview(db.Model):
    __tablename__ = "pull_request_reviews"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    repo_full_name = db.Column(db.String(225), nullable=False)
    pr_number = db.Column(db.Integer, nullable=False)
    pr_title = db.Column(db.String(255), nullable=True)
    installation_id = db.Column(db.Integer, nullable=False)

    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime, nullable=True)

    comments = db.relationship(
        "ReviewComment",
        backref="review",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "repo_full_name": self.repo_full_name,
            "pr_number": self.pr_number,
            "pr_title": self.pr_title,
            "status": self.status,
            "comment_count": len(self.comments),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class ReviewComment(db.Model):
    __tablename__ = "review_comments"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    review_id = db.Column(
        db.String(36),
        db.ForeignKey("pull_request_reviews.id"),
        nullable=False
    )

    file_path = db.Column(db.String(500), nullable=False)
    line_number = db.Column(db.Integer, nullable=False)

    severity = db.Column(db.String(20), nullable=False, default="info")
    comment_text = db.Column(db.Text, nullable=False)

    was_accepted = db.Column(db.Boolean, nullable=True)

    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "severity": self.severity,
            "comment_text": self.comment_text,
            "was_accepted": self.was_accepted,
        }

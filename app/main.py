import os
import hmac
import hashlib
import logging
from functools import wraps
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from flask_cors import CORS
from app.database import db


load_dotenv()

app = Flask(__name__)

# Railway sometimes gives "postgres://", which SQLAlchemy rejects.
database_url = os.getenv("DATABASE_URL", "")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
CORS(app, resources={
     r"/api/*": {"origins": [o.strip() for o in origins.split(",")]}})

with app.app_context():
    db.create_all()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def verify_signature(payload_body: bytes, secret: str, sig_header: str) -> bool:
    if not sig_header:
        return False
    expected_signature = "sha256=" + hmac.new(
        secret.encode("utf-8"), payload_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected_signature, sig_header)


def require_api_key(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        expected = os.getenv("API_KEY")
        provided = request.headers.get("X-API-Key", "")
        if not expected or not hmac.compare_digest(provided, expected):
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/webhook/github", methods=["POST"])
def github_webhook():
    raw_body = request.get_data()
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    if not webhook_secret:
        logger.error("GITHUB_WEBHOOK_SECRET is not set — rejecting request")
        return jsonify({"error": "server misconfiguration"}), 500

    sig_header = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(raw_body, webhook_secret, sig_header):
        logger.warning("Invalid webhook signature — request rejected")
        return jsonify({"error": "invalid signature"}), 403

    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "no payload"}), 400

    event_type = request.headers.get("X-GitHub-Event", "unknown")
    action = payload.get("action", "no action field")
    logger.info(f"Verified webhook | event={event_type} | action={action}")

    if event_type == "pull_request" and action in ("opened", "synchronize"):
        repo_full_name = payload.get("repository", {}).get("full_name")
        pr_number = payload.get("pull_request", {}).get("number")
        installation_id = payload.get("installation", {}).get("id")

        logger.info(
            f"Enqueueing review for PR #{pr_number} in {repo_full_name}")
        from app.tasks import review_pr_task
        review_pr_task.delay(repo_full_name, pr_number, installation_id)

    return jsonify({"status": "received", "event": event_type}), 200


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok"}), 200


@app.route("/api/reviews", methods=["GET"])
@require_api_key
def get_reviews():
    from app.models import PullRequestReview
    reviews = (
        PullRequestReview.query
        .order_by(PullRequestReview.created_at.desc())
        .limit(20)
        .all()
    )
    return jsonify([r.to_dict() for r in reviews])


@app.route("/api/reviews/<review_id>", methods=["GET"])
@require_api_key
def get_review(review_id):
    from app.models import PullRequestReview
    review = db.session.get(PullRequestReview, review_id)
    if not review:
        return jsonify({"error": "review not found"}), 404
    return jsonify({**review.to_dict(), "comments": [c.to_dict() for c in review.comments]})


if __name__ == "__main__":
    # listen on all interfaces, on whatever port the platform gives us.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)

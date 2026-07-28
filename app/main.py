import os
import hmac
import hashlib
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# HMAC signature verification


def verify_signature(payload_body: bytes, secret: str, sig_header: str) -> bool:

    if not sig_header:
        return False  # either it is not GitHub  or it is an older event

    expected_signature = "sha256=" + hmac.new(

        secret.encode("utf-8"),  # secret must be bytes
        payload_body,   # raw body bytes, not parsed JSON
        hashlib.sha256  # algorithm
    ).hexdigest()       # convert digest to hex string

    return hmac.compare_digest(expected_signature, sig_header)

# Routes


@app.route("/webhook/github", methods=["POST"])
def github_webhook():
    # Recieves all Github webhook events

    raw_body = request.get_data()
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")  # verify signature
    if not webhook_secret:
        logger.error(
            "GITHUB_WEBHOOK_SECRET is not set in .env — rejecting request")
        return jsonify({"error": "server misconfiguration"}), 500

    sig_header = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(raw_body, webhook_secret, sig_header):
        # Logging the rejection
        logger.warning("Invalid webhook signature — request rejected")
        return jsonify({"error": "invalid signature"}), 403

    # Parse JSON payload
    payload = request.get_json(silent=True)
    if payload is None:
        logger.warning("Received a request with no JSON body")
        return jsonify({"error": "no payload"}), 400

    # identifying and log the event
    event_type = request.headers.get("X-GitHub-Event", "unknown")
    action = payload.get("action", "no action field")
    logger.info(f"Verified webhook | event={event_type} | action={action}")

    if event_type == "pull_request" and action in ("opened", "synchronize"):
        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})
        installation_id = payload.get("installation", {}).get("id")

        repo_full_name = repo.get("full_name")
        pr_number = pr.get("number")

        logger.info(
            f"Enqueueing review for PR #{pr_number} in {repo_full_name}"
        )

        from app.tasks import review_pr_task
        review_pr_task.delay(repo_full_name, pr_number, installation_id)

    return jsonify({"status": "received", "event": event_type}), 200


@app.route("/health", methods=["GET"])
def health_check():
    # Confirms the server is running
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(port=5000, debug=True)

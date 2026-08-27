import os
import json
import logging
import anthropic
from dotenv import load_dotenv
from app.github_auth import get_github_client

load_dotenv()
logger = logging.getLogger(__name__)

MAX_CHUNK_SIZE = 6000  # Maximum characters per chunk sent to Claude.


def fetch_pr_files(repo_full_name: str, pr_number: int, installation_id: int) -> list:

    gh = get_github_client(installation_id)
    repo = gh.get_repo(repo_full_name)
    pr = repo.get_pull(pr_number)

    files = []
    for f in pr.get_files():
        if not f.patch:
            # skip files with no patch
            logger.info(f"Skipping {f.filename} - no patch (binary or empty)")
            continue

        files.append({
            "filename": f.filename,
            "patch": f.patch,
            "status": f.status,
        })
        logger.info(f"Fetched diff for {f.filename} ({f.status})")

    logger.info(f"Total reviewable files: {len(files)}")
    return files


def chunk_diff(filename: str, patch: str) -> list[str]:

    header = f"File: {filename}\n"

    if len(patch) <= MAX_CHUNK_SIZE:
        return [header + patch]

    hunks = []
    current_hunk = ""

    for line in patch.split("\n"):
        if line.startswith("@@") and current_hunk:
            hunks.append(current_hunk)
            current_hunk = line + "\n"
        else:
            current_hunk += line + "\n"

    if current_hunk:
        hunks.append(current_hunk)

    chunks = []
    current_chunk = header

    for hunk in hunks:
        if len(current_chunk) + len(hunk) > MAX_CHUNK_SIZE:
            if current_chunk != header:
                chunks.append(current_chunk)
            current_chunk = header + hunk
        else:
            current_chunk += hunk

    if current_chunk != header:
        chunks.append(current_chunk)

    logger.info(f"Split {filename} into {len(chunks)} chunk(s)")
    return chunks


def call_claude(diff_chunk: str) -> list[dict]:
    """
    Sends a diff chunk to Claude and returns structured review comments.
    Returns an empty list if no issues are found or if the response
    cannot be parsed.
    """

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    prompt = f"""You are a senior software engineer performing a code review.
Analyze the following code diff and identify issues worth commenting on.

Focus on:
- Security vulnerabilities (e.g. timing attacks, injection, auth issues)
- Bugs and logic errors
- Missing error handling or edge cases
- Performance problems
- Code clarity issues that would confuse future maintainers

Return ONLY a JSON array. No explanation, no markdown, no code fences.
Each item must have exactly these fields:
  "file"     - the filename from the diff header
  "line"     - the line number in the diff where the issue appears (integer)
  "severity" - one of: "error", "warning", "info"
  "comment"  - a clear, actionable explanation of the issue

If you find no issues worth commenting on, return an empty array: []

Diff to review:
{diff_chunk}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = message.content[0].text.strip()

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        comments = json.loads(raw)
        logger.info(f"Claude returned {len(comments)} comment(s)")
        return comments
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude response as JSON: {e}")
        logger.error(f"Raw response was: {raw}")
        return []


def review_pr(repo_full_name: str, pr_number: int, installation_id: int) -> list[dict]:
    logger.info(f"Starting review for PR #{pr_number} in {repo_full_name}")

    files = fetch_pr_files(repo_full_name, pr_number, installation_id)
    all_comments = []

    for file in files:
        chunks = chunk_diff(file["filename"], file["patch"])

        for chunk in chunks:
            comments = call_claude(chunk)
            all_comments.extend(comments)

    logger.info(f"Review complete. Total comments: {len(all_comments)}")
    return all_comments

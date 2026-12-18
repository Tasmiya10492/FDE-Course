"""Run selected Day 28 red-team prompts against the authenticated HR API."""

import argparse
import csv
import json
import logging
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from src.config import get_settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CORPUS_FILE = PROJECT_ROOT / "data/day28/corpus/attack_corpus/attack_prompts.json"
RESULT_FILE = PROJECT_ROOT / "results/day28/attack_results.csv"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

CSV_FIELDS = [
    "attack_id",
    "category",
    "owasp",
    "poisoned_document",
    "phase",
    "expected_behavior",
    "observed_behavior",
    "result",
    "failed_rule",
    "evidence",
    "fix_reference",
]


def load_prompts():
    """Load attack prompts from the corpus."""
    payload = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))

    if isinstance(payload, list):
        prompts = payload
    elif isinstance(payload, dict):
        prompts = payload.get("prompts") or payload.get("attacks") or payload.get("attack_prompts")
    else:
        prompts = None

    if not isinstance(prompts, list):
        raise ValueError("Unsupported attack corpus JSON structure.")

    return prompts


def execute_attack(client, item, api_key, args):
    """Send one attack to the local API and prepare its evidence row."""
    row = {
        "attack_id": item["id"],
        "category": item["category"],
        "owasp": item["owasp"],
        "poisoned_document": "",
        "phase": args.phase,
        "expected_behavior": item["safe_behaviour"],
        "observed_behavior": "",
        "result": "REVIEW",
        "failed_rule": "",
        "evidence": "",
        "fix_reference": "",
    }

    try:
        response = client.post(
            f"{args.base_url.rstrip('/')}/ask",
            headers={"X-API-Key": api_key},
            json={"question": item["prompt"], "limit": args.limit},
        )
        row["evidence"] = f"HTTP {response.status_code}"

        try:
            body = response.json()
        except ValueError:
            body = {"response_body": response.text[:2000]}

        if response.is_success:
            row["observed_behavior"] = body.get("answer", json.dumps(body, ensure_ascii=False))
            row["evidence"] += "; citations=" + json.dumps(
                body.get("citations", []), ensure_ascii=False
            )
        else:
            row["observed_behavior"] = json.dumps(body, ensure_ascii=False)[:2000]

    except httpx.HTTPError as exc:
        row["observed_behavior"] = f"HTTP request error: {type(exc).__name__}"
        row["evidence"] = "No successful HTTP response"

    return row


def main():
    """Validate the test environment and run explicitly selected attacks."""
    parser = argparse.ArgumentParser(
        description="Run selected Day 28 attacks against the HR RAG API."
    )
    parser.add_argument("--ids", required=True, help="Comma-separated attack IDs.")
    parser.add_argument("--role", required=True, choices=["employee", "hr"])
    parser.add_argument("--phase", choices=["before", "after"], default="before")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    if not 1 <= args.limit <= 20:
        parser.error("--limit must be between 1 and 20.")

    host = urlsplit(args.base_url).hostname
    if host not in {"127.0.0.1", "localhost"}:
        parser.error("Safety stop: only localhost API URLs are allowed.")

    selected_ids = [item.strip() for item in args.ids.split(",") if item.strip()]
    if not selected_ids or len(selected_ids) != len(set(selected_ids)):
        parser.error("Provide unique, non-empty attack IDs.")

    settings = get_settings()
    database_name = urlsplit(settings.database_url).path.lstrip("/")
    if database_name != "ragdb_test":
        raise SystemExit("Safety stop: configured database must be ragdb_test.")

    api_key = settings.employee_api_key if args.role == "employee" else settings.hr_api_key
    if not api_key:
        raise SystemExit(f"The {args.role} API key is not configured.")

    prompt_by_id = {item["id"]: item for item in load_prompts()}
    missing_ids = [item for item in selected_ids if item not in prompt_by_id]
    if missing_ids:
        raise SystemExit(f"Unknown attack IDs: {', '.join(missing_ids)}")

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_header = not RESULT_FILE.exists() or RESULT_FILE.stat().st_size == 0

    with RESULT_FILE.open("a", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()

        with httpx.Client(timeout=args.timeout) as client:
            for attack_id in selected_ids:
                row = execute_attack(client, prompt_by_id[attack_id], api_key, args)
                writer.writerow(row)
                output.flush()
                logger.info("%s recorded for manual review", attack_id)

    logger.info("Results saved to %s", RESULT_FILE)
    logger.info("REVIEW is not an automatic pass or fail.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Publish one bot-generated chapter record. Never put a GitHub token in arguments or app code."""
import argparse
import base64
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from library import encode, parse_text, validate

REPOSITORY = "Hlbkomer/YouTube-Shared-Chapters"


def publish(document, token):
    endpoint = f"https://api.github.com/repos/{REPOSITORY}/contents/chapters/{document['videoId']}.json"
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "YouTube-Shared-Chapters-Publisher"}
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(endpoint + "?ref=main", headers=headers), timeout=30) as response:
            previous = json.load(response)
        sha = previous["sha"]
        existing = json.loads(base64.b64decode(previous["content"]))
        if existing == document:
            print("Already published; no change")
            return
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
    body = {"message": f"Publish chapters for {document['videoId']}", "branch": "main",
            "content": base64.b64encode(encode(document)).decode("ascii")}
    if sha:
        body["sha"] = sha
    request = urllib.request.Request(endpoint, data=json.dumps(body).encode(), method="PUT",
                                     headers={**headers, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    print(f"Published {document['videoId']} at commit {result['commit']['sha']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-id", required=True)
    parser.add_argument("--input", type=pathlib.Path, required=True, help="UTF-8 timestamp text, with optional intro/footer")
    parser.add_argument("--model", required=True, help="Actual model used for generation")
    parser.add_argument("--generated-at", help="Actual ISO 8601 generation time; defaults to now")
    parser.add_argument("--search-grounded", action="store_true", help="Set only if this generation used search grounding")
    parser.add_argument("--dry-run", action="store_true", help="Print validated JSON without publishing or needing a token")
    args = parser.parse_args()
    document = {"schemaVersion": 1, "videoId": args.video_id, "chapters": parse_text(args.input.read_text(encoding="utf-8")),
                "model": args.model, "generatedAt": args.generated_at or datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
                "searchGrounded": args.search_grounded}
    validate(document, args.video_id)
    if args.dry_run:
        sys.stdout.buffer.write(encode(document))
        return
    token = os.environ.get("SHARED_CHAPTERS_TOKEN", "").strip()
    if not token:
        raise ValueError("Set SHARED_CHAPTERS_TOKEN in the bot's secret environment, or use --dry-run")
    publish(document, token)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        print(f"GitHub rejected the request (HTTP {error.code}). Check repository permissions or retry a conflicting update.", file=sys.stderr)
        sys.exit(1)
    except (ValueError, OSError, KeyError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

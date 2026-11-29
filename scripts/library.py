"""Validation shared by the bot publisher and the static-site build. Standard library only."""
import datetime
import json
import re

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
ALLOWED_FIELDS = {"schemaVersion", "videoId", "chapters", "generatedAt", "model", "searchGrounded", "sourceCommentId"}
MAX_BYTES = 131072


def validate(document, expected_video_id=None):
    if not isinstance(document, dict) or set(document) - ALLOWED_FIELDS:
        raise ValueError("Only the documented chapter/provenance fields are allowed")
    if type(document.get("schemaVersion")) is not int or document["schemaVersion"] != 1:
        raise ValueError("schemaVersion must be 1")
    video_id = document.get("videoId", "")
    if not isinstance(video_id, str) or not VIDEO_ID.fullmatch(video_id) or (expected_video_id and video_id != expected_video_id):
        raise ValueError("videoId must match the 11-character YouTube video ID and filename")
    chapters = document.get("chapters")
    if not isinstance(chapters, list) or not 2 <= len(chapters) <= 300:
        raise ValueError("Expected 2 to 300 chapters")
    previous = -1
    for chapter in chapters:
        if not isinstance(chapter, dict) or set(chapter) != {"startSeconds", "title"}:
            raise ValueError("Each chapter needs only startSeconds and title")
        seconds = chapter["startSeconds"]
        title = chapter["title"]
        if type(seconds) is not int or not previous < seconds <= 359999:
            raise ValueError("Chapter seconds must be integers, nonnegative and strictly increasing")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 300 or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in title):
            raise ValueError("Each title must be one plain-text line, 1 to 300 characters")
        previous = seconds
    if "generatedAt" in document:
        value = document["generatedAt"]
        if not isinstance(value, str):
            raise ValueError("generatedAt must be an ISO 8601 date with a timezone")
        date = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if date.tzinfo is None:
            raise ValueError("generatedAt needs a timezone")
    for field, maximum in [("model", 200), ("sourceCommentId", 200)]:
        if field in document and (not isinstance(document[field], str) or not 1 <= len(document[field].strip()) <= maximum):
            raise ValueError(f"Invalid {field}")
    if "searchGrounded" in document and type(document["searchGrounded"]) is not bool:
        raise ValueError("searchGrounded must be true or false; omit it when unknown")
    if len(encode(document)) > MAX_BYTES:
        raise ValueError("Chapter file exceeds 128 KiB")
    return document


def encode(document):
    return (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def parse_text(text):
    chapters = []
    for raw_line in text.splitlines():
        line = re.sub(r"^[-*•]\s+", "", raw_line.strip())
        if not re.match(r"\d+:", line):
            continue
        match = re.fullmatch(r"(\d{1,2}:\d{2}(?::\d{2})?)(?:\s*[-|\u2013\u2014]\s*|\s+)(.+)", line)
        if not match:
            raise ValueError("Malformed timestamp line")
        parts = [int(value) for value in match[1].split(":")]
        if parts[-1] > 59 or (len(parts) == 3 and parts[1] > 59):
            raise ValueError("Invalid timestamp component")
        seconds = 0
        for part in parts:
            seconds = seconds * 60 + part
        chapters.append({"startSeconds": seconds, "title": match[2].strip()})
    return chapters

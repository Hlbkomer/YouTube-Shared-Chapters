import copy
import json
import pathlib
import sys
import unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from library import encode, parse_text, validate
import publish


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.document = {"schemaVersion": 1, "videoId": "9mFfyMWGKiw", "chapters": [
            {"startSeconds": 1, "title": "First"}, {"startSeconds": 9360, "title": "Last"}]}

    def test_wrapped_text_preserves_nonzero_start_and_hours(self):
        text = "Timestamps:\n 00:01 First\n2:36:00 Last\n\nTimestamps created with our extension."
        self.assertEqual(parse_text(text), self.document["chapters"])
        validate(self.document, "9mFfyMWGKiw")

    def test_malformed_or_nonchronological_entries_are_rejected(self):
        for row in [dict(startSeconds=-1, title="Bad"), dict(startSeconds=0.5, title="Bad"),
                    dict(startSeconds=True, title="Bad"), dict(startSeconds=1, title="Duplicate"),
                    dict(startSeconds=360000, title="Too long"), dict(startSeconds=2, title=" "),
                    dict(startSeconds=2, title="New\nline")]:
            data = copy.deepcopy(self.document)
            data["chapters"][1] = row
            with self.assertRaises(ValueError): validate(data)
        for text in ["00:00 First\n00:99 Bad", "00:00 First\n00:10", "00:00 First\n1:99:00 Bad"]:
            with self.assertRaises(ValueError): parse_text(text)

    def test_schema_video_binding_and_private_fields(self):
        for key, value in [("schemaVersion", True), ("schemaVersion", 2), ("videoId", "../../secret"),
                           ("apiKey", "must-not-publish"), ("searchGrounded", "true")]:
            data = copy.deepcopy(self.document); data[key] = value
            with self.assertRaises(ValueError): validate(data)
        with self.assertRaises(ValueError): validate(self.document, "abcdefghijk")

    def test_provenance_must_be_truthfully_typed_and_timezone_aware(self):
        self.document.update(generatedAt="2026-11-29T12:00:00Z", model="known-model", searchGrounded=True)
        validate(self.document)
        self.document["generatedAt"] = "2026-11-29T12:00:00"
        with self.assertRaises(ValueError): validate(self.document)

    def test_existing_seed_is_valid_and_omits_unknown_generation_metadata(self):
        path = pathlib.Path(__file__).resolve().parents[1] / "chapters/9mFfyMWGKiw.json"
        data = json.loads(path.read_text())
        validate(data, path.stem)
        self.assertEqual(len(data["chapters"]), 19)
        self.assertNotIn("generatedAt", data)
        self.assertNotIn("searchGrounded", data)

    def test_publisher_does_not_write_an_identical_record(self):
        import base64
        previous = {"sha": "old-sha", "content": base64.b64encode(encode(self.document)).decode()}
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(previous).encode()
        with mock.patch("urllib.request.urlopen", return_value=response) as request:
            publish.publish(self.document, "fake-test-token")
        self.assertEqual(request.call_count, 1)


if __name__ == "__main__": unittest.main()

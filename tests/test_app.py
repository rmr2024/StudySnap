import json
import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("TABLE_NAME", "test-table")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

import app  # noqa: E402

GOOD_REPLY = """```json
{"summary": "Normalization reduces redundancy.",
 "keyPoints": ["1NF: atomic values"],
 "flashcards": [{"front": "1NF?", "back": "Atomic values"}, {"front": "", "back": "dropped"}],
 "quiz": [{"question": "Which NF removes transitive deps?", "options": ["1NF","2NF","3NF","BCNF"], "answerIndex": 2, "explanation": "3NF"},
          {"question": "bad", "options": ["a"], "answerIndex": 5}]}
```"""


def test_extract_json_strips_fences():
    assert app.extract_json(GOOD_REPLY)["summary"].startswith("Normalization")


def test_validate_drops_malformed_items():
    deck = app.validate_deck(app.extract_json(GOOD_REPLY))
    assert len(deck["flashcards"]) == 1
    assert len(deck["quiz"]) == 1


def test_generate_rejects_short_notes():
    res = app.generate_handler({"body": json.dumps({"notes": "too short"})}, None)
    assert res["statusCode"] == 400


def test_generate_happy_path():
    table = MagicMock()
    with patch.object(app, "call_bedrock", return_value=GOOD_REPLY), patch.object(app, "_table", return_value=table):
        res = app.generate_handler({"body": json.dumps({"notes": "x" * 100, "title": "DBMS"})}, None)
    body = json.loads(res["body"])
    assert res["statusCode"] == 201
    assert body["title"] == "DBMS" and len(body["deckId"]) == 10
    table.put_item.assert_called_once()


def test_get_deck_validates_id():
    res = app.get_deck_handler({"pathParameters": {"deckId": "../etc"}}, None)
    assert res["statusCode"] == 400

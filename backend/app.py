"""StudySnap Lambda handlers.

POST /decks          -> body {"notes": "...", "title": "..."} ; generates a study deck with Bedrock
GET  /decks/{deckId} -> returns a previously generated deck (shareable link)
"""
import json
import os
import re
import time
import uuid
from decimal import Decimal

import boto3

MAX_NOTES_CHARS = 20_000
DECK_TTL_SECONDS = 30 * 24 * 3600  # decks auto-expire after 30 days

_dynamodb = boto3.resource("dynamodb")
_bedrock = None

PROMPT = """You are a helpful study assistant for university students.
Read the lecture notes below and respond with ONLY a JSON object, no prose, in exactly this shape:
{{
  "summary": "5-8 sentence plain-language summary",
  "keyPoints": ["short bullet", "..."],
  "flashcards": [{{"front": "question or term", "back": "answer or definition"}}],
  "quiz": [{{"question": "...", "options": ["A", "B", "C", "D"], "answerIndex": 0, "explanation": "..."}}]
}}
Give 5-8 key points, 8-12 flashcards and 5 quiz questions. Base everything strictly on the notes.

NOTES:
\"\"\"{notes}\"\"\"
"""


def _table():
    return _dynamodb.Table(os.environ["TABLE_NAME"])


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "access-control-allow-origin": "*"},
        "body": json.dumps(body, default=_json_default),
    }


def _json_default(value):
    # DynamoDB returns numbers as Decimal
    if isinstance(value, Decimal):
        return int(value) if value == int(value) else float(value)
    raise TypeError(f"Not serializable: {type(value)}")


def extract_json(text):
    """Pull the first JSON object out of a model reply (models sometimes wrap it in ``` fences)."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON")
    return json.loads(text[start : end + 1])


def validate_deck(deck):
    """Keep only well-formed items so the frontend never breaks on a bad model reply."""
    cards = [c for c in deck.get("flashcards", []) if c.get("front") and c.get("back")]
    quiz = [
        q
        for q in deck.get("quiz", [])
        if q.get("question")
        and isinstance(q.get("options"), list)
        and len(q["options"]) >= 2
        and isinstance(q.get("answerIndex"), int)
        and 0 <= q["answerIndex"] < len(q["options"])
    ]
    return {
        "summary": str(deck.get("summary", "")),
        "keyPoints": [str(p) for p in deck.get("keyPoints", [])],
        "flashcards": cards,
        "quiz": quiz,
    }


def call_bedrock(notes):
    global _bedrock
    if _bedrock is None:
        _bedrock = boto3.client("bedrock-runtime")
    reply = _bedrock.converse(
        modelId=os.environ.get("MODEL_ID", "amazon.nova-lite-v1:0"),
        messages=[{"role": "user", "content": [{"text": PROMPT.format(notes=notes)}]}],
        inferenceConfig={"maxTokens": 3000, "temperature": 0.3},
    )
    return reply["output"]["message"]["content"][0]["text"]


def generate_handler(event, _context):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _response(400, {"error": "Body must be JSON"})

    notes = (body.get("notes") or "").strip()
    title = (body.get("title") or "Untitled notes").strip()[:120]
    if len(notes) < 50:
        return _response(400, {"error": "Please paste at least 50 characters of notes"})
    notes = notes[:MAX_NOTES_CHARS]

    try:
        deck = validate_deck(extract_json(call_bedrock(notes)))
    except Exception as exc:  # noqa: BLE001 - surface a clean error to the client
        print(f"generation failed: {exc!r}")
        return _response(502, {"error": "Could not generate a deck, please try again"})

    item = {
        "deckId": uuid.uuid4().hex[:10],
        "title": title,
        "createdAt": int(time.time()),
        "expiresAt": int(time.time()) + DECK_TTL_SECONDS,
        **deck,
    }
    _table().put_item(Item=item)
    return _response(201, item)


def get_deck_handler(event, _context):
    deck_id = (event.get("pathParameters") or {}).get("deckId", "")
    if not re.fullmatch(r"[0-9a-f]{10}", deck_id):
        return _response(400, {"error": "Invalid deck id"})
    item = _table().get_item(Key={"deckId": deck_id}).get("Item")
    if not item:
        return _response(404, {"error": "Deck not found"})
    return _response(200, item)

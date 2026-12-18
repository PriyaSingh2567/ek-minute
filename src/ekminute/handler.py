"""Lambda entry point, behind a function URL.

GET  /       the web page
POST /check  {"text": "...", "sender_number": "+91..."} -> the verdict as JSON
"""
import base64
import json
import logging
import os
import time
import uuid
from pathlib import Path

from . import pipeline
from .model import model_signals

log = logging.getLogger()
log.setLevel(logging.INFO)

TABLE_NAME = os.environ.get("TABLE_NAME")
BUCKET_NAME = os.environ.get("BUCKET_NAME")
USE_MODEL = os.environ.get("USE_MODEL", "1") == "1"
CHECK_TTL_DAYS = 30
AUDIO_LINK_SECONDS = 3600

_PAGE = (Path(__file__).parent / "web" / "index.html").read_text(encoding="utf-8")
_clients: dict = {}


def _client(name: str):
    if name not in _clients:
        import boto3

        _clients[name] = boto3.client(name)
    return _clients[name]


def _response(status: int, body, content_type: str = "application/json") -> dict:
    if not isinstance(body, str):
        body = json.dumps(body, ensure_ascii=False)
    return {
        "statusCode": status,
        "headers": {"content-type": f"{content_type}; charset=utf-8"},
        "body": body,
    }


def _speak(check_id: str, text: str) -> str | None:
    """Say the Hindi reply with Polly and return a temporary link to the audio."""
    if not BUCKET_NAME:
        return None
    try:
        audio = _client("polly").synthesize_speech(
            Text=text, VoiceId="Kajal", Engine="neural", LanguageCode="hi-IN", OutputFormat="mp3"
        )["AudioStream"].read()
        key = f"replies/{check_id}.mp3"
        s3 = _client("s3")
        s3.put_object(Bucket=BUCKET_NAME, Key=key, Body=audio, ContentType="audio/mpeg")
        return s3.generate_presigned_url(
            "get_object", Params={"Bucket": BUCKET_NAME, "Key": key}, ExpiresIn=AUDIO_LINK_SECONDS
        )
    except Exception:
        log.exception("Could not create the spoken reply")
        return None


def _save(check_id: str, result: dict) -> None:
    """Keep a short record of the check. Only scrubbed text is stored."""
    if not TABLE_NAME:
        return
    try:
        now = int(time.time())
        _client("dynamodb").put_item(
            TableName=TABLE_NAME,
            Item={
                "pk": {"S": f"CHECK#{check_id}"},
                "created": {"N": str(now)},
                "expires": {"N": str(now + CHECK_TTL_DAYS * 86400)},
                "level": {"S": result["level"]},
                "rule": {"S": result["rule"]},
                "reasons": {"S": ",".join(r["code"] for r in result["reasons"])},
                "text": {"S": result["scrubbed_text"]},
                "seconds": {"N": str(result["seconds"])},
            },
        )
    except Exception:
        log.exception("Could not save the check record")


def _check(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", errors="replace")
    try:
        payload = json.loads(raw)
        text = payload["text"]
        assert isinstance(text, str)
    except Exception:
        return _response(400, {"error": 'Send JSON like {"text": "the message"}.'})

    sender = payload.get("sender_number")
    result = pipeline.check(
        text,
        sender_number=sender if isinstance(sender, str) else None,
        model=model_signals if USE_MODEL else None,
    )
    check_id = uuid.uuid4().hex
    result["id"] = check_id
    result["audio_url"] = _speak(check_id, result["spoken_hi"])
    _save(check_id, result)
    log.info("check %s level=%s rule=%s", check_id, result["level"], result["rule"])
    return _response(200, result)


def handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method, path = http.get("method", "GET"), event.get("rawPath", "/")
    if method == "GET" and path in ("/", "/index.html"):
        return _response(200, _PAGE, "text/html")
    if method == "POST" and path == "/check":
        return _check(event)
    return _response(404, {"error": "Not found."})

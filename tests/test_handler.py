import json
import os

os.environ["USE_MODEL"] = "0"

from ekminute import handler as h  # noqa: E402


def call(method, path, body=None):
    event = {"requestContext": {"http": {"method": method}}, "rawPath": path}
    if body is not None:
        event["body"] = json.dumps(body)
    return h.handler(event, None)


def test_page_is_served():
    response = call("GET", "/")
    assert response["statusCode"] == 200
    assert "Ek Minute" in response["body"]


def test_check_returns_a_verdict():
    response = call("POST", "/check", {"text": "Please share the OTP to get your refund today"})
    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body["level"] == "scam"
    assert body["audio_url"] is None  # no bucket configured in tests


def test_bad_request():
    assert call("POST", "/check", {"message": "wrong key"})["statusCode"] == 400


def test_unknown_path():
    assert call("GET", "/nope")["statusCode"] == 404

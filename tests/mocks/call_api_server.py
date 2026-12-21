import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse


class CallApiHandler(BaseHTTPRequestHandler):
    calls: dict[str, dict[str, Any]] = {}
    external_ids: dict[str, str] = {}
    next_call_number = 1

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        body = self._read_json()

        if path == "/api/v1/calls":
            self._create_call(body)
            return

        parts = path.strip("/").split("/")
        if (
            len(parts) == 5
            and parts[:3] == ["api", "v1", "calls"]
            and parts[4] == "events"
        ):
            self._create_event(parts[3], body)
            return

        self._send_json(404, {"error": "Not found"})

    def do_GET(self) -> None:
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) != 4 or parts[:3] != ["api", "v1", "calls"]:
            self._send_json(404, {"error": "Not found"})
            return

        call = self.calls.get(parts[3])
        if call is None:
            self._send_json(404, {"error": "Call not found"})
            return
        self._send_json(200, {"id": parts[3], "status": call["status"]})

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _create_call(self, body: dict[str, Any]) -> None:
        external_id = body.get("externalId")
        customer_id = body.get("customerId")
        if not external_id or not customer_id:
            self._send_json(400, {"error": "externalId and customerId are required"})
            return
        if external_id in self.external_ids:
            self._send_json(409, {"error": "Call already exists"})
            return

        call_id = f"call-{self.next_call_number}"
        type(self).next_call_number += 1
        self.calls[call_id] = {"status": "CREATED"}
        self.external_ids[external_id] = call_id
        self._send_json(201, {"id": call_id, "status": "CREATED"})

    def _create_event(self, call_id: str, body: dict[str, Any]) -> None:
        call = self.calls.get(call_id)
        if call is None:
            self._send_json(404, {"error": "Call not found"})
            return
        duration_sec = body.get("durationSec")
        if not isinstance(duration_sec, int) or isinstance(duration_sec, bool) or duration_sec <= 0:
            self._send_json(400, {"error": "durationSec must be a positive integer"})
            return
        if body.get("type") != "CALL_COMPLETED" or not body.get("eventId"):
            self._send_json(400, {"error": "Invalid completion event"})
            return

        self._send_json(202, {"accepted": True})
        timer = threading.Timer(0.1, self._mark_completed, args=(call_id,))
        timer.daemon = True
        timer.start()

    @classmethod
    def _mark_completed(cls, call_id: str) -> None:
        call = cls.calls.get(call_id)
        if call is not None:
            call["status"] = "COMPLETED"

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length)
        try:
            parsed = json.loads(raw_body or b"{}")
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def _send_json(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class CallApiServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

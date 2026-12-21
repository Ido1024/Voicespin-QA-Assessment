import time

import allure
from playwright.sync_api import APIResponse

from src.api.calls_page import CallsPage


class CallFlow:
    def __init__(self, calls_page: CallsPage) -> None:
        self.calls_page = calls_page

    @allure.step("Create a call and verify the response")
    def create_call(self, external_id: str, customer_id: str) -> dict:
        response = self.calls_page.create_call(external_id, customer_id)
        self._require_status(response, 201, "Call creation")
        body = response.json()

        assert body.get("id"), "Call creation response did not contain an id"
        assert body.get("status") == "CREATED", (
            f"Expected initial status CREATED, got {body.get('status')!r}"
        )
        return body

    @allure.step("Complete call {call_id} and wait for status COMPLETED")
    def complete_call(
        self, call_id: str, event_id: str, duration_sec: int
    ) -> None:
        event_response = self.calls_page.send_completion_event(
            call_id, event_id, duration_sec
        )
        self._require_status(event_response, 202, "Completion event submission")

        deadline = time.monotonic() + 3
        last_status = None
        while time.monotonic() < deadline:
            response = self.calls_page.get_call(call_id)
            self._require_status(response, 200, "Call status lookup")
            body = response.json()
            last_status = body.get("status")
            if last_status == "COMPLETED":
                return
            time.sleep(0.1)

        raise AssertionError(
            f"Call {call_id} did not reach COMPLETED within 3 seconds; "
            f"last status was {last_status!r}"
        )

    @staticmethod
    def _require_status(response: APIResponse, expected: int, operation: str) -> None:
        assert response.status == expected, (
            f"{operation} returned HTTP {response.status}; "
            f"response body: {response.text()}"
        )

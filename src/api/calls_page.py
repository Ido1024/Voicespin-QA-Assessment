from playwright.sync_api import APIRequestContext, APIResponse


class CallsPage:
    def __init__(self, request: APIRequestContext) -> None:
        self._request = request

    def create_call(self, external_id: str, customer_id: str) -> APIResponse:
        return self._request.post(
            "/api/v1/calls",
            data={"externalId": external_id, "customerId": customer_id},
        )

    def get_call(self, call_id: str) -> APIResponse:
        return self._request.get(f"/api/v1/calls/{call_id}")

    def send_completion_event(
        self, call_id: str, event_id: str, duration_sec: int
    ) -> APIResponse:
        return self._request.post(
            f"/api/v1/calls/{call_id}/events",
            data={
                "eventId": event_id,
                "type": "CALL_COMPLETED",
                "durationSec": duration_sec,
            },
        )

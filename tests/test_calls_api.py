import allure
from playwright.sync_api import APIResponse

from src.api.calls_page import CallsPage
from src.flows.call_flow import CallFlow


@allure.feature("Calls API")
@allure.story("Create and complete a call")
def test_call_can_be_created_and_completed(
    calls_page: CallsPage,
    call_flow: CallFlow,
    unique_ids: tuple[str, str],
) -> None:
    external_id, event_id = unique_ids

    with allure.step("Create a call and verify its initial response"):
        created_call = call_flow.create_call(external_id, "customer-10")
        call_id = created_call["id"]

    with allure.step("Submit a valid completion event and verify eventual status"):
        call_flow.complete_call(call_id, event_id, duration_sec=65)
        response = calls_page.get_call(call_id)
        assert response.status == 200
        assert response.json() == {"id": call_id, "status": "COMPLETED"}


@allure.feature("Calls API")
@allure.story("Reject duplicate call creation")
def test_duplicate_call_creation_returns_conflict(
    calls_page: CallsPage,
    unique_ids: tuple[str, str],
) -> None:
    external_id, _ = unique_ids

    with allure.step("Create the initial call"):
        first_response = calls_page.create_call(external_id, "customer-10")
        assert first_response.status == 201

    with allure.step("Submit the same external identifier again"):
        duplicate_response = calls_page.create_call(external_id, "customer-10")
        assert duplicate_response.status == 409


@allure.feature("Calls API")
@allure.story("Reject an invalid completion event")
def test_completion_event_with_non_positive_duration_returns_bad_request(
    calls_page: CallsPage,
    unique_ids: tuple[str, str],
) -> None:
    external_id, event_id = unique_ids
    create_response = calls_page.create_call(external_id, "customer-10")
    assert create_response.status == 201
    call_id = create_response.json()["id"]

    with allure.step("Submit a completion event with a zero duration"):
        response: APIResponse = calls_page.send_completion_event(
            call_id, event_id, duration_sec=0
        )
        assert response.status == 400


@allure.feature("Calls API")
@allure.story("Return not found for a missing call")
def test_get_missing_call_returns_not_found(calls_page: CallsPage) -> None:
    with allure.step("Request a call identifier that was not created"):
        response = calls_page.get_call("call-does-not-exist")
        assert response.status == 404


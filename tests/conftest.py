import os
import threading
import uuid
from collections.abc import Iterator

import allure
import pytest
from playwright.sync_api import APIRequestContext, Playwright

from src.api.calls_page import CallsPage
from src.flows.call_flow import CallFlow
from tests.mocks.call_api_server import CallApiHandler, CallApiServer


@pytest.fixture
def api_base_url() -> Iterator[str]:
    configured_url = os.getenv("BASE_URL")
    if configured_url:
        yield configured_url.rstrip("/")
        return

    CallApiHandler.calls = {}
    CallApiHandler.external_ids = {}
    CallApiHandler.next_call_number = 1
    server = CallApiServer(("127.0.0.1", 0), CallApiHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with allure.step("Before each test: start an isolated API mock"):
            base_url = f"http://127.0.0.1:{server.server_port}"
        yield base_url
    finally:
        with allure.step("After each test: stop the isolated API mock"):
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


@pytest.fixture
def api_request(
    playwright: Playwright, api_base_url: str
) -> Iterator[APIRequestContext]:
    with allure.step("Before each test: create the API request context"):
        request = playwright.request.new_context(base_url=api_base_url, timeout=5000)
    try:
        yield request
    finally:
        with allure.step("After each test: dispose the API request context"):
            request.dispose()


@pytest.fixture
def calls_page(api_request: APIRequestContext) -> CallsPage:
    return CallsPage(api_request)


@pytest.fixture
def call_flow(calls_page: CallsPage) -> CallFlow:
    return CallFlow(calls_page)


@pytest.fixture
def unique_ids() -> Iterator[tuple[str, str]]:
    value = uuid.uuid4().hex
    yield f"ext-{value}", f"event-{value}"

# Assignment 5: AI Usage and Critical Review

**AI tool:** Copilot SDK in VS Code (this assistant).

## 1. Prompt submitted to the AI

```text
<role>
You are a Senior QA Automation Engineer specializing in Python, API testing, and distributed systems.
</role>

<context>
Tech stack:
- Python
- Pytest
- Requests
- Allure Report

System description:
The system manages customer service calls and processes events asynchronously through a Message Queue.

API endpoint:
POST /api/v1/calls/{id}/events

Example request:
{
  "eventId": "event-777",
  "type": "CALL_COMPLETED",
  "durationSec": 65
}

Expected behavior:
- A valid event returns HTTP 202 Accepted.
- Sending the same eventId again returns HTTP 200 with {"duplicate": true}.
- Each event must be stored only once in the database.
</context>

<task>
Design an automated test for a scenario in which the same event is delivered more than once to a Message Queue consumer.
The goal is to verify that duplicate messages do not cause duplicate database records or repeated processing.
</task>

<requirements>
1. Explain the test scenario and the steps required to reproduce it.
2. Provide a Python/Pytest automation example.
3. Verify that the same event is stored only once, even if it is received multiple times.
4. Verify the expected API response and the final call status.
5. Consider possible retry mechanisms and timeout scenarios.
6. Explain how the test results can be documented using Allure Report.
</requirements>

<constraints>
- Use clean and maintainable Python code.
- Use unique eventId values for test isolation.
- Do not assume that a timeout necessarily means the message was not delivered.
- Do not invent existing application functions or infrastructure that were not provided.
- Clearly state any assumptions and limitations of the proposed solution.
</constraints>

<output_format>
Provide the answer in these sections:
1. Test Scenario
2. Automation Implementation
3. Expected Results
4. Assumptions and Limitations
5. Suggested Improvements

Keep the solution practical and explain the important testing decisions.
</output_format>
```

## 2. Main proposal from the AI

The AI recommended separating API-level duplicate checks from a test that delivers duplicate messages directly to the consumer. Its key point was:

> "The API test alone is not sufficient to prove that the consumer handles duplicate delivery correctly."

The AI also noted that the API might detect the repeated event before another message reaches the queue. It suggested verifying persistence and final call status, while accounting for retry and timeout behavior.

## 3. Limitations identified

1. **Direct consumer access is required:** The test needs a way to send a duplicate message directly to the consumer, not merely call the API twice. The API could detect the repeat and reject it before another message is queued.
2. **A database row count is not enough:** Confirming that only one event row exists does not prove that the associated business operation was not performed twice.

## 4. Improvement made

In the proposed test, I added checks for how many times the consumer received the message and how many business operations were performed. This is intended to verify that the message was received twice but processed only once.

# Written Answers: Assignments 1, 2(a), 3, 4, and 6

## Assignment 1: Test Planning

### 1. Valid call creation: Happy path

**What is tested:** Create a new call using `POST /api/v1/calls` with valid `externalId` and `customerId` values.

**Expected result:**

- The server returns `201 Created`.
- The response contains a unique call `id`.
- The initial status is `CREATED`.
- The call can be retrieved using the returned ID, with `200 OK`.

**Priority:** High.

### 2. Create a call with a duplicate `externalId`

**What is tested:** Submit two call-creation requests with the same `externalId`.

**Expected result:**

- The first request returns `201 Created`.
- The second request returns `409 Conflict`.
- No second call is created with that `externalId`.
- The original call's data remains valid.

**Priority:** High.

### 3. Create a call with a required field missing

**What is tested:** Submit a call-creation request without `externalId` or without `customerId`.

**Expected result:**

- The server returns `400 Bad Request`.
- A suitable explanation of the missing field is returned, if the API provides an error message.
- No partial call is stored.

**Priority:** High.

### 4. Submit a completion event with an invalid `durationSec`

**What is tested:** Create a call, then submit a `CALL_COMPLETED` event with `durationSec` equal to zero or less than zero.

**Expected result:**

- The server returns `400 Bad Request`.
- The event is not stored.
- The call remains in `CREATED`.
- The status is not incorrectly changed to `COMPLETED`.

**Priority:** High.

### 5. Submit the same event twice

**What is tested:** Submit the same `eventId` twice for one call.

**Expected result:**

- The first request returns `202 Accepted`.
- The second request returns `200 OK` with `{"duplicate": true}`.
- The event is stored only once.
- The call reaches `COMPLETED` within three seconds.

**Priority:** High.

### First three tests to run in CI

1. **Valid call creation:** This is the basic system operation. If calls cannot be created, testing the remaining workflows is not useful.
2. **Call completion via an event:** This tests the main workflow, including communication between the API, message queue, and status-updating service.
3. **Repeat-event handling:** This is important to prevent duplicate processing, which could cause duplicate data or incorrect business outcomes.

Together, these tests cover call creation, the main asynchronous workflow, and handling of repeated delivery. Validation tests and edge cases can be added afterward.

## Assignment 2(a): Problems in the Existing Test

1. **Hard-coded call ID:** The test uses `call-123` rather than the ID returned by the server.
2. **Call-creation response is not checked:** It does not verify that creation returned `201 Created`. The test may continue even if creation failed.
3. **No completion event is submitted:** The test expects the call to become `COMPLETED` without sending the event that should cause that transition.
4. **Fixed `time.sleep(3)`:** A fixed wait wastes time when the response arrives early and can still fail if processing takes longer than three seconds.
5. **Hard-coded base URL:** `localhost:8000` is embedded in the code, making it difficult to run against different environments.
6. **Hard-coded `externalId`:** The value may already exist from a previous run, causing a `409` because the API requires it to be unique.

## Assignment 3: SQL and Data Validation

### 1. Find duplicate events by `call_id` and `event_id`

```sql
SELECT
    call_id,
    event_id,
    COUNT(*) AS duplicate_count
FROM call_events
GROUP BY call_id, event_id
HAVING COUNT(*) > 1;
```

**Possible causes:**

- The message queue delivered the same message more than once.
- The producer retried after a timeout.
- The consumer processed a message that had already been processed.
- Duplicate handling is not implemented correctly.
- The database has no constraint preventing duplicates for this business key.

### 2. Find completed calls without a `CALL_COMPLETED` event

```sql
SELECT
    c.id,
    c.status
FROM calls AS c
LEFT JOIN call_events AS ce
    ON c.id = ce.call_id
    AND ce.event_type = 'CALL_COMPLETED'
WHERE c.status = 'COMPLETED'
  AND ce.id IS NULL;
```

**Possible causes:**

1. The call status was updated without storing a `CALL_COMPLETED` event.
2. Storing the event in the database failed.
3. Updating the call status and storing the event were not synchronized.
4. The consumer did not process the event or failed during processing.
5. The event was stored with an incorrect `event_type`.

## Assignment 4: Log Analysis and Bug Report

### 1. Identified issue

The logs show the same event being inserted twice into the database: the same `eventId` resulted in two insert operations.

### 2. Two possible causes

1. The message may have reached the queue, but its acknowledgement did not return before the timeout. The producer may have treated the publish as failed and sent the message again.
2. The consumer may not check whether the `eventId` already exists, or the database may not enforce uniqueness.

These are possible explanations; the logs alone do not prove which caused the duplicate insert.

### 3. Automated reproduction and verification

1. Create a new call.
2. Submit a call-completion event.
3. Cause the queue publish to time out on the first attempt and succeed on the second.
4. Query the database for the number of records matching that `call_id` and `event_id`.
5. Verify that only one record exists and that the call reaches `COMPLETED` within three seconds.

### 4. Bug report

**Title:** Duplicate event is inserted into the database after a queue publish timeout and retry

**Steps to Reproduce:**

1. Create a new call using the API.
2. Submit a `CALL_COMPLETED` event with a unique `eventId` (for example, `ev-7`).
3. Simulate a timeout during the first queue publish attempt.
4. Allow the second publish attempt to succeed.
5. Check the database for records with the same `call_id` and `event_id`.

**Expected Result:**

The event is stored only once, including when a timeout and retry occur. The call status changes to `COMPLETED` within three seconds.

**Actual Result:**

The same event was inserted twice:

- First insertion: `row=501`
- Second insertion: `row=502`

**Evidence:**

```text
10:02:31.020 QUEUE publish ev-7 attempt=1 timeout
10:02:31.320 QUEUE publish ev-7 attempt=2 success
10:02:31.390 CONSUMER ev-7 inserted row=501
10:02:31.402 CONSUMER ev-7 inserted row=502
```

**Note:** Possible causes include duplicate message publishing after a timeout or missing duplicate handling in the consumer. Further investigation is needed to confirm the root cause.

## Assignment 6: CI/CD and Performance Testing

### 1. Integrating automated tests into CI/CD

I would integrate the automated tests into a GitLab CI pipeline. A pipeline would run automatically for every pull request and perform these steps:

1. Install the libraries and dependencies required to run the tests.
2. Configure the test environment using environment variables such as `BASE_URL` and any required credentials.
3. Run API smoke and regression tests to verify core functionality and check that changes have not broken existing behavior.
4. Generate an Allure report from the test results.
5. Save the report as a pipeline artifact so the results can be reviewed and failures investigated.

Test reports and results should be retained even when tests fail. For investigations, the Allure report can include request and response details, logs, and error information. For UI tests using Playwright, screenshots, videos, and traces can also be saved to help identify where a failure occurred.

### 2. Load test for 100 concurrent users

I would use JMeter to simulate 100 concurrent users performing these operations:

- Create calls.
- Submit call-completion events.
- Check that call status changes to `COMPLETED`.

I would increase the number of users gradually until reaching 100 and run the test for a defined period.

I would monitor:

- **Response time**: how long the server takes to respond.
- **Throughput**: how many requests the system processes over time.
- **Error rate**: the percentage of failed requests.
- **CPU usage** and **memory usage**.
- **Queue processing time**: how long messages take to be processed.
- Whether calls reach `COMPLETED` within three seconds and events are stored only once under load.
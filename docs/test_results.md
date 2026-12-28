
# Test Results – Customer Calling Agent

## 1. Automated Unit Tests

The project currently has 25 automated tests.

Previously reported execution:

```text
Ran 25 tests

OK
```

Run the tests using:

```cmd
chcp 65001
set PYTHONUTF8=1
python -m unittest discover -s tests -v
```

## 2. Assignment Test Scenarios

| Test | Customer Behaviour | Expected Result |
|---|---|---|
| 1 | Presses 7 | Invalid input saved and reprompted |
| 2 | Does not answer | No-answer saved, booking unchanged |
| 3 | Presses 1, then says they will not be home | Human review |
| 4 | Says sometime after lunch, maybe | Clarification or human review |
| 5 | Requests an occupied slot | Original booking retained |
| 6 | Reports burning smell | Urgent human escalation |
| 7 | Asks unknown repair price | Unknown answer and human follow-up |
| 8 | Says do not call again | Do-not-call preference recorded |

## 3. Existing Automated Test Coverage

The previously reported passing tests include:

- Customer confirmation.
- Customer cancellation.
- Rescheduling.
- Busy appointment slot.
- Waiting-list assignment.
- Hindi customer responses.
- English customer responses.
- FAQ handling.
- Urgent safety detection.
- Do-not-call handling.
- Human escalation.
- Database connections.
- MongoDB collection checks.
- Technician-slot uniqueness.

## 4. Manual Verification

Run each exact scenario through the application.

Record:

- Customer input.
- Agent response.
- Final outcome.
- Appointment status.
- Escalation status.
- Database record.

Do not mark a scenario passed until it has actually been executed.

## 5. Expected Safety Behaviour

The application must not automatically assign technicians when a customer reports:

- Burning smell.
- Gas smell.
- Smoke.
- Fire.
- Electrical sparks.

Such cases require human intervention.

## 6. Conclusion

The previously reported 25 automated tests passed successfully.

The eight assignment scenarios should also be verified with exact inputs before final submission.

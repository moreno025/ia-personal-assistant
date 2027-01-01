# Spec Delta

## ADDED Requirements

### Requirement: Moment in which a task is closed
The system SHALL keep the instant at which a pending task was completed or skipped. Repeating the same action MUST NOT change it, completing a skipped task SHALL replace it, and setting the task back to pending SHALL remove it.

#### Scenario: Completing twice
- **WHEN** a task is completed on Monday and completed again on Tuesday
- **THEN** its instant is still the one of Monday

#### Scenario: Back to pending
- **WHEN** a task that is done is set back to pending
- **THEN** it has no instant

#### Scenario: Skipped and then done
- **WHEN** a skipped task is completed
- **THEN** its instant is the one at which it was completed

#### Scenario: Closed before this rule
- **WHEN** a task was completed before the system kept this instant
- **THEN** it stays done, without an instant

### Requirement: Deleted tasks are kept out of the app
A deleted task SHALL be kept in the database with the instant of its deletion. It MUST NOT appear in the agenda, among the overdue tasks, in a plan, in a review saved afterwards or in any reply of the API, and MUST NOT count as an identical task.

#### Scenario: Kept for the future
- **WHEN** a task is deleted
- **THEN** its row still exists, with the instant of the deletion

#### Scenario: Using it again
- **WHEN** a deleted task is viewed, changed, completed or deleted again with its identifier
- **THEN** it is rejected as a task that does not exist, and its row does not change

#### Scenario: Creating it again
- **WHEN** "Dentista" for tomorrow at 10:00 was deleted and the same task is created
- **THEN** it is saved as a new task

## MODIFIED Requirements

### Requirement: Delete a task
The system SHALL delete a pending, done or skipped task, which cannot be restored from the app. It MUST reject a task that does not exist.

#### Scenario: Existing task
- **WHEN** a task is deleted
- **THEN** it no longer appears in the agenda and the other tasks do not change

#### Scenario: Unknown task
- **WHEN** a task that does not exist, or whose identifier is not valid, is deleted
- **THEN** it is rejected with the reason

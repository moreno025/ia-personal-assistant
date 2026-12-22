# Spec Delta

## ADDED Requirements

### Requirement: Delete a task
The system SHALL delete a pending or done task permanently. It MUST reject a task that does not exist.

#### Scenario: Existing task
- **WHEN** a task is deleted
- **THEN** it no longer appears in the agenda and the other tasks do not change

#### Scenario: Unknown task
- **WHEN** a task that does not exist, or whose identifier is not valid, is deleted
- **THEN** it is rejected with the reason

### Requirement: Count postponements
Each task SHALL count how many times it has been postponed, starting at zero. A move postpones a task when its last possible day becomes later. Other changes MUST NOT alter the count.

#### Scenario: Later day
- **WHEN** a task is moved from Tuesday to Friday
- **THEN** its count increases by one

#### Scenario: Earlier day or another time
- **WHEN** a task is moved to an earlier day, or only its time changes
- **THEN** its count does not change

#### Scenario: From the week to one of its days
- **WHEN** a task for a week is moved to a day of that week
- **THEN** its count does not change

## REMOVED Requirements

### Requirement: Tasks last while the API runs
**Reason**: Tasks are stored in a database and survive a restart.
**Migration**: See "Data survives a restart" in `data-storage`. Tasks in memory were never kept, so there is no data to move.

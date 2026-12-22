# tasks Specification

## Purpose
Defines what a task is and the rules to create, view, move and complete tasks, whoever asks for it: the assistant now, and the dashboard later.

## Requirements

### Requirement: Task content
A task SHALL have a title of 1 to 200 characters without spaces around it, a status that is pending or done, and either a day or a whole week. It MAY have a duration of 1 to 1440 minutes and, only if it has a day, a start time with hours and minutes. A new task is pending.

#### Scenario: Task with time
- **WHEN** a task is created with the title "Dentista", a day and the time 10:00
- **THEN** it is saved as pending with those values and without duration

#### Scenario: Invalid content
- **WHEN** a task is created with a blank title, a title of 201 characters or a duration of 0 minutes
- **THEN** it is rejected with the reason and nothing is saved

### Requirement: Tasks for a week
A task for a week SHALL mean that it can be done on any day from Monday to Sunday of that week. It is done once and does not repeat.

#### Scenario: Any day of the week
- **WHEN** a task is created for the week of Thursday, March 11, 2027
- **THEN** it belongs to the week from March 8 to March 14, without a day or a time

### Requirement: Tasks without a day
The system SHALL save a task without a day for the current week. It MUST reject a task that has a time but no day.

#### Scenario: No day
- **WHEN** a task is created without a day and without a time
- **THEN** it is saved for the current week

#### Scenario: Time without a day
- **WHEN** a task is created at 10:00 without a day
- **THEN** it is rejected with a reason that says the day is missing, and nothing is saved

### Requirement: No identical tasks
The system MUST reject creating a task when there is a pending one with the same title, ignoring capital letters, for the same day and time, for the same day without time, or for the same week.

#### Scenario: Same task twice
- **WHEN** there is a pending task "Dentista" for tomorrow at 10:00 and "dentista" is created for tomorrow at 10:00
- **THEN** it is rejected with the reason and there is still only one

#### Scenario: Same title at another time
- **WHEN** there is a pending task "Paseo" today at 9:00 and "Paseo" is created for today at 20:00
- **THEN** both exist

### Requirement: Dates in the time zone of the user
The date and time of a task SHALL be those of the calendar and clock of the user, in the configured time zone. "Today" SHALL be the current date in that time zone.

#### Scenario: Just after midnight
- **WHEN** it is 23:30 UTC on June 1 and the time zone is `Europe/Madrid`
- **THEN** today is June 2

### Requirement: No tasks in the past
The system MUST reject creating a task on a day before today or for a week that has ended, or moving one to them. Today is accepted, whatever the time, and so is the current week.

#### Scenario: Yesterday
- **WHEN** a task is created for yesterday or moved to yesterday
- **THEN** it is rejected with a reason that includes today's date, and nothing changes

#### Scenario: Current week
- **WHEN** it is Sunday and a task is created for the current week
- **THEN** it is saved

#### Scenario: Earlier today
- **WHEN** it is 18:00 and a task is created for today at 10:00
- **THEN** it is saved

### Requirement: View the agenda
The system SHALL return the pending and done tasks between two dates, both included, ordered by date and then by time, with the tasks without time first in each day. The tasks of the weeks that those dates touch SHALL come at the end. The range MUST NOT be longer than 31 days or end before it starts.

#### Scenario: Tasks in the range
- **WHEN** the agenda of a day is requested and it has a task at 12:00, another at 9:00 and another without time
- **THEN** it returns the one without time, the one at 9:00 and the one at 12:00

#### Scenario: Tasks of the week
- **WHEN** the agenda of a Wednesday is requested and there is a task for that week
- **THEN** it is included after the tasks of that day

#### Scenario: Empty range
- **WHEN** there are no tasks in the range
- **THEN** it returns an empty list, not an error

#### Scenario: Invalid range
- **WHEN** the range has 32 days or ends before it starts
- **THEN** it is rejected with the reason

### Requirement: Move a task
The system SHALL change the day, the time or both of a pending task, and keep whatever is not given. It SHALL also move a task to a week, which removes its time. It MUST reject a move without anything new, of a task that is done, or of a task that does not exist.

#### Scenario: Only the date
- **WHEN** a task at 10:00 is moved to another date without giving a time
- **THEN** it changes its date and stays at 10:00

#### Scenario: From the week to a day
- **WHEN** a task for a week is moved to a day
- **THEN** it belongs only to that day

#### Scenario: Time for a task of the week
- **WHEN** a task for a week receives a time without a day
- **THEN** it is rejected with a reason that says the day is missing

#### Scenario: Task already done
- **WHEN** a task that is done is moved
- **THEN** it is rejected with the reason and does not change

#### Scenario: Unknown task
- **WHEN** a task that does not exist is moved
- **THEN** it is rejected with the reason

### Requirement: Complete a task
The system SHALL mark a task as done. Completing it again SHALL leave it done without an error. It MUST reject a task that does not exist.

#### Scenario: Pending task
- **WHEN** a pending task is completed
- **THEN** it appears as done in the agenda

#### Scenario: Task already done
- **WHEN** a task that is done is completed
- **THEN** it stays done and there is no error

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

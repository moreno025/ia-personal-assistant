# day-plan Specification

## Purpose
Defines how the assistant proposes a schedule for a day, which rules that proposal always meets and how the user confirms it before anything is saved.

## Requirements

### Requirement: Propose without saving
When the user asks to organize a day, the assistant SHALL propose a time for the tasks that can be done that day. The proposal MUST NOT change any task.

#### Scenario: Organize tomorrow
- **WHEN** there are two tasks without time for tomorrow and the user says "Organízame el día de mañana"
- **THEN** the reply includes a plan with a time for each one, and both tasks still have no time

#### Scenario: Nothing to plan
- **WHEN** the day and its week have no pending tasks without time
- **THEN** there is no plan and the reply says so

#### Scenario: Only a comment
- **WHEN** the user says that tomorrow is very busy, without asking to organize it
- **THEN** no task changes

### Requirement: Only tasks without a time
A plan SHALL only contain pending tasks without a time, of that day or of its week. It MUST NOT move a task that already has a time, include a task of another day or create new ones.

#### Scenario: Appointment
- **WHEN** the dentist is at 10:00 and the user asks to organize that day
- **THEN** the dentist stays at 10:00 and the plan is built around it

#### Scenario: Task of another day
- **WHEN** the model includes in the plan a task of the following day
- **THEN** the plan is rejected with the reason

### Requirement: No overlaps
The system MUST reject a plan in which two tasks overlap, or in which one overlaps a pending task of that day with a time. A task can start when another one ends. For a task with a time and without duration, one hour SHALL be assumed.

#### Scenario: One after the other
- **WHEN** a task goes from 10:00 to 11:00 and the next one starts at 11:00
- **THEN** the plan is accepted

#### Scenario: Partial overlap
- **WHEN** a task goes from 10:00 to 11:00 and another one starts at 10:30
- **THEN** the plan is rejected with the names of both

#### Scenario: Appointment without duration
- **WHEN** the dentist is at 10:00 without duration and the plan places a task at 10:30
- **THEN** the plan is rejected

### Requirement: Hours of the plan
A plan SHALL be between 9:00 and 21:00, unless the user gives other hours, and SHALL say which hours it used. Every task MUST start and end within them. For today, no task can start before the current time. A day in the past MUST be rejected.

#### Scenario: Other hours
- **WHEN** the user says "Organízame mañana de 16 a 20"
- **THEN** every task of the plan starts at 16:00 or later and ends at 20:00 or earlier

#### Scenario: Today
- **WHEN** it is 17:30 and the user asks to organize today
- **THEN** no task of the plan starts before 17:30

#### Scenario: The day is over
- **WHEN** it is 21:30 and the user asks to organize today without giving hours
- **THEN** there is no plan and the reply explains why

### Requirement: Proposed durations
A plan SHALL respect the duration of each task. If a task has none, the assistant SHALL propose one, and the plan SHALL mark it as proposed. It is saved with the task when the plan is confirmed.

#### Scenario: Task without duration
- **WHEN** "Comprar leche" has no duration and the plan gives it 30 minutes
- **THEN** the plan shows those 30 minutes as proposed

#### Scenario: Task with duration
- **WHEN** a task lasts 90 minutes and the model asks to plan it with 30
- **THEN** the plan uses 90 minutes

### Requirement: Tasks that do not fit
The assistant SHALL receive which tasks of that day and of its week were left out of the plan, and SHALL be instructed to tell the user. Those tasks MUST NOT change.

#### Scenario: Too much for one day
- **WHEN** the tasks need more hours than there are
- **THEN** the reply names those that were left out, and they stay as they were

### Requirement: Confirmation before saving
A plan SHALL only be saved while answering the message that follows its proposal, when the user confirms it. A plan proposed while answering a message MUST NOT be saved in that same message.

#### Scenario: Confirmed
- **WHEN** the user answers "Sí, guarda el plan"
- **THEN** every task of the plan has its day, time and duration

#### Scenario: Changes requested
- **WHEN** the user answers "El gimnasio más tarde"
- **THEN** nothing is saved and the assistant proposes another plan, which needs its own confirmation

#### Scenario: Rejected
- **WHEN** the user answers "No, descarta el plan"
- **THEN** no task changes

#### Scenario: Another topic
- **WHEN** the user talks about something else and later says "Vale, guárdalo"
- **THEN** the plan is not saved and the assistant offers to propose it again

#### Scenario: New plan and confirmation in one message
- **WHEN** the model proposes a new plan and asks to save while answering the same message
- **THEN** nothing is saved, not even the previous plan

#### Scenario: Restart before the answer
- **WHEN** the assistant proposes a plan, the API restarts and the user confirms it
- **THEN** the plan is saved

### Requirement: Save exactly what was shown
Confirming SHALL save the plan as it was shown, without the model writing it again. All its tasks SHALL be saved, or none.

#### Scenario: Same times
- **WHEN** a plan with the gym at 18:00 is confirmed
- **THEN** the gym is saved at 18:00

#### Scenario: Failure while saving
- **WHEN** the database fails while a plan of three tasks is saved
- **THEN** none of the three changes

### Requirement: Plan that is no longer valid
If the tasks changed after the proposal and the plan no longer meets its rules, or its day has passed, confirming it MUST NOT save anything and the assistant SHALL be told the reason. The time that passes until the user answers MUST NOT invalidate it.

#### Scenario: Task changed in the panel
- **WHEN** a task of the plan is deleted, completed or given a time before confirming
- **THEN** nothing is saved and the reply says that the plan is no longer valid

#### Scenario: New appointment
- **WHEN** an appointment that overlaps the plan is created before confirming
- **THEN** nothing is saved and the reply explains it

#### Scenario: Answer a few minutes later
- **WHEN** a plan whose first task starts at 17:30 is confirmed at 17:35 of the same day
- **THEN** the plan is saved

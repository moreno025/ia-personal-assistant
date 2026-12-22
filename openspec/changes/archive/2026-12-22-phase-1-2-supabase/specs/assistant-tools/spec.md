# Spec Delta

## ADDED Requirements

### Requirement: Confirmation before deleting
The system MUST NOT delete a task the first time that the assistant requests it. That request SHALL change nothing and tell the model to ask the user. A task SHALL only be deleted while answering the message that follows the question, and only if it is one of the tasks requested then.

#### Scenario: First request
- **WHEN** the user says "Borra la cita del dentista de mañana"
- **THEN** the task still exists and the reply names it and asks for confirmation

#### Scenario: Confirmed
- **WHEN** the user answers "Sí" to that question
- **THEN** the task is deleted and the reply confirms it

#### Scenario: Repeated request in the same message
- **WHEN** the model requests the same deletion twice while answering one message
- **THEN** nothing is deleted

#### Scenario: Another task
- **WHEN** the assistant asked about one task and, in the next message, the model requests to delete a different one
- **THEN** neither is deleted by that request and the new one needs its own confirmation

#### Scenario: Several tasks
- **WHEN** the assistant asked about two tasks at once and the user confirms both
- **THEN** both are deleted

### Requirement: Confirmations expire
A request to delete SHALL expire if the next message of the user does not confirm it. It SHALL survive a restart of the API between the question and the answer.

#### Scenario: Another topic
- **WHEN** the assistant asks for confirmation, the user talks about something else and later says "Sí, bórrala"
- **THEN** the task is not deleted and the assistant asks again

#### Scenario: Rejected
- **WHEN** the user answers "No, déjala"
- **THEN** the task still exists

#### Scenario: Restart before the answer
- **WHEN** the assistant asks for confirmation, the API restarts and the user confirms
- **THEN** the task is deleted

## MODIFIED Requirements

### Requirement: Task tools
The assistant SHALL be able to create a task, view the agenda, move a task, complete a task and delete a task, following the rules of `tasks`. Each result SHALL include the identifier, title, date and day of the week, or first and last day of its week, time, duration and status of the affected tasks.

#### Scenario: Dictated task
- **WHEN** the user says "Mañana tengo dentista a las 10"
- **THEN** a pending task about the dentist is saved for tomorrow at 10:00 and the reply confirms it

#### Scenario: Several steps
- **WHEN** the user asks to move a task that the assistant first has to find
- **THEN** the assistant views the agenda and moves the task within the same message

### Requirement: Only what the user asks for
The assistant SHALL be instructed to create, move, complete or delete tasks only when the user asks for it or dictates it. A change that is its own idea is proposed in the reply and not made.

#### Scenario: Idea of the assistant
- **WHEN** the user says that tomorrow is too busy, without asking for a change
- **THEN** the assistant can propose moving a task, but does not move it

### Requirement: Ask instead of guessing
The assistant SHALL be instructed not to invent a day or a time, and not to change anything when several tasks match. When it needs an answer, it SHALL ask a question that the user can answer in the next message without repeating the request.

#### Scenario: Several matches
- **WHEN** there are two tasks about the dentist and the user asks to complete "lo del dentista"
- **THEN** neither changes and the reply asks which one

#### Scenario: Short answer
- **WHEN** the assistant asked at what time the dentist is and the user answers "A las 10"
- **THEN** the existing task is now at 10:00 and there is still only one

### Requirement: Honest about results
The model SHALL receive the real result of each tool call, marked as an error if it failed. The assistant SHALL be instructed to claim an action only when its result confirms it, and to say what it cannot do.

#### Scenario: Failed tool
- **WHEN** a tool call fails
- **THEN** the model receives the failure and not a success

#### Scenario: Deleting
- **WHEN** the model requests a deletion that needs confirmation
- **THEN** it receives that nothing was deleted, and the reply does not claim that the task was deleted

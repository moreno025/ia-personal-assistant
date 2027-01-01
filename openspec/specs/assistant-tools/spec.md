# assistant-tools Specification

## Purpose
Defines how the assistant uses tools to act on the user's data during a message: what it can do, with which limits, and how it stays honest when something fails.

## Requirements

### Requirement: Task tools
The assistant SHALL be able to create a task, view the agenda, view the overdue tasks, move a task, complete a task, skip a task and delete a task, following the rules of `tasks`. Each result SHALL include the identifier, title, date and day of the week, or first and last day of its week, time, duration and status of the affected tasks.

#### Scenario: Dictated task
- **WHEN** the user says "Mañana tengo dentista a las 10"
- **THEN** a pending task about the dentist is saved for tomorrow at 10:00 and the reply confirms it

#### Scenario: Several steps
- **WHEN** the user asks to move a task that the assistant first has to find
- **THEN** the assistant views the agenda and moves the task within the same message

#### Scenario: Overdue tasks
- **WHEN** the user asks "¿Qué tengo atrasado?"
- **THEN** the reply names the overdue tasks and none of them changes

#### Scenario: Skipping
- **WHEN** a task about the gym is overdue and the user says "Lo del gimnasio de ayer al final no lo voy a hacer"
- **THEN** the task is skipped, not deleted or completed

### Requirement: Validated arguments
The system MUST validate the arguments of every tool call before running it. If they are not valid, or the tool does not exist, nothing SHALL change and the model SHALL receive an error that explains what to correct.

#### Scenario: Invalid argument
- **WHEN** the model asks to create a task with the time "25:00"
- **THEN** nothing is saved, the model receives the error and can correct the call

#### Scenario: Unknown tool
- **WHEN** the model asks for a tool that does not exist
- **THEN** nothing changes and the model receives an error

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

### Requirement: Appointments without a time
The assistant SHALL be instructed to save an appointment without a time and to ask for the time in the same reply. It MUST NOT ask for the time of something that can be done at any moment.

#### Scenario: Appointment
- **WHEN** the user says "Mañana tengo dentista"
- **THEN** the task is saved for tomorrow without time and the reply asks at what time it is

#### Scenario: Errand
- **WHEN** the user says "Mañana tengo que comprar pan"
- **THEN** the task is saved for tomorrow without time and the reply does not ask for it

### Requirement: Requests without a day
The assistant SHALL be instructed to save for the current week what the user asks for without a day, and to say so.

#### Scenario: No day
- **WHEN** the user says "Tengo que comprar leche"
- **THEN** the task is saved for the current week and the reply says that it is for this week

### Requirement: Recognize repeated tasks
The assistant MUST NOT create a task for a day or week with pending tasks, including those of the week that contains that day, until the model has received them while answering that message. It SHALL be instructed to compare their meaning and not only their words: to correct the existing task if the user changes it, to say that it already existed if nothing changes, to create it if it is different, and to ask if in doubt.

#### Scenario: Day with tasks not seen yet
- **WHEN** the model asks to create a task on a day with a pending task that it has not received
- **THEN** nothing is saved and the model receives the pending tasks of that day

#### Scenario: Same thing in other words
- **WHEN** there is a pending task "Dentista" for tomorrow without time and the user says "Mañana a las 10 tengo cita para que me miren la muela en el dentista"
- **THEN** there is still one task, now at 10:00

#### Scenario: From the week to a day
- **WHEN** "Comprar leche" is pending for this week and the user says "Mañana compro la leche"
- **THEN** there is still one task, now for tomorrow

#### Scenario: Different task
- **WHEN** the model has received the pending tasks of the day and asks again to create the task
- **THEN** it is saved

#### Scenario: Several new tasks at once
- **WHEN** the user dictates several tasks for an empty day in one message
- **THEN** all of them are saved without comparing them with each other

### Requirement: Honest about results
The model SHALL receive the real result of each tool call, marked as an error if it failed. The assistant SHALL be instructed to claim an action only when its result confirms it, and to say what it cannot do.

#### Scenario: Failed tool
- **WHEN** a tool call fails
- **THEN** the model receives the failure and not a success

#### Scenario: Deleting
- **WHEN** the model requests a deletion that needs confirmation
- **THEN** it receives that nothing was deleted, and the reply does not claim that the task was deleted

### Requirement: Limited tool calls
The system MUST run 10 tool calls per message at most. Each call over the limit SHALL return an error to the model, so that it can tell the user what is left to do.

#### Scenario: Too many calls
- **WHEN** the model asks for 12 tool calls in one message
- **THEN** the first 10 run, the other 2 change nothing and the model is told that the limit was reached

### Requirement: No actions from unfinished responses
The system MUST NOT run the tool calls of a response that the model did not finish, or that was refused.

#### Scenario: Cut-off response
- **WHEN** a response contains a tool call but stopped because of the length limit
- **THEN** the call does not run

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

### Requirement: Change the settings
The assistant SHALL be able to change its settings, following the rules of `assistant-settings`, only when the user asks for a lasting change. It does not need a confirmation. The reply that tells the change SHALL already follow it.

#### Scenario: Lasting change
- **WHEN** the user says "Háblame en inglés a partir de ahora"
- **THEN** the language is saved and the reply is in English

#### Scenario: Casualness
- **WHEN** the user says "Trátame de usted"
- **THEN** the casualness is formal and the other settings do not change

#### Scenario: The user writes in another language
- **WHEN** the language is Spanish and the user writes a message in English without asking for a change
- **THEN** no setting changes

### Requirement: Settings out of reach of the assistant
The assistant SHALL say that it cannot change the language of the interface or the theme, and that they are in the settings panel of the app. It MUST NOT change its own settings instead.

#### Scenario: Language of the app
- **WHEN** the user says "Pon la aplicación en inglés"
- **THEN** no setting changes and the reply says where to do it

### Requirement: Save the reasons of a review
The assistant SHALL be able to save, in the last review, why something was not done, only when the user tells it. Another reason SHALL be added to the previous ones. It MUST be rejected when the last review is older than yesterday, or when the text is blank or has more than 500 characters.

#### Scenario: Reason
- **WHEN** the user answers the review with "No he podido, estaba malo"
- **THEN** the reason is saved in that review and no task changes

#### Scenario: Two messages
- **WHEN** the user gives a reason, and another one in the next message
- **THEN** the review has both

#### Scenario: Old review
- **WHEN** the last review is of three days ago
- **THEN** nothing is saved and the model receives the reason

### Requirement: Change the time of the review by talking
The assistant SHALL change the time of the nightly review when the user asks for it. If the time is not allowed, it SHALL say which ones are, and MUST NOT choose another one on its own.

#### Scenario: Allowed time
- **WHEN** the user says "Haz la revisión a las nueve y media de la noche"
- **THEN** the time is 21:30 and the reply confirms it

#### Scenario: Time not allowed
- **WHEN** the user asks for the review at midnight
- **THEN** the time does not change and the reply says that it goes from 18:00 to 23:00

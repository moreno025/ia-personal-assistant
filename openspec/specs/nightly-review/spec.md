# nightly-review Specification

## Purpose
Defines how each day is closed: when it is reviewed, what is saved about it, what the assistant asks the user and what is done with the answer.

## Requirements

### Requirement: Saved at the chosen time
The system SHALL save the review of the day once the chosen time has passed in the time zone of the user, without the user or any of their devices taking part. When everything works, it SHALL be saved within 20 minutes.

#### Scenario: Chosen time
- **WHEN** the time is 22:30 and it is 22:30 or a few minutes later in the time zone of the user
- **THEN** the review of that day is saved, even if the app is closed

#### Scenario: Before the time
- **WHEN** it is 22:15 and the time is 22:30
- **THEN** nothing is saved

#### Scenario: Daylight saving time
- **WHEN** the clocks have changed since the previous review
- **THEN** the review is still saved at 22:30 of the clock of the user

### Requirement: One review per day
There SHALL be one review per day at most, and it MUST NOT change what was saved in it at that time, except for its reasons.

#### Scenario: Two runs at once
- **WHEN** the clock starts the review twice for the same day
- **THEN** there is one review and one message

#### Scenario: Time changed after the review
- **WHEN** today was already reviewed and the user chooses a later time
- **THEN** there is not another review until the next day

### Requirement: Recovery on the same day
If a review or its message fails, the system SHALL try again later on the same day what is missing. After midnight it MUST NOT create the review or the message of the previous day.

#### Scenario: Database not available
- **WHEN** the database does not respond at 22:30 and responds at 22:45
- **THEN** the review is saved then

#### Scenario: Model not available
- **WHEN** the review is saved and the model does not respond
- **THEN** the review is kept, and the message is written in a later attempt from what was saved

#### Scenario: After midnight
- **WHEN** a run that was due at 23:45 starts at 00:05
- **THEN** nothing is saved for either day

### Requirement: Content of the review
The review SHALL keep three lists, calculated by code: the tasks completed that day, whatever their date is; the pending ones whose last possible day is that day; and the overdue ones. Each task SHALL keep the title and the last day that it had then.

#### Scenario: Overdue task completed today
- **WHEN** a task of last Monday is completed today
- **THEN** it is in the list of completed tasks

#### Scenario: Task of the week
- **WHEN** it is Wednesday and a task for this week is pending
- **THEN** it is not in the review, and on Sunday it is in the list of what was left undone

#### Scenario: Task moved afterwards
- **WHEN** the user moves a task of the review to the next day
- **THEN** the review still says that it was left undone

### Requirement: Message of the review
After saving a review with any task, the assistant SHALL leave one message in the conversation, in the chosen language and tone, with what was done and what was not. If something was not done, it SHALL ask whether to move, skip or delete it and invite the user, without insisting, to tell why. It MUST NOT change any task.

#### Scenario: Something left undone
- **WHEN** the review has three completed tasks, one undone and one overdue
- **THEN** the message names the last two and asks what to do with them

#### Scenario: Everything done
- **WHEN** the review only has completed tasks
- **THEN** the message acknowledges it and does not ask what to do with any task

#### Scenario: Nothing to review
- **WHEN** the three lists are empty
- **THEN** the review is saved, there is no message and the model is not called

#### Scenario: Many tasks
- **WHEN** 25 tasks were not done
- **THEN** the message names 10 at most and says how many more there are

#### Scenario: Practice mode
- **WHEN** the user practices English
- **THEN** the message is in English, suits their level and has no corrections

#### Scenario: Hard day
- **WHEN** the tone is unfiltered and today the user told the assistant that a relative is in hospital
- **THEN** the message is considerate and does not swear

### Requirement: Answering the review
The user SHALL be able to answer in their own words, about one task or several. The assistant SHALL follow the usual rules: it changes only what the user decides, asks for a day that is missing and asks for confirmation before deleting.

#### Scenario: Several decisions
- **WHEN** the user answers "El banco a mañana y el informe bórralo"
- **THEN** the task of the bank is moved to tomorrow, and the assistant asks to confirm the deletion of the report

#### Scenario: Move without a day
- **WHEN** the user answers "Muévelas" without a day
- **THEN** no task changes and the assistant asks for the day

#### Scenario: Answer on the next day
- **WHEN** the user answers the next morning "Lo del banco, hoy"
- **THEN** the task is moved to the day of the answer

#### Scenario: No answer
- **WHEN** the user does not answer
- **THEN** the review is still saved, and the tasks are overdue in the next one

### Requirement: Optional reason
If the user tells why something was not done, it SHALL be saved in the last review. If they do not, the assistant MUST NOT ask again or invent it.

#### Scenario: Reason in the answer
- **WHEN** the user answers "Pásalo a mañana, he salido tardísimo del trabajo"
- **THEN** the task is moved and the review has that reason

#### Scenario: Without a reason
- **WHEN** the user answers "Pásalo a mañana"
- **THEN** the task is moved, the review has no reason and the reply does not ask for it

### Requirement: The message does not confirm anything
A message of the review that arrives between a question of the assistant and the answer of the user SHALL make that confirmation expire.

#### Scenario: Deletion interrupted
- **WHEN** the assistant asks to confirm a deletion, the message of the review arrives and the user answers "Sí, bórralo"
- **THEN** the task is not deleted and the assistant asks again

### Requirement: Private review
The log SHALL say what each run did, and MUST NOT contain tasks, reasons or the message.

#### Scenario: Review with a message
- **WHEN** a run saves a review and its message
- **THEN** the log says so, without any title

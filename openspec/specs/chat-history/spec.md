# chat-history Specification

## Purpose
Defines which messages of the conversation are stored and what the assistant remembers of them, so that the user can answer its questions and continue a topic.

## Requirements

### Requirement: Stored conversation
The system SHALL store each message of the user together with the reply, in a single continuous conversation, with the instant of each one in UTC and the tokens used by the reply. Both SHALL be stored, or neither.

#### Scenario: Answered message
- **WHEN** a message is answered
- **THEN** the message and its reply are stored in that order

#### Scenario: Failed message
- **WHEN** a message ends in an error
- **THEN** neither the message nor any part of a reply is stored

### Requirement: Recent messages
The model SHALL receive the last 20 stored messages, from oldest to newest, before the new one. It MUST NOT receive older ones, the tool calls and results of previous messages, or a reply whose question is not among those 20.

#### Scenario: Answer to a question
- **WHEN** the assistant asks at what time the dentist is and the user answers "A las 10"
- **THEN** the model receives the question and can set the time of that task

#### Scenario: Long conversation
- **WHEN** there are 30 stored messages and a new one arrives
- **THEN** the model receives the last 20 and the new one

#### Scenario: Reply without its question
- **WHEN** the oldest of the last 20 messages is a reply, because there is a review among them
- **THEN** the model receives the other 19 and the new one

#### Scenario: First message
- **WHEN** there are no stored messages
- **THEN** the model receives only the new one

### Requirement: Dated messages
Each previous message of the user SHALL reach the model with the day of the week, date and time at which it was sent, in the time zone of the user.

#### Scenario: Relative date from another day
- **WHEN** the user wrote "Mañana tengo dentista" on Monday and sends another message on Tuesday
- **THEN** the model can tell that the previous message was sent on Monday

### Requirement: Tasks prevail over memory
The assistant SHALL be instructed to look up the tasks with its tools and not to trust what previous messages say about them, because they may have changed.

#### Scenario: Task changed later
- **WHEN** a previous reply says that the dentist is at 10:00, the task is now at 12:00 and the user asks at what time it is
- **THEN** the assistant views the agenda and answers 12:00

### Requirement: Reading the conversation
The API SHALL respond to `GET /messages`, from the authorized user, with the last 50 stored messages from oldest to newest. Each one SHALL have its role, its text, the instant at which it was saved, whether it asks to confirm a deletion, the plan that it proposes, if any, and whether it is the message of a review. It MUST NOT include tokens or identifiers of tasks.

#### Scenario: Conversation with messages
- **WHEN** there are 60 stored messages and the user requests them
- **THEN** the response has status 200 and the 50 most recent ones, from oldest to newest

#### Scenario: Nothing stored yet
- **WHEN** there are no stored messages
- **THEN** the response has status 200 and an empty list

#### Scenario: Reply with a plan
- **WHEN** a stored reply proposed a plan
- **THEN** the message has that plan, as it was shown, even if its tasks have changed since then

#### Scenario: Review
- **WHEN** the last message is the one of a review
- **THEN** it is the only one marked as a review among the replies around it

#### Scenario: Without a session
- **WHEN** a client requests the messages without a token
- **THEN** the response has status 401

#### Scenario: Database stopped
- **WHEN** the messages are requested and the database is not running
- **THEN** the response has status 503 with a generic error

### Requirement: Messages without a question
The message of a nightly review SHALL be stored in the same conversation without a message of the user, with its instant, its tokens and the day that it reviews. There SHALL be one per day at most.

#### Scenario: Review in the conversation
- **WHEN** the message of a review is stored after a conversation
- **THEN** it is the last message, and the previous ones do not change

#### Scenario: Stored twice
- **WHEN** the message of the same day is stored again
- **THEN** only the first one is kept

### Requirement: The model knows what it wrote on its own
The model SHALL receive the message of a review as its own, with the day and time at which it was written, and MUST be able to tell that the user had not written before it.

#### Scenario: Answer on the next day
- **WHEN** the review was written on Thursday and the user answers on Friday "Lo del banco, hoy"
- **THEN** the model receives the review, dated on Thursday, before the answer

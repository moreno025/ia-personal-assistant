# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

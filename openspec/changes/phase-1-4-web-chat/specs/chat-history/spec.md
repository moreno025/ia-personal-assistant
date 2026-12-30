# Spec Delta

## ADDED Requirements

### Requirement: Reading the conversation
The API SHALL respond to `GET /messages`, from the authorized user, with the last 50 stored messages from oldest to newest. Each one SHALL have its role, its text, the instant at which it was saved and whether it asks to confirm a deletion. It MUST NOT include tokens or identifiers of tasks.

#### Scenario: Conversation with messages
- **WHEN** there are 60 stored messages and the user requests them
- **THEN** the response has status 200 and the 50 most recent ones, from oldest to newest

#### Scenario: Nothing stored yet
- **WHEN** there are no stored messages
- **THEN** the response has status 200 and an empty list

#### Scenario: Without a session
- **WHEN** a client requests the messages without a token
- **THEN** the response has status 401

#### Scenario: Database stopped
- **WHEN** the messages are requested and the database is not running
- **THEN** the response has status 503 with a generic error

# Spec Delta

## MODIFIED Requirements

### Requirement: Behavior of the assistant
The model SHALL receive instructions to follow the settings of the assistant (see `assistant-settings`), to be brief, to be honest, and to claim that it has done something only when a tool confirms it. They SHALL include the current date, day of the week, time and time zone, and the dates of the following 14 days with their day of the week.

#### Scenario: Instructions in every request
- **WHEN** a client sends any valid message
- **THEN** the model receives those instructions separately from the message of the user

#### Scenario: Another day
- **WHEN** a message is sent after midnight in the configured time zone, without restarting the API
- **THEN** the model receives the new date

#### Scenario: Settings changed
- **WHEN** the user changes the casualness in the web app and sends a message
- **THEN** the model receives the new casualness, without restarting the API

#### Scenario: Settings not available
- **WHEN** the settings cannot be read
- **THEN** the stream ends with an `error` event with the code `unavailable` and the model is not called

### Requirement: Failure after a change
When a message ends in an `error` event after a tool has changed a task or a setting, or may have changed it, the change SHALL be kept and the event SHALL say so with `changes_saved` set to true. Otherwise it SHALL be false.

#### Scenario: Provider fails after saving
- **WHEN** a task is created and the next request to the model fails
- **THEN** the event has `changes_saved` set to true and the task still exists

#### Scenario: Reply that cannot be stored
- **WHEN** a task is created, the model finishes its reply and storing the messages fails
- **THEN** the event has `changes_saved` set to true

#### Scenario: Unknown result
- **WHEN** the database does not answer in time to a change of a task
- **THEN** the event has `changes_saved` set to true

#### Scenario: Provider fails after only reading
- **WHEN** the agenda is viewed and the next request to the model fails
- **THEN** the event has `changes_saved` set to false

#### Scenario: Provider fails after changing a setting
- **WHEN** the language is changed and the next request to the model fails
- **THEN** the event has `changes_saved` set to true and the new language is kept

### Requirement: Reuse of repeated text
The API SHALL ask the provider to cache the text that is repeated between requests: the tools, the fixed instructions and, while one message is answered, the conversation. The current date and time and the settings of the assistant MUST NOT prevent reusing the tools and the fixed instructions.

#### Scenario: Two messages in a few minutes
- **WHEN** two messages are sent two minutes apart
- **THEN** the second one reads the tools and the fixed instructions from the cache

#### Scenario: Settings changed between two messages
- **WHEN** the language changes between two messages sent two minutes apart
- **THEN** the second one still reads the tools and the fixed instructions from the cache

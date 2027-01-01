# Spec Delta

## MODIFIED Requirements

### Requirement: Private logs
The log MUST NOT contain the message of the user, the reply of the model, the previous messages, the content of the tasks or the memories, the arguments or results of the tools, the identifier of the user, or the keys of the providers. It SHALL contain the name of each tool used and whether it worked.

#### Scenario: Successful conversation
- **WHEN** a message is answered
- **THEN** neither the message nor the reply appears in the log

#### Scenario: Tool used
- **WHEN** the assistant creates a task
- **THEN** the log contains `create_task` and that it worked, but not the title or the date

#### Scenario: Rejected data
- **WHEN** the database rejects a task and its error repeats the content of the row
- **THEN** the log contains the code of the error, but not that content

#### Scenario: Rejected key
- **WHEN** the provider rejects the key
- **THEN** the key does not appear in the log or in the response

#### Scenario: Something remembered
- **WHEN** the assistant saves a memory, or the user corrects or deletes one in the panel
- **THEN** the log contains neither its text nor its identifier

### Requirement: Failure after a change
When a message ends in an `error` event after a tool has changed a task, a setting or a memory, or may have changed it, the change SHALL be kept and the event SHALL say so with `changes_saved` set to true. Otherwise it SHALL be false.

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

#### Scenario: Provider fails after remembering
- **WHEN** a memory is saved and the next request to the model fails
- **THEN** the event has `changes_saved` set to true and the memory is kept

### Requirement: Data unavailable
The stream SHALL end with an `error` event with the code `unavailable` when the database cannot be reached, takes too long or rejects a request. The event MUST NOT reveal the cause, which is written to the log. If the previous messages or the memories cannot be read, the model MUST NOT be called.

#### Scenario: Database stopped
- **WHEN** a client sends a valid message and the database is not running
- **THEN** the stream ends with an `error` event with the code `unavailable` and the model is not called

#### Scenario: Failure while using a tool
- **WHEN** the database stops responding while a tool runs
- **THEN** the stream ends with an `error` event with the code `unavailable` and there are no more requests to the model

#### Scenario: Memories not available
- **WHEN** the previous messages can be read and the memories cannot
- **THEN** the stream ends with the same event and the model is not called

### Requirement: Reuse of repeated text
The API SHALL ask the provider to cache the text that is repeated between requests: the tools, the fixed instructions, the memories and, while one message is answered, the conversation. The current date and time and the settings of the assistant MUST NOT prevent reusing the tools, the fixed instructions and the memories, and a change of the memories MUST NOT prevent reusing the other two.

#### Scenario: Two messages in a few minutes
- **WHEN** two messages are sent two minutes apart
- **THEN** the second one reads the tools and the fixed instructions from the cache

#### Scenario: Settings changed between two messages
- **WHEN** the language changes between two messages sent two minutes apart
- **THEN** the second one still reads the tools and the fixed instructions from the cache

#### Scenario: Same memories
- **WHEN** two messages are sent two minutes apart and no memory changes
- **THEN** the second one also reads the memories from the cache

#### Scenario: Memory changed between two messages
- **WHEN** a memory is saved between two messages sent two minutes apart
- **THEN** the second one still reads the tools and the fixed instructions from the cache

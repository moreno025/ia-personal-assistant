# Spec Delta

## ADDED Requirements

### Requirement: Data unavailable
The API SHALL respond with status 503 when the database cannot be reached, takes too long or rejects a request. The response MUST NOT reveal the cause, which is written to the log. If the previous messages cannot be read, the model MUST NOT be called.

#### Scenario: Database stopped
- **WHEN** a client sends a valid message and the database is not running
- **THEN** the response has status 503 with a generic error and the model is not called

#### Scenario: Failure while using a tool
- **WHEN** the database stops responding while a tool runs
- **THEN** the response has status 503 and there are no more requests to the model

### Requirement: Reuse of repeated text
The API SHALL ask the provider to cache the text that is repeated between requests: the tools, the fixed instructions and, while one message is answered, the conversation. The current date and time MUST NOT prevent reusing the tools and the fixed instructions.

#### Scenario: Two messages in a few minutes
- **WHEN** two messages are sent two minutes apart
- **THEN** the second one reads the tools and the fixed instructions from the cache

## MODIFIED Requirements

### Requirement: Token usage in the log
The API SHALL write to the log the input and output tokens of every response received from the model, including those that end in a 502 error. The input tokens SHALL be the total, and the log SHALL also tell how many of them were read from the cache and how many were written to it.

#### Scenario: Successful reply
- **WHEN** the model replies using 50 input tokens and 20 output tokens
- **THEN** the log contains both numbers

#### Scenario: Reply that uses the cache
- **WHEN** the model reads 2000 input tokens from the cache and processes 500 new ones
- **THEN** the log contains 2500 input tokens, 2000 of them read from the cache

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the log contains the tokens used

### Requirement: Private logs
The log MUST NOT contain the message of the user, the reply of the model, the previous messages, the content of the tasks, the arguments or results of the tools, the identifier of the user, or the keys of the providers. It SHALL contain the name of each tool used and whether it worked.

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

### Requirement: Failure after a change
When a message ends in a 502 or 503 error after a tool has changed a task, or may have changed it, the change SHALL be kept and the error SHALL say that changes were saved and must be checked before trying again.

#### Scenario: Provider fails after saving
- **WHEN** a task is created and the next request to the model fails
- **THEN** the response has status 503, says that changes were saved and the task still exists

#### Scenario: Reply that cannot be stored
- **WHEN** a task is created, the model finishes its reply and storing the messages fails
- **THEN** the response has status 503 and says that changes were saved

#### Scenario: Unknown result
- **WHEN** the database does not answer in time to a change of a task
- **THEN** the response has status 503 and says that the tasks must be checked

#### Scenario: Provider fails after only reading
- **WHEN** the agenda is viewed and the next request to the model fails
- **THEN** the response has status 503 with the usual generic error

## REMOVED Requirements

### Requirement: Independent messages
**Reason**: The assistant now remembers the recent messages.
**Migration**: See "Recent messages" in `chat-history`, which defines what the model receives.

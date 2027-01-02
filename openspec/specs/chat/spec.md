# chat Specification

## Purpose
Lets the user send a message to the assistant and receive a reply written by an AI model, with predictable errors, costs under control and no conversation content in the logs.

## Requirements

### Requirement: Reply to a message
The API SHALL accept `POST /chat` from the authorized user, with the JSON body `{"message": "<text>"}`. Once the message is accepted, it SHALL respond with status 200 and a stream with one JSON event per line, sent as soon as each one exists, that ends with exactly one `done` or `error` event. `done` SHALL contain in `reply` the complete final text written by the model, after using the tools it needs.

#### Scenario: The model replies
- **WHEN** the authorized user sends `{"message": "Hola"}` and the model replies "Hola, ¿qué tal?"
- **THEN** the response has status 200, its `text` events joined are "Hola, ¿qué tal?" and the last event is `done` with that `reply`

#### Scenario: The model uses a tool
- **WHEN** the model writes "Voy a guardarlo" with a tool call and, after its result, "Guardado"
- **THEN** a `discard` event arrives between both texts and `done` contains only "Guardado"

#### Scenario: Interactive documentation
- **WHEN** `APP_ENV` is `development` and the user enters a valid token in `/docs` and sends a message to `POST /chat`
- **THEN** the page shows the events of the reply

### Requirement: Valid messages only
The API MUST reject with status 422, without calling the model, a message that is missing, that is empty after removing the spaces around it, or that then has more than 4000 characters.

#### Scenario: Blank message
- **WHEN** a client sends a message that only contains spaces
- **THEN** the response has status 422 and the model is not called

#### Scenario: Longest message allowed
- **WHEN** a client sends a message of 4000 characters
- **THEN** the message is sent to the model

#### Scenario: Message too long
- **WHEN** a client sends a message of 4001 characters
- **THEN** the response has status 422 and the model is not called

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

### Requirement: Model unavailable
The stream SHALL end with an `error` event with the code `unavailable` when the provider cannot be reached, takes too long or rejects the request, including a wrong key or a spending limit that has been reached. The event MUST NOT reveal the cause, which is written to the log.

#### Scenario: Provider out of reach
- **WHEN** a client sends a valid message and the provider does not respond
- **THEN** the stream ends with an `error` event with the code `unavailable`, without the cause

#### Scenario: Spending limit reached
- **WHEN** the provider rejects the request because the spending limit has been reached
- **THEN** the stream ends with the same event, and the log contains the reason given by the provider

### Requirement: No partial replies
The stream SHALL end with an `error` event with the code `incomplete` when the model refuses to reply, stops before finishing for any reason, finishes without text or reaches the limit of requests per message. It MUST NOT present that result as a finished reply, although part of its text may have been sent already.

#### Scenario: Refusal
- **WHEN** the model refuses to reply
- **THEN** the last event is `error` with the code `incomplete` and there is no `done`

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the text already sent is followed by an `error` event with the code `incomplete`, and there is no `done`

### Requirement: Limited cost per message
Each message SHALL cause 6 requests to the model at most. Every request MUST set a maximum number of output tokens, and a request that fails before any text arrives SHALL be retried once at most. One that fails later MUST NOT be retried.

#### Scenario: Provider keeps failing
- **WHEN** the provider fails with a temporary error on every attempt
- **THEN** the API makes two attempts in total and ends with an `error` event with the code `unavailable`

#### Scenario: The model never finishes
- **WHEN** the model keeps asking for tools in the sixth request
- **THEN** those tools do not run, there is no seventh request and the stream ends with an `error` event with the code `incomplete`

#### Scenario: Failure in the middle of the text
- **WHEN** the connection with the provider is lost after part of the text has arrived
- **THEN** there is no other attempt and the stream ends with an `error` event with the code `unavailable`

### Requirement: Token usage in the log
The API SHALL write to the log the input and output tokens of every response received from the model, including those that are not finished. The input tokens SHALL be the total, and the log SHALL also tell how many of them were read from the cache and how many were written to it.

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
The API SHALL ask the provider to cache the text that is repeated between requests: the tools, the fixed instructions and, while one message is answered, the conversation. The current date and time and the settings of the assistant MUST NOT prevent reusing the tools and the fixed instructions.

#### Scenario: Two messages in a few minutes
- **WHEN** two messages are sent two minutes apart
- **THEN** the second one reads the tools and the fixed instructions from the cache

#### Scenario: Settings changed between two messages
- **WHEN** the language changes between two messages sent two minutes apart
- **THEN** the second one still reads the tools and the fixed instructions from the cache

### Requirement: Text while it is written
The API SHALL send the text of the model in `text` events as it arrives, without waiting for the end. When the model asks for tools after writing, a `discard` event SHALL tell that the text sent so far is not part of the reply.

#### Scenario: Long reply
- **WHEN** the model needs ten seconds to write a reply
- **THEN** the first `text` event arrives before the model has finished

#### Scenario: Tools without previous text
- **WHEN** the model asks for a tool without writing anything
- **THEN** there is no `discard` event

### Requirement: Rejected before starting
A message without a valid session, from another user or that is not valid SHALL receive its error status and an ordinary JSON body, never a stream.

#### Scenario: Expired session
- **WHEN** a client sends a message with an expired token
- **THEN** the response has status 401 and no events

### Requirement: Started messages are finished
Once a message is accepted, the API SHALL process it until its end and store it with its reply, even if the client disconnects.

#### Scenario: The phone is locked
- **WHEN** the client disconnects while the model is writing
- **THEN** the message and the complete reply are stored

### Requirement: Pending deletion in the reply
`done` SHALL tell in `awaits_deletion` whether the reply asks to confirm a deletion, and in `created_at` the instant with which the reply was stored.

#### Scenario: Deletion requested
- **WHEN** the user asks to delete the dentist and the assistant asks for confirmation
- **THEN** `done` has `awaits_deletion` set to true and the task still exists

#### Scenario: Ordinary reply
- **WHEN** the reply does not ask to delete anything
- **THEN** `done` has `awaits_deletion` set to false

### Requirement: Proposed plan in the reply
`done` SHALL contain in `plan` the plan that the reply proposes, or null. A plan SHALL have its day, its hours and, in order, each task with its title, time and duration, whether it already had that time and whether the duration is proposed. It MUST NOT include identifiers of tasks.

#### Scenario: Plan proposed
- **WHEN** the user asks to organize tomorrow, where the dentist is at 10:00, and the assistant proposes the gym at 18:00
- **THEN** `done` has a plan with both tasks, and only the dentist is marked as already having that time

#### Scenario: Several attempts
- **WHEN** the first plan is rejected by its rules and the second one is accepted while answering the same message
- **THEN** `done` has only the second one

#### Scenario: Ordinary reply
- **WHEN** the reply does not propose a plan
- **THEN** `plan` is null

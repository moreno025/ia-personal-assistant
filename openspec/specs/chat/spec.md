# chat Specification

## Purpose
Lets the user send a message to the assistant and receive a reply written by an AI model, with predictable errors, costs under control and no conversation content in the logs.

## Requirements

### Requirement: Reply to a message
The API SHALL accept `POST /chat` from the authorized user, with the JSON body `{"message": "<text>"}` and respond with status 200 and the body `{"reply": "<text>"}`, where `reply` is the complete final text written by the model, after using the tools it needs.

#### Scenario: The model replies
- **WHEN** the authorized user sends `{"message": "Hola"}` and the model replies "Hola, ¿qué tal?"
- **THEN** the response has status 200 and the body `{"reply": "Hola, ¿qué tal?"}`

#### Scenario: The model uses a tool
- **WHEN** the model writes "Voy a guardarlo" with a tool call and, after its result, "Guardado"
- **THEN** the body is `{"reply": "Guardado"}`

#### Scenario: Interactive documentation
- **WHEN** `APP_ENV` is `development` and the user enters a valid token in `/docs` and sends a message to `POST /chat`
- **THEN** the page shows the reply of the model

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
The model SHALL receive instructions to reply in Spanish unless the user asks for another language, to be brief, to be honest, and to claim that it has done something only when a tool confirms it. They SHALL include the current date, day of the week, time and time zone, and the dates of the following 14 days with their day of the week.

#### Scenario: Instructions in every request
- **WHEN** a client sends any valid message
- **THEN** the model receives those instructions separately from the message of the user

#### Scenario: Another day
- **WHEN** a message is sent after midnight in the configured time zone, without restarting the API
- **THEN** the model receives the new date

### Requirement: Model unavailable
The API SHALL respond with status 503 when the provider cannot be reached, takes too long or rejects the request, including a wrong key or a spending limit that has been reached. The response MUST NOT reveal the cause, which is written to the log.

#### Scenario: Provider out of reach
- **WHEN** a client sends a valid message and the provider does not respond
- **THEN** the response has status 503 and a generic error

#### Scenario: Spending limit reached
- **WHEN** the provider rejects the request because the spending limit has been reached
- **THEN** the response has status 503 with the same generic error, and the log contains the reason given by the provider

### Requirement: No partial replies
The API SHALL respond with status 502 when the model refuses to reply, stops before finishing for any reason, finishes without text or reaches the limit of requests per message. It MUST NOT present that result as a reply.

#### Scenario: Refusal
- **WHEN** the model refuses to reply
- **THEN** the response has status 502 and does not contain a `reply`

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the response has status 502 and does not contain the unfinished text

### Requirement: Limited cost per message
Each message SHALL cause 6 requests to the model at most. Every request MUST set a maximum number of output tokens, and a failed request SHALL be retried once at most.

#### Scenario: Provider keeps failing
- **WHEN** the provider fails with a temporary error on every attempt
- **THEN** the API makes two attempts in total and responds with status 503

#### Scenario: The model never finishes
- **WHEN** the model keeps asking for tools in the sixth request
- **THEN** those tools do not run, there is no seventh request and the response has status 502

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

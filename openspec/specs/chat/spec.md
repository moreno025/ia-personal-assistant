# chat Specification

## Purpose
Lets the user send a message to the assistant and receive a reply written by an AI model, with predictable errors, costs under control and no conversation content in the logs.

## Requirements

### Requirement: Reply to a message
The API SHALL accept `POST /chat` with the JSON body `{"message": "<text>"}` and respond with status 200 and the body `{"reply": "<text>"}`, where `reply` is the complete final text written by the model, after using the tools it needs.

#### Scenario: The model replies
- **WHEN** a client sends `{"message": "Hola"}` and the model replies "Hola, ¿qué tal?"
- **THEN** the response has status 200 and the body `{"reply": "Hola, ¿qué tal?"}`

#### Scenario: The model uses a tool
- **WHEN** the model writes "Voy a guardarlo" with a tool call and, after its result, "Guardado"
- **THEN** the body is `{"reply": "Guardado"}`

#### Scenario: Interactive documentation
- **WHEN** `APP_ENV` is `development` and the user sends a message to `POST /chat` from `/docs`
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

### Requirement: Independent messages
Each message SHALL be answered on its own: the model receives only the instructions of the assistant, the available tools, that message and the tool calls and results that it causes.

#### Scenario: Second message
- **WHEN** a client sends a second message after receiving a reply
- **THEN** the model receives the second message without the first one, its reply or its tool results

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
The API SHALL write to the log the input and output tokens of every response received from the model, including those that end in a 502 error.

#### Scenario: Successful reply
- **WHEN** the model replies using 50 input tokens and 20 output tokens
- **THEN** the log contains both numbers

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the log contains the tokens used

### Requirement: Private logs
The log MUST NOT contain the message of the user, the reply of the model, the content of the tasks, the arguments or results of the tools, or the key of the provider. It SHALL contain the name of each tool used and whether it worked.

#### Scenario: Successful conversation
- **WHEN** a message is answered
- **THEN** neither the message nor the reply appears in the log

#### Scenario: Tool used
- **WHEN** the assistant creates a task
- **THEN** the log contains `create_task` and that it worked, but not the title or the date

#### Scenario: Rejected key
- **WHEN** the provider rejects the key
- **THEN** the key does not appear in the log or in the response

### Requirement: Failure after a change
When a message ends in a 502 or 503 error after a tool has changed a task, the change SHALL be kept and the error SHALL say that changes were saved and must be checked before trying again.

#### Scenario: Provider fails after saving
- **WHEN** a task is created and the next request to the model fails
- **THEN** the response has status 503, says that changes were saved and the task still exists

#### Scenario: Provider fails after only reading
- **WHEN** the agenda is viewed and the next request to the model fails
- **THEN** the response has status 503 with the usual generic error

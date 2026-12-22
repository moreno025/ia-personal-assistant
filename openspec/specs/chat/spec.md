# chat Specification

## Purpose
Lets the user send a message to the assistant and receive a reply written by an AI model, with predictable errors, costs under control and no conversation content in the logs.

## Requirements

### Requirement: Reply to a message
The API SHALL accept `POST /chat` with the JSON body `{"message": "<text>"}` and respond with status 200 and the body `{"reply": "<text>"}`, where `reply` is the complete text written by the model.

#### Scenario: The model replies
- **WHEN** a client sends `{"message": "Hola"}` and the model replies "Hola, ¿qué tal?"
- **THEN** the response has status 200 and the body `{"reply": "Hola, ¿qué tal?"}`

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
Each message SHALL be answered on its own: the model receives only the instructions of the assistant and that message.

#### Scenario: Second message
- **WHEN** a client sends a second message after receiving a reply
- **THEN** the model receives the second message without the first one or its reply

### Requirement: Behavior of the assistant
The model SHALL receive instructions to reply in Spanish unless the user asks for another language, to be brief, to be honest, and not to claim that it has saved, scheduled or done something, because it has no tools yet.

#### Scenario: Instructions in every request
- **WHEN** a client sends any valid message
- **THEN** the model receives those instructions separately from the message of the user

### Requirement: Model unavailable
The API SHALL respond with status 503 when the provider cannot be reached, takes too long or rejects the request, including a wrong key or a spending limit that has been reached. The response MUST NOT reveal the cause, which is written to the log.

#### Scenario: Provider out of reach
- **WHEN** a client sends a valid message and the provider does not respond
- **THEN** the response has status 503 and a generic error

#### Scenario: Spending limit reached
- **WHEN** the provider rejects the request because the spending limit has been reached
- **THEN** the response has status 503 with the same generic error, and the log contains the reason given by the provider

### Requirement: No partial replies
The API SHALL respond with status 502 when the model refuses to reply, reaches the length limit before finishing or returns no text. It MUST NOT present that result as a reply.

#### Scenario: Refusal
- **WHEN** the model refuses to reply
- **THEN** the response has status 502 and does not contain a `reply`

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the response has status 502 and does not contain the unfinished text

### Requirement: Limited cost per message
Every request to the model MUST set a maximum number of output tokens, and a failed request SHALL be retried once at most.

#### Scenario: Provider keeps failing
- **WHEN** the provider fails with a temporary error on every attempt
- **THEN** the API makes two attempts in total and responds with status 503

### Requirement: Token usage in the log
The API SHALL write to the log the input and output tokens of every response received from the model, including those that end in a 502 error.

#### Scenario: Successful reply
- **WHEN** the model replies using 50 input tokens and 20 output tokens
- **THEN** the log contains both numbers

#### Scenario: Unfinished reply
- **WHEN** the model reaches the length limit before finishing
- **THEN** the log contains the tokens used

### Requirement: Private logs
The log MUST NOT contain the message of the user, the reply of the model or the key of the provider.

#### Scenario: Successful conversation
- **WHEN** a message is answered
- **THEN** neither the message nor the reply appears in the log

#### Scenario: Rejected key
- **WHEN** the provider rejects the key
- **THEN** the key does not appear in the log or in the response

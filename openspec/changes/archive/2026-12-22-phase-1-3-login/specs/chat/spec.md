# Spec Delta

## MODIFIED Requirements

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

# api-health Specification

## Purpose
Lets a person or a service find out whether the API is running, without depending on data, external services or a session.

## Requirements

### Requirement: Health endpoint
The API SHALL respond to `GET /health` with status 200 and the JSON body `{"status": "ok"}` while it is running.

#### Scenario: The API is running
- **WHEN** a client sends `GET /health`
- **THEN** the response has status 200 and the body `{"status": "ok"}`

### Requirement: Health response reveals nothing else
The health response MUST NOT include configuration values, versions or personal data.

#### Scenario: Only the status is returned
- **WHEN** a client sends `GET /health`
- **THEN** `status` is the only field in the body

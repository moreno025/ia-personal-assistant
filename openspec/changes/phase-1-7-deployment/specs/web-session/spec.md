# Spec Delta

## MODIFIED Requirements

### Requirement: Safe configuration
The web app MUST NOT start if a variable is missing or not valid, and the error SHALL name it without its value. If the hosting provides the address of the API, it is checked while the app runs: without it, the app SHALL answer that it is not available and the log SHALL name it. That address MUST use HTTPS, except in the local machine or the private connection of the hosting. The secret key of the database MUST NOT be used by the web app.

#### Scenario: Missing variable
- **WHEN** the web app starts outside the hosting without the address of the API
- **THEN** it does not start and the error names that variable

#### Scenario: Secret key by mistake
- **WHEN** the variable of the public key contains a secret key
- **THEN** it does not start, and the error does not show the key

#### Scenario: Building in the hosting
- **WHEN** the web app is built in the hosting without the address of the API
- **THEN** the build finishes

#### Scenario: Private connection missing
- **WHEN** the published web app runs without the address of the API and the user sends a message
- **THEN** the chat says that the assistant is not available, and the log names the variable

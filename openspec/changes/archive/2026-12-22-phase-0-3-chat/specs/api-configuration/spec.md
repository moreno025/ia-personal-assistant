# Spec Delta

## ADDED Requirements

### Requirement: Model configuration
The API SHALL require `ANTHROPIC_API_KEY`, the key of the model provider, and `CHAT_MODEL`, the identifier of the model that replies. It MUST NOT start if either is missing or empty.

#### Scenario: Missing key
- **WHEN** the API starts and `ANTHROPIC_API_KEY` is missing or empty
- **THEN** startup fails with an error that names `anthropic_api_key`

#### Scenario: Missing model
- **WHEN** the API starts and `CHAT_MODEL` is missing or empty
- **THEN** startup fails with an error that names `chat_model`

#### Scenario: Changing the model
- **WHEN** `CHAT_MODEL` changes to another model of the same provider and the API restarts
- **THEN** the next messages are answered by that model, without code changes

### Requirement: The key only goes to its provider
The API MUST send the key only to the official address of the provider, even if the environment contains variables of the provider's tools that point to another one.

#### Scenario: Another address in the environment
- **WHEN** the environment defines `ANTHROPIC_BASE_URL` with another address and a message is sent
- **THEN** the request goes to the official address

## MODIFIED Requirements

### Requirement: Documented variables without secrets
The repository SHALL contain `api/.env.example` with every variable the API uses and no secrets: variables that hold a secret are empty. Git MUST ignore `api/.env`.

#### Scenario: Preparing a new machine
- **WHEN** a developer copies `api/.env.example` to `api/.env` and fills in the empty variables
- **THEN** the API starts in `development`

#### Scenario: Secrets not filled in
- **WHEN** a developer copies `api/.env.example` to `api/.env` without changing it
- **THEN** startup fails with an error that names the empty variables

#### Scenario: Local file stays out of Git
- **WHEN** `api/.env` exists
- **THEN** Git does not list it as a file to add

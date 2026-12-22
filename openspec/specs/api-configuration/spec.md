# api-configuration Specification

## Purpose
Defines how the API receives its configuration from the environment, how it reacts when that configuration is wrong, and how secrets stay out of the repository and the logs.

## Requirements

### Requirement: Configuration comes from the environment
The API SHALL read its configuration from environment variables and, if it exists, from the file `api/.env`. An environment variable SHALL take precedence over the same variable in the file.

#### Scenario: Value from the file
- **WHEN** `APP_ENV` is only defined in `api/.env`
- **THEN** the API uses that value, whatever folder it is started from

#### Scenario: Value in both places
- **WHEN** `APP_ENV` is defined in the environment and in `api/.env` with different values
- **THEN** the API uses the value from the environment

### Requirement: Invalid configuration prevents startup
The API MUST NOT start if a required variable is missing or has a value that is not allowed. The error SHALL name the variable. `APP_ENV` is required and only accepts `development` or `production`.

#### Scenario: Missing variable
- **WHEN** the API starts and `APP_ENV` is not defined anywhere
- **THEN** startup fails with an error that names `app_env`

#### Scenario: Value not allowed
- **WHEN** the API starts with `APP_ENV=test`
- **THEN** startup fails with an error that names `app_env` and lists the allowed values

### Requirement: Configuration errors do not reveal values
Configuration errors MUST NOT include the values that were received, because some of them can be secrets.

#### Scenario: Rejected value
- **WHEN** startup fails because a variable has a value that is not allowed
- **THEN** the error does not contain that value

### Requirement: Documented variables without secrets
The repository SHALL contain `api/.env.example` with every variable the API uses and no secrets. Git MUST ignore `api/.env`.

#### Scenario: Preparing a new machine
- **WHEN** a developer copies `api/.env.example` to `api/.env` without changing it
- **THEN** the API starts in `development`

#### Scenario: Local file stays out of Git
- **WHEN** `api/.env` exists
- **THEN** Git does not list it as a file to add

### Requirement: Interactive documentation only in development
The API SHALL serve its interactive documentation and its OpenAPI schema when `APP_ENV` is `development`, and MUST respond 404 to both when it is `production`.

#### Scenario: Development
- **WHEN** `APP_ENV` is `development` and a client requests `/docs`
- **THEN** the response has status 200

#### Scenario: Production
- **WHEN** `APP_ENV` is `production` and a client requests `/docs`, `/redoc` or `/openapi.json`
- **THEN** each response has status 404

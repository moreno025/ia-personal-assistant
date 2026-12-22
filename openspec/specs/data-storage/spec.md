# data-storage Specification

## Purpose
Defines where the data of the user is stored, who can read or change it, and how its structure evolves without losing it.

## Requirements

### Requirement: Data survives a restart
Tasks and messages SHALL be stored in a database outside the API, so that they do not depend on the API being running.

#### Scenario: Restart
- **WHEN** a task is created, the API restarts and the user asks for the agenda of that day
- **THEN** the task appears and the previous messages are still remembered

### Requirement: Every row has an owner
Every stored row SHALL belong to an existing user. The API MUST only read, change or delete rows of the configured user, even though its key can access all of them.

#### Scenario: Data of another user
- **WHEN** the database contains tasks and messages of another user
- **THEN** the API does not return them, and it cannot change or delete them even with their identifier

### Requirement: No public access to the data
Every table SHALL have row level security enabled and MUST NOT grant any access to the public roles, with or without a session. If a table granted access in the future, a user with a session SHALL reach only their own rows.

#### Scenario: Public key
- **WHEN** someone requests a table with the public key of the project, with or without the session of a user
- **THEN** the request is rejected

#### Scenario: Access granted by mistake
- **WHEN** a table grants access to users with a session
- **THEN** each one can only read, create, change and delete rows of their own

### Requirement: Structure changes only with migrations
The structure of the database SHALL be defined only by the migrations in the repository. Applying all of them to an empty database MUST produce the complete structure.

#### Scenario: New database
- **WHEN** the migrations are applied to an empty database
- **THEN** the API works with it without manual changes

#### Scenario: Local and hosted
- **WHEN** a migration has been checked in the local database and applied to the hosted one
- **THEN** both have the same migrations

### Requirement: Tests never use the hosted database
The tests of the database MUST run only against the local one, whatever the configuration of the API is, and SHALL use invented data.

#### Scenario: API configured with the hosted database
- **WHEN** `api/.env` points to the hosted database and the tests of the database run
- **THEN** they use the local one and the hosted one receives no request

#### Scenario: Local database stopped
- **WHEN** the tests of the database are requested and the local one is not running
- **THEN** the command fails and says so, instead of skipping them

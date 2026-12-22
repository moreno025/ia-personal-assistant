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

### Requirement: A session does not open the database
A session SHALL only be useful through the API. A real access token, even that of the authorized user, MUST NOT read or change any table when it is sent directly to the data service of Supabase.

#### Scenario: Going around the API
- **WHEN** the authorized user signs in and requests or changes `tasks` or `messages` directly in Supabase, with their token and the public key
- **THEN** every request is rejected and no data changes

### Requirement: Invented credentials stay local
The password of the invented user is public, so that user MUST exist only in the local database. The hosted project SHALL contain only the account of the authorized user, and sign-up MUST be disabled in both.

#### Scenario: Users of the hosted project
- **WHEN** the users of the hosted project are listed
- **THEN** only the account created by hand appears

#### Scenario: Sign-up
- **WHEN** someone tries to create an account with the public key
- **THEN** the request is rejected

### Requirement: Preparing the local user keeps the data
Preparing the invented user SHALL be repeatable: doing it again on an existing local database MUST leave the user able to sign in, without duplicating them or deleting tasks or messages.

#### Scenario: Existing local database
- **WHEN** the seed runs on a local database that already has the user and some tasks
- **THEN** the user can sign in and the tasks are still there

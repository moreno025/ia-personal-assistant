# deployment Specification

## Purpose
Defines how the app is published, who can reach each of its parts from the internet, and how a new version arrives without losing data or privacy.

## Requirements

### Requirement: Available without the computer of the user
The published app SHALL work from any device with a connection, without any program running on the computer of the user.

#### Scenario: Computer off
- **WHEN** the computer is off and the user sends a message from the phone with mobile data
- **THEN** the message is answered and stored

### Requirement: The API is not on the internet
The published API MUST NOT have any address that can be reached from the internet. Only the web app of the same version SHALL reach it, and the API SHALL still require the session of the user.

#### Scenario: Looking for the API
- **WHEN** somebody requests a path of the API, such as `/health`, on the public address
- **THEN** the web app answers, and the request does not reach the API

#### Scenario: Public route by mistake
- **WHEN** a developer changes the configuration so that the API receives requests from the internet
- **THEN** the project checks fail

### Requirement: Private with one login
The main address SHALL open without an account of the hosting, and without the session of the user it SHALL only show the login screen, the identity of the app and the identifier of its version. The addresses of a single published version MUST NOT be open to strangers.

#### Scenario: Stranger with the link
- **WHEN** somebody without a session opens the main address or any page
- **THEN** the login screen is shown, with no data of the user

#### Scenario: Stranger requesting data
- **WHEN** somebody without a session requests the messages, the tasks or the settings
- **THEN** the response has status 401 and no data

#### Scenario: Creating an account
- **WHEN** somebody tries to register in the hosted project
- **THEN** no account is created

#### Scenario: Address of one version
- **WHEN** somebody without access opens the address of a single published version
- **THEN** the hosting asks them to sign in, and nothing of the app is shown

### Requirement: Only checked changes are published
A change that reaches `main` SHALL be published without further steps, with the web app and the API together. `main` MUST only accept changes from a pull request whose checks have passed, and the other branches MUST NOT be published.

#### Scenario: Merging
- **WHEN** the user merges a pull request with its checks passed
- **THEN** the new version of the web app and of the API replaces the previous one

#### Scenario: Failed check
- **WHEN** a check of the pull request fails
- **THEN** it cannot be merged

#### Scenario: Work in progress
- **WHEN** a branch other than `main` is pushed
- **THEN** no version is published

#### Scenario: Version that cannot be built
- **WHEN** the build of a new version fails
- **THEN** the previous version stays in use

### Requirement: The database accepts two versions
A migration SHALL work both with the published version and with the next one, because it is applied before publishing and a rollback does not undo it. Removing or renaming something that is in use MUST be done in two versions.

#### Scenario: Between the migration and the new version
- **WHEN** a migration is applied and the new version is not published yet
- **THEN** the published version keeps working

#### Scenario: Going back
- **WHEN** the user returns to the previous version after a failure
- **THEN** it works with the current database

### Requirement: Replies survive a disconnection
A message accepted by the published app SHALL be processed until its end and stored with its reply, even if the device disconnects, within the time limit of the hosting.

#### Scenario: Locking the phone
- **WHEN** the user sends a message, locks the phone while the reply is being written and opens the app a minute later
- **THEN** the message and its complete reply are stored

### Requirement: Scheduled work without a public address
The published app SHALL run its scheduled work on its own, in the time zone of the user. That work MUST NOT have an address that can be requested from the internet, and only the published version of `main` SHALL run it.

#### Scenario: Computer off
- **WHEN** the time of the review arrives and every device of the user is off
- **THEN** the review is saved

#### Scenario: Looking for the scheduled work
- **WHEN** somebody requests a path such as `/cron/review` on the public address
- **THEN** the web app answers and no review starts

#### Scenario: Public path by mistake
- **WHEN** a developer changes the configuration so that a schedule calls a public path
- **THEN** the project checks fail

#### Scenario: Development
- **WHEN** the app runs on the computer of the developer
- **THEN** no scheduled work starts on its own

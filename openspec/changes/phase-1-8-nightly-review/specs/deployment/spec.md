# Spec Delta

## ADDED Requirements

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

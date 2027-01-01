# Spec Delta

## ADDED Requirements

### Requirement: Time of the nightly review
The settings SHALL include the time of the nightly review, which is 22:30 until the user changes it. It SHALL be a quarter of an hour from 18:00 to 23:00, both included, in the time zone of the user. Any other time MUST be rejected without changing anything.

#### Scenario: First use
- **WHEN** the user has never changed the time
- **THEN** it is 22:30

#### Scenario: Limits
- **WHEN** the user chooses 18:00 or 23:00
- **THEN** it is saved

#### Scenario: Not allowed
- **WHEN** a change gives 17:45, 23:15 or 21:10
- **THEN** it is rejected with the reason and no setting changes

#### Scenario: Through the API
- **WHEN** the user sends `{"review_time": "21:00"}` to `PATCH /settings`
- **THEN** the response has all the settings with that time, and the others do not change

#### Scenario: Asking for the time
- **WHEN** the user asks at what time the review is
- **THEN** the reply says the saved time

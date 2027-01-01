# Spec Delta

## ADDED Requirements

### Requirement: Save the reasons of a review
The assistant SHALL be able to save, in the last review, why something was not done, only when the user tells it. Another reason SHALL be added to the previous ones. It MUST be rejected when the last review is older than yesterday, or when the text is blank or has more than 500 characters.

#### Scenario: Reason
- **WHEN** the user answers the review with "No he podido, estaba malo"
- **THEN** the reason is saved in that review and no task changes

#### Scenario: Two messages
- **WHEN** the user gives a reason, and another one in the next message
- **THEN** the review has both

#### Scenario: Old review
- **WHEN** the last review is of three days ago
- **THEN** nothing is saved and the model receives the reason

### Requirement: Change the time of the review by talking
The assistant SHALL change the time of the nightly review when the user asks for it. If the time is not allowed, it SHALL say which ones are, and MUST NOT choose another one on its own.

#### Scenario: Allowed time
- **WHEN** the user says "Haz la revisión a las nueve y media de la noche"
- **THEN** the time is 21:30 and the reply confirms it

#### Scenario: Time not allowed
- **WHEN** the user asks for the review at midnight
- **THEN** the time does not change and the reply says that it goes from 18:00 to 23:00

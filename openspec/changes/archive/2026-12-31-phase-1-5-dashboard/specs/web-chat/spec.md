# Spec Delta

## ADDED Requirements

### Requirement: Plan on screen
A reply that proposes a plan SHALL show it as a card, with its day, its hours and its tasks in order. The card SHALL tell apart the tasks that already had a time and the durations that are proposed. It SHALL still be there after reloading.

#### Scenario: Plan with an appointment
- **WHEN** the assistant proposes a plan for a day with the dentist at 10:00
- **THEN** the card shows the dentist in its place, marked as fixed, together with the proposed tasks

#### Scenario: Screen reader
- **WHEN** a reply with a plan finishes
- **THEN** the screen reader announces that there is a plan to review, and the card can be read as a list

### Requirement: Confirming a plan
When the last reply proposes a plan, the card SHALL show the buttons "Guardar plan" and "Descartar". Each one sends an ordinary message with that answer, and the user can also write it or ask for a change.

#### Scenario: Saving
- **WHEN** the user presses "Guardar plan"
- **THEN** the answer appears as a message of the user, the plan is saved and the panel shows the new times

#### Scenario: Discarding
- **WHEN** the user presses "Descartar"
- **THEN** no task changes

#### Scenario: Old plan
- **WHEN** there are messages after the plan
- **THEN** the card stays without its buttons

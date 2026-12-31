# Spec Delta

## ADDED Requirements

### Requirement: Proposed plan in the reply
`done` SHALL contain in `plan` the plan that the reply proposes, or null. A plan SHALL have its day, its hours and, in order, each task with its title, time and duration, whether it already had that time and whether the duration is proposed. It MUST NOT include identifiers of tasks.

#### Scenario: Plan proposed
- **WHEN** the user asks to organize tomorrow, where the dentist is at 10:00, and the assistant proposes the gym at 18:00
- **THEN** `done` has a plan with both tasks, and only the dentist is marked as already having that time

#### Scenario: Several attempts
- **WHEN** the first plan is rejected by its rules and the second one is accepted while answering the same message
- **THEN** `done` has only the second one

#### Scenario: Ordinary reply
- **WHEN** the reply does not propose a plan
- **THEN** `plan` is null

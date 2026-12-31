# Spec Delta

## MODIFIED Requirements

### Requirement: Create and edit
The user SHALL be able to add a task, and to open an existing pending one to change its title, day or week, time and duration. The time and the duration can be removed. A done or skipped task only offers to set it back to pending or to delete it.

#### Scenario: Adding
- **WHEN** the panel shows Friday and the user adds "Comprar pan"
- **THEN** the form suggests Friday, and the task is saved for that day without time

#### Scenario: Changing the time
- **WHEN** the user changes the dentist from 10:00 to 12:00
- **THEN** the panel shows it at 12:00

#### Scenario: Any day of the week
- **WHEN** the user chooses that a task is for the week
- **THEN** the form does not allow a time

#### Scenario: Not accepted
- **WHEN** the day is in the past, or an identical task exists
- **THEN** the form explains the reason in the language of the interface and keeps what was written

#### Scenario: Cancelling
- **WHEN** the user closes the form without saving
- **THEN** the task does not change

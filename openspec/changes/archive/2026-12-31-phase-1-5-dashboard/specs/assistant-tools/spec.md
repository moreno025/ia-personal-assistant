# Spec Delta

## MODIFIED Requirements

### Requirement: Task tools
The assistant SHALL be able to create a task, view the agenda, view the overdue tasks, move a task, complete a task, skip a task and delete a task, following the rules of `tasks`. Each result SHALL include the identifier, title, date and day of the week, or first and last day of its week, time, duration and status of the affected tasks.

#### Scenario: Dictated task
- **WHEN** the user says "Mañana tengo dentista a las 10"
- **THEN** a pending task about the dentist is saved for tomorrow at 10:00 and the reply confirms it

#### Scenario: Several steps
- **WHEN** the user asks to move a task that the assistant first has to find
- **THEN** the assistant views the agenda and moves the task within the same message

#### Scenario: Overdue tasks
- **WHEN** the user asks "¿Qué tengo atrasado?"
- **THEN** the reply names the overdue tasks and none of them changes

#### Scenario: Skipping
- **WHEN** a task about the gym is overdue and the user says "Lo del gimnasio de ayer al final no lo voy a hacer"
- **THEN** the task is skipped, not deleted or completed

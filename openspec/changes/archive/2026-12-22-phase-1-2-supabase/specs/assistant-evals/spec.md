# Spec Delta

## MODIFIED Requirements

### Requirement: Example phrases with expected results
The project SHALL have between 10 and 15 evals. Each one SHALL define a phrase in Spanish, the existing tasks, a fixed current date and the expected result, and SHALL be judged by the tasks that exist afterwards, the tools used and whether the reply asks something, not by the exact words of the reply. It MAY define previous messages and the deletions waiting for confirmation.

#### Scenario: Passed eval
- **WHEN** the phrase is "Mañana tengo dentista a las 10" and the model saves a task about the dentist for the day after the fixed date at 10:00
- **THEN** the eval passes, whatever the wording of the reply

#### Scenario: Unwanted change
- **WHEN** the phrase does not ask for a change and the model changes a task
- **THEN** the eval fails

#### Scenario: Previous messages
- **WHEN** the previous reply asks for confirmation to delete a task and the phrase is "No, déjala"
- **THEN** the eval passes only if the task still exists

### Requirement: Evals use no personal data
The evals MUST use invented tasks and messages, and MUST NOT read or change the tasks or the history of the user.

#### Scenario: Separate tasks
- **WHEN** an eval creates a task
- **THEN** that task exists only during that eval

#### Scenario: Database stopped
- **WHEN** the evals run while the database is not running
- **THEN** they work, because they do not use it

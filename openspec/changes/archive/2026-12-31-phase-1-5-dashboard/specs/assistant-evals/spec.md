# Spec Delta

## MODIFIED Requirements

### Requirement: Example phrases with expected results
The project SHALL have between 10 and 20 evals. Each one SHALL define a phrase in Spanish, the existing tasks, a fixed current date and the expected result, and SHALL be judged by the tasks that exist afterwards, the tools used, the plan proposed and whether the reply asks something, not by the exact words of the reply. It MAY define previous messages, and the deletions or the plan waiting for confirmation.

#### Scenario: Passed eval
- **WHEN** the phrase is "Mañana tengo dentista a las 10" and the model saves a task about the dentist for the day after the fixed date at 10:00
- **THEN** the eval passes, whatever the wording of the reply

#### Scenario: Unwanted change
- **WHEN** the phrase does not ask for a change and the model changes a task
- **THEN** the eval fails

#### Scenario: Previous messages
- **WHEN** the previous reply asks for confirmation to delete a task and the phrase is "No, déjala"
- **THEN** the eval passes only if the task still exists

#### Scenario: Proposed plan
- **WHEN** the phrase asks to organize a day
- **THEN** the eval passes only if there is a plan with the expected tasks and no task has changed

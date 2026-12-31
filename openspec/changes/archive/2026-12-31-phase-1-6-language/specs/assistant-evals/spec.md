# Spec Delta

## MODIFIED Requirements

### Requirement: Example phrases with expected results
The project SHALL have between 10 and 26 evals. Each one SHALL define a phrase in Spanish or in a practiced language, the existing tasks, a fixed current date and the expected result, and SHALL be judged by the tasks that exist afterwards, the tools used, the plan proposed, the settings, the language of the reply, its number of corrections and whether it asks something, not by the exact words of the reply. It MAY define the settings before the phrase, previous messages, and the deletions or the plan waiting for confirmation.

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

#### Scenario: Unwanted change of the settings
- **WHEN** the phrase does not ask for a lasting change and the model changes a setting
- **THEN** the eval fails

#### Scenario: Too many corrections
- **WHEN** the phrase has mistakes, the practice mode is on and the reply has three corrections
- **THEN** the eval fails

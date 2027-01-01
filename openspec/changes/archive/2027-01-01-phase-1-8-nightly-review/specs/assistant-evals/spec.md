# Spec Delta

## ADDED Requirements

### Requirement: The message of the review is judged too
An eval MAY have a review instead of a phrase. It SHALL be judged by the language of the message, the undone tasks that it names and whether it asks something.

#### Scenario: Undone task without mention
- **WHEN** the review has an overdue task and the message does not name it
- **THEN** the eval fails

## MODIFIED Requirements

### Requirement: Example phrases with expected results
The project SHALL have between 10 and 30 evals. Each one SHALL define a phrase in Spanish or in a practiced language, or a review, the existing tasks, a fixed current date and the expected result. It MAY define the settings before the phrase, previous messages, the last review, and the deletions or the plan waiting for confirmation.

#### Scenario: Previous messages
- **WHEN** the previous reply asks for confirmation to delete a task and the phrase is "No, déjala"
- **THEN** the eval passes only if the task still exists

### Requirement: Evals judged by the result
An eval SHALL be judged by the tasks that exist afterwards, the tools used, the plan proposed, the settings, the reasons of the review, the language of the reply, its number of corrections and whether it asks something, not by the exact words of the reply.

#### Scenario: Passed eval
- **WHEN** the phrase is "Mañana tengo dentista a las 10" and the model saves a task about the dentist for the day after the fixed date at 10:00
- **THEN** the eval passes, whatever the wording of the reply

#### Scenario: Unwanted change
- **WHEN** the phrase does not ask for a change and the model changes a task
- **THEN** the eval fails

#### Scenario: Proposed plan
- **WHEN** the phrase asks to organize a day
- **THEN** the eval passes only if there is a plan with the expected tasks and no task has changed

#### Scenario: Unwanted change of the settings
- **WHEN** the phrase does not ask for a lasting change and the model changes a setting
- **THEN** the eval fails

#### Scenario: Too many corrections
- **WHEN** the phrase has mistakes, the practice mode is on and the reply has three corrections
- **THEN** the eval fails

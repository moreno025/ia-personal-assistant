# Spec Delta

## MODIFIED Requirements

### Requirement: Example phrases with expected results
The project SHALL have between 10 and 40 evals. Each one SHALL define a phrase in Spanish or in a practiced language, or a review, the existing tasks, a fixed current date and the expected result. It MAY define the settings and the memories before the phrase, previous messages, the last review, and the deletions or the plan waiting for confirmation.

#### Scenario: Previous messages
- **WHEN** the previous reply asks for confirmation to delete a task and the phrase is "No, déjala"
- **THEN** the eval passes only if the task still exists

### Requirement: Evals judged by the result
An eval SHALL be judged by the tasks that exist afterwards, the tools used, the plan proposed, the settings, the memories, the reasons of the review, the language of the reply, its number of corrections and whether it asks something, not by the exact words of the reply.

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

#### Scenario: Unwanted memory
- **WHEN** the phrase has nothing to remember and the model saves a memory
- **THEN** the eval fails

#### Scenario: Memories read without need
- **WHEN** the phrase asks for the agenda of tomorrow and the model reads the memories
- **THEN** the eval fails

#### Scenario: Memory not announced
- **WHEN** a memory is saved and the reply does not mention it
- **THEN** the eval fails

### Requirement: Evals use no personal data
The evals MUST use invented tasks, memories and messages, and MUST NOT read or change the tasks, the memories or the history of the user.

#### Scenario: Separate tasks
- **WHEN** an eval creates a task
- **THEN** that task exists only during that eval

#### Scenario: Database stopped
- **WHEN** the evals run while the database is not running
- **THEN** they work, because they do not use it

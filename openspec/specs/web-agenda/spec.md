# web-agenda Specification

## Purpose
Defines how the user sees the tasks of a day in the browser and corrects them without the assistant, including those that are overdue.

## Requirements

### Requirement: Tasks of a day
The panel SHALL show the tasks of one day in three groups: with a time, in order; without a time; and for any day of that week. Each task SHALL show its title, its time and duration if it has them, and whether it is done or skipped.

#### Scenario: Opening the panel
- **WHEN** the user opens the app
- **THEN** the panel shows today, according to the time zone of the user

#### Scenario: Day without tasks
- **WHEN** the day and its week have no tasks
- **THEN** the panel says so and offers to add one

#### Scenario: Tasks not available
- **WHEN** the tasks cannot be loaded
- **THEN** the panel says so and offers to try again, without looking like an empty day

### Requirement: Change the day
The user SHALL be able to go to the previous day, to the next one and back to today. The panel SHALL always show which day it is.

#### Scenario: Tomorrow
- **WHEN** the user goes to the next day
- **THEN** the panel shows the tasks of tomorrow and offers to go back to today

#### Scenario: Several fast changes
- **WHEN** the user goes forward three days quickly and an earlier answer arrives late
- **THEN** the panel shows the tasks of the third day

### Requirement: Overdue tasks
When there are overdue tasks and the panel shows today, it SHALL list them apart, from the oldest to the newest, with their day or week. Each one SHALL offer to complete, move, skip or delete it.

#### Scenario: Task of yesterday
- **WHEN** a task of yesterday is still pending
- **THEN** it appears in the overdue list and not among the tasks of today

#### Scenario: Moving to today
- **WHEN** the user moves an overdue task to today
- **THEN** it leaves the overdue list and appears among the tasks of today

#### Scenario: Skipping
- **WHEN** the user skips an overdue task
- **THEN** it leaves the list, and appears as skipped in its original day

#### Scenario: Nothing overdue
- **WHEN** there are no overdue tasks
- **THEN** the list is not shown

### Requirement: Complete with one press
Each task SHALL have a box that marks it as done, and that sets it back to pending if it was done.

#### Scenario: Completed by mistake
- **WHEN** the user marks a task as done and presses the box again
- **THEN** the task is pending again

#### Scenario: Change not saved
- **WHEN** the change cannot be saved
- **THEN** the task shows its real status and the panel says that it was not saved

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

### Requirement: Confirm before deleting
Deleting a task from the panel SHALL ask first, naming the task, with two buttons that name the action.

#### Scenario: Confirmed
- **WHEN** the user presses to delete the dentist and then confirms it
- **THEN** the task disappears

#### Scenario: Kept
- **WHEN** the user chooses to keep it
- **THEN** the task does not change

### Requirement: Up to date
The panel SHALL show the changes made by the assistant when its reply ends, also if it failed, and SHALL load the tasks again when the user returns to the app. This MUST NOT discard what is written in an open form.

#### Scenario: Task created in the chat
- **WHEN** the user asks the assistant to save a task for today
- **THEN** the task appears in the panel without reloading the page

#### Scenario: Form open
- **WHEN** a reply ends while the user is writing in the form
- **THEN** what is written stays

#### Scenario: The next day
- **WHEN** the panel shows today and the user returns to the app the next morning
- **THEN** it shows the new day

### Requirement: Task that no longer exists
If the task was deleted or changed elsewhere, the panel SHALL say so and show the current tasks.

#### Scenario: Deleted on another device
- **WHEN** the user edits a task that was deleted on the phone
- **THEN** the panel says that it no longer exists and shows the current tasks

### Requirement: Expired session in the panel
If the session cannot be renewed, the panel SHALL say it and offer to sign in.

#### Scenario: Completing without a session
- **WHEN** the session has ended and the user marks a task as done
- **THEN** the task is not shown as done and the panel offers to sign in

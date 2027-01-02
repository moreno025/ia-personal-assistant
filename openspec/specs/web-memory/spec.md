# web-memory Specification

## Purpose
Defines the tab of the settings panel where the user sees everything that the assistant remembers of them, and corrects or deletes it.

## Requirements

### Requirement: Everything that is remembered
The tab SHALL show all the memories, grouped by kind, with their reason if they have it, and how many there are of the maximum. It SHALL read them each time that it is shown.

#### Scenario: With memories
- **WHEN** the user opens the tab and there are 12 memories
- **THEN** the 12 are shown in their groups, with "12 de 50"

#### Scenario: Saved by talking
- **WHEN** the assistant notes something and the user opens the tab
- **THEN** it is there

#### Scenario: Nothing yet
- **WHEN** there are no memories
- **THEN** the tab says so and explains that they are created by talking

### Requirement: Correct a memory
The user SHALL be able to change the text, the reason and the kind of a memory. If it is not saved, what was written SHALL stay in the form with the explanation.

#### Scenario: Corrected
- **WHEN** the user changes the text and saves it
- **THEN** the list shows the new text and the assistant uses it from the next message

#### Scenario: Rejected
- **WHEN** the text is blank, too long or the same as another memory
- **THEN** it is not saved, and the form says why in the language of the interface

#### Scenario: Cancelled
- **WHEN** the user cancels the form
- **THEN** the memory does not change

### Requirement: Delete a memory
Deleting SHALL ask for confirmation with two buttons that name the action, and say that it cannot be undone and that what was said stays in the chat.

#### Scenario: Confirmed
- **WHEN** the user confirms
- **THEN** the memory disappears from the list and the count goes down

#### Scenario: Kept
- **WHEN** the user chooses to keep it
- **THEN** it does not change and the focus returns to its delete button

#### Scenario: Already deleted
- **WHEN** the memory was deleted in another device
- **THEN** it disappears from the list

### Requirement: Failures of the tab
If the memories cannot be read, the tab SHALL say so and offer to try again. If a change is not saved, the memory SHALL stay as it was and the tab SHALL say so. An expired session SHALL offer to sign in.

#### Scenario: Not loaded
- **WHEN** the API does not respond
- **THEN** the tab offers to try again, and does not say that there are no memories

#### Scenario: Not deleted
- **WHEN** the user confirms a deletion and the API does not respond
- **THEN** the memory is still shown, with a notice

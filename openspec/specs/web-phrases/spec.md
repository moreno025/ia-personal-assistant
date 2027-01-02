# web-phrases Specification

## Purpose
Defines how the app shows the phrase of the day under the greeting, and the tab of the settings panel where the user adds, corrects and deletes their phrases.

## Requirements

### Requirement: Phrase under the greeting
The main screen SHALL show the phrase of the day under the greeting, with its author and its work if it has them, on the phone and on the desktop. It MUST NOT cover the tasks, the conversation or the field to write.

#### Scenario: Complete phrase
- **WHEN** the phrase of today has an author and a work
- **THEN** the three are shown, and the author and the work are told apart from the text

#### Scenario: Longest phrase
- **WHEN** the text, the author and the work have their maximum length, on a screen 390 pixels wide or on the desktop
- **THEN** they can be read completely, with a contrast of at least 4.5 to 1 in both themes

#### Scenario: Keyboard open
- **WHEN** the keyboard of the phone leaves no room for the landscape
- **THEN** the phrase is hidden and the field to write stays visible

### Requirement: No empty space
Without a phrase of the day, or if it cannot be read, the main screen SHALL be as if it did not exist, without an error.

#### Scenario: Without phrases
- **WHEN** the user has no phrases
- **THEN** only the greeting is shown

#### Scenario: Not loaded
- **WHEN** the phrase cannot be read
- **THEN** there is no error under the greeting, and the day and the chat work as usual

### Requirement: Up to date
The phrase SHALL be read when the app opens, when the user comes back to it and when the settings panel closes.

#### Scenario: Open since yesterday
- **WHEN** the app stayed open all night and the user comes back to it
- **THEN** the phrase of today is shown

#### Scenario: First phrase
- **WHEN** the user adds their first phrase and closes the panel
- **THEN** it is shown under the greeting

### Requirement: Version of each language
With the interface in English, a phrase with an English version SHALL be shown in it. In any other case it SHALL be shown as it was written. This applies to the main screen and to the list of the tab.

#### Scenario: Two versions
- **WHEN** the phrase of today has an English version and the user changes the interface from Spanish to English
- **THEN** the same phrase is shown in English, with the author and the work of that version

#### Scenario: One version
- **WHEN** the user wrote the phrase in Spanish in the panel and the interface is in English
- **THEN** it is shown in Spanish

### Requirement: List of phrases
The tab SHALL show all the phrases, from newest to oldest, and how many there are of the maximum. It SHALL read them each time that it is shown.

#### Scenario: With phrases
- **WHEN** there are 50 phrases and the user opens the tab
- **THEN** the 50 are shown, with "50 de 500"

#### Scenario: Nothing yet
- **WHEN** there are no phrases
- **THEN** the tab says so and the form to add one is available

### Requirement: Add a phrase
The tab SHALL have a form with the text, the author and the work, and only the text is required. It SHALL NOT ask for a language or a translation. If it is not saved, what was written SHALL stay in the form with the explanation.

#### Scenario: Added
- **WHEN** the user writes a phrase and saves it
- **THEN** it is the first of the list, the count goes up and the form is empty for the next one

#### Scenario: Rejected
- **WHEN** the text is blank, too long or repeated, or there are already 500
- **THEN** it is not saved, and the form says why in the language of the interface

### Requirement: Correct a phrase
The user SHALL be able to change the text, the author and the work of a phrase. If it has an English version, the form SHALL show both, each one with its name.

#### Scenario: Two versions
- **WHEN** the user corrects a phrase that has an English version
- **THEN** the form has the fields of both versions, and both are saved together

#### Scenario: One version
- **WHEN** the user corrects a phrase that they wrote in the panel
- **THEN** the form only has its three fields

#### Scenario: Cancelled
- **WHEN** the user cancels the form
- **THEN** the phrase does not change

### Requirement: Delete a phrase
Deleting SHALL ask for confirmation with two buttons that name the action, and say that it cannot be undone.

#### Scenario: Confirmed
- **WHEN** the user confirms
- **THEN** the phrase disappears from the list and the count goes down

#### Scenario: Kept
- **WHEN** the user chooses to keep it
- **THEN** it does not change and the focus returns to its delete button

#### Scenario: Already deleted
- **WHEN** the phrase was deleted in another device
- **THEN** it disappears from the list

### Requirement: Failures of the phrases tab
If the phrases cannot be read, the tab SHALL say so and offer to try again. If a change is not saved, the list SHALL stay as it was and the tab SHALL say so. An expired session SHALL offer to sign in.

#### Scenario: Not loaded
- **WHEN** the API does not respond
- **THEN** the tab offers to try again, and does not say that there are no phrases

#### Scenario: Not added
- **WHEN** the user saves a new phrase and the API does not respond
- **THEN** the tab says that it was not saved and the text is still in the form

# daily-phrase Specification

## Purpose
Defines the phrases that the user keeps, how the app chooses the one of each day without using the model, and who can read or change them.

## Requirements

### Requirement: What a phrase has
A phrase SHALL have a text of 160 characters at most and, optionally, an author of 60 and a work of 100. Each one SHALL be kept in one line, without repeated spaces. Quotation marks around the whole text SHALL be removed.

#### Scenario: Only the text
- **WHEN** the user adds a text without an author or a work
- **THEN** the phrase is saved

#### Scenario: Too long
- **WHEN** the text has 161 characters, the author 61 or the work 101
- **THEN** it is rejected and nothing is saved

#### Scenario: Blank
- **WHEN** the text only has spaces
- **THEN** it is rejected and nothing is saved

#### Scenario: Pasted with its quotation marks
- **WHEN** the user adds "«Una frase»"
- **THEN** the saved text is "Una frase"

### Requirement: English version
A phrase MAY have an English version, with its own text, author and work and the same limits. It SHALL only be possible to correct it in a phrase that already has it. Correcting one version MUST NOT change the other.

#### Scenario: Correcting the English version
- **WHEN** the user corrects the English text of a phrase that has both versions
- **THEN** the English text changes and the original one does not

#### Scenario: Phrase with one version
- **WHEN** an English version is sent for a phrase that does not have it
- **THEN** it is rejected and the phrase does not change

### Requirement: No repeated phrases
Two phrases MUST NOT have the same original text, without distinguishing capital letters or repeated spaces, even if the author is different.

#### Scenario: Adding it again
- **WHEN** the user adds a text that already exists, with other capital letters
- **THEN** it is rejected as repeated

#### Scenario: Correcting only the author
- **WHEN** the user changes the author of a phrase and keeps its text
- **THEN** it is saved

### Requirement: Maximum of phrases
There SHALL be 500 phrases at most. When they are full, nothing SHALL be deleted on its own.

#### Scenario: Full
- **WHEN** there are 500 phrases and the user adds another one
- **THEN** it is rejected and the 500 stay as they were

#### Scenario: Correcting when full
- **WHEN** there are 500 phrases and the user corrects one
- **THEN** it is saved

### Requirement: One phrase each day
The phrase of the day SHALL be chosen the first time that it is requested on that day, in the time zone of the user, and SHALL stay the same until the day ends, in every device. Adding or correcting phrases MUST NOT choose another one.

#### Scenario: Several times in a day
- **WHEN** the phrase is requested in the morning on the phone and at night on the computer
- **THEN** both show the same one

#### Scenario: Two devices at once
- **WHEN** two devices request the first phrase of the day at the same time, with the same phrases stored
- **THEN** both receive the same one

#### Scenario: New phrase during the day
- **WHEN** the phrase of today was already chosen and the user adds another one
- **THEN** the one of today does not change

#### Scenario: Midnight
- **WHEN** the day changes in the time zone of the user
- **THEN** the next request chooses a new phrase

#### Scenario: Deleted on its day
- **WHEN** the user deletes the phrase of today and there are others
- **THEN** the next request chooses another one for today

#### Scenario: Without phrases
- **WHEN** there are no phrases
- **THEN** there is no phrase of the day, and it is not an error

### Requirement: Random without close repetitions
The phrase SHALL be drawn at random among those that have never been shown. If there are none, it SHALL be drawn among the half, rounded up, that has gone longest without being shown.

#### Scenario: Never shown
- **WHEN** some phrases have never been shown
- **THEN** one of them is chosen

#### Scenario: All shown
- **WHEN** there are 50 phrases and all have been shown
- **THEN** the choice is among the 25 that were shown the longest ago

#### Scenario: No close repetitions
- **WHEN** there are 50 phrases, all have been shown and none is added or deleted
- **THEN** at least 25 other phrases are shown before one is repeated

#### Scenario: Only one
- **WHEN** there is only one phrase
- **THEN** it is shown every day

### Requirement: Really deleted
Deleting a phrase SHALL remove its row from the database, with both versions.

#### Scenario: Deleted
- **WHEN** the user deletes a phrase
- **THEN** it is not stored anywhere in the database

### Requirement: Endpoints of the phrases
The API SHALL let the authorized user read all the phrases with the limit, add, correct and delete one, and read the one of today. It SHALL respond 404 if the phrase does not exist, 422 with the code of the rule that is not met, and 503 if the database is not available.

#### Scenario: Reading
- **WHEN** there are three phrases and the user requests them
- **THEN** the response has status 200, the three from newest to oldest, and the limit

#### Scenario: Rejected
- **WHEN** the user adds a repeated text
- **THEN** the response has status 422 and a code that the web app can translate

#### Scenario: Already deleted
- **WHEN** the user corrects or deletes a phrase that was deleted in another device
- **THEN** the response has status 404 and the phrase does not come back

#### Scenario: Without a session
- **WHEN** any of these endpoints is requested without a valid session
- **THEN** the response has status 401 or 403 and no data

### Requirement: Phrases without the model
Choosing, adding and showing phrases MUST NOT send any request to the model, and the phrases MUST NOT be part of what the model receives.

#### Scenario: A message to the assistant
- **WHEN** there are phrases and the user sends a message
- **THEN** the request to the model has none of them

### Requirement: Private log of the phrases
The log MUST NOT contain the text, the author or the work of a phrase, or its identifier.

#### Scenario: Correcting a phrase
- **WHEN** the user corrects a phrase
- **THEN** the log shows the request without its identifier or its content

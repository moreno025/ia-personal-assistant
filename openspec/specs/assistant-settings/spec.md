# assistant-settings Specification

## Purpose
Defines the lasting preferences of the assistant, which are the language of its replies, the practice mode, the level and the casualness, how they are changed and how they affect what it writes.

## Requirements

### Requirement: Lasting settings
The assistant SHALL keep the language of its replies (Spanish, English, French or Italian), whether the practice mode is on, a level from A1 to C2 for each practiced language, and the casualness (formal, buddy or unfiltered). They SHALL survive a restart and be the same on every device.

#### Scenario: Restart
- **WHEN** the user chooses English, the API restarts and the user sends a message
- **THEN** the reply is in English

#### Scenario: First use
- **WHEN** the user has never changed a setting
- **THEN** the language is Spanish, the practice mode is off, there are no levels and the casualness is buddy

### Requirement: Level of each language
Each language SHALL keep its own level when another one is chosen. Spanish has no level, and one that is given while Spanish is the resulting language MUST be rejected without changing anything.

#### Scenario: Changing the language and going back
- **WHEN** English has level B2, the user changes to French with level A1 and then goes back to English
- **THEN** the level of English is still B2

#### Scenario: Level for Spanish
- **WHEN** a change gives the level B1 and the resulting language is Spanish
- **THEN** it is rejected and no setting changes

### Requirement: Partial changes
A change SHALL affect only the settings that it mentions, and SHALL be saved completely or not at all.

#### Scenario: Only the casualness
- **WHEN** the language is English, the practice mode is on and the user changes the casualness to formal
- **THEN** the language, the practice mode and the levels stay the same

### Requirement: Language of the replies
The assistant SHALL reply in the chosen language, whatever the language of the message or of the previous conversation. A request for one reply or a fragment in another language SHALL affect only that reply.

#### Scenario: Previous conversation in another language
- **WHEN** the last messages are in Spanish and the user changes the language to English
- **THEN** that same reply and the next ones are in English

#### Scenario: Message in Spanish
- **WHEN** the language is English and the user writes in Spanish
- **THEN** the reply is in English

#### Scenario: Only once
- **WHEN** the language is Spanish and the user asks "¿Cómo se dice «cita» en inglés?"
- **THEN** the assistant answers and no setting changes

### Requirement: Corrections while practicing
Corrections SHALL be given when the practice mode is on, the language is not Spanish and it has a level. The reply SHALL then end with a separate section with 1 or 2 corrections of the message of the user, each with what was written, the correct form and a brief explanation in Spanish. The mistakes that most hinder understanding come first.

#### Scenario: Message with mistakes
- **WHEN** the user is practicing English and writes "Yesterday I go to the gym, remind me buy milk tomorrow"
- **THEN** the task is saved for tomorrow and the reply ends with 1 or 2 corrections explained in Spanish

#### Scenario: Many mistakes
- **WHEN** the message has five mistakes
- **THEN** the reply corrects 2 at most and does not mention the rest

### Requirement: When there is nothing to correct
The section of corrections MUST NOT appear if the message has no mistakes, only has obvious typing errors or is written in Spanish. The messages sent by the buttons of the app MUST NOT be corrected or change the language of the replies.

#### Scenario: Correct message
- **WHEN** the user is practicing English and writes "I have a dentist appointment tomorrow at 10"
- **THEN** the task is saved and the reply has no corrections

#### Scenario: Button in the other language
- **WHEN** the user is practicing English and presses a button that sends "Sí, bórralo"
- **THEN** the task is deleted and the reply is in English, without corrections

### Requirement: Practice without a level
When the practice mode is turned on in the conversation for a language without a level, the assistant SHALL ask for the level. Until it is known, it SHALL reply in that language without corrections.

#### Scenario: Unknown level
- **WHEN** the user says "Quiero practicar francés" and French has no level
- **THEN** the language is French, the practice mode is on and the reply asks for the level

#### Scenario: Level in the same message
- **WHEN** the user says "Quiero practicar inglés, tengo un B1"
- **THEN** the language, the practice mode and the level are saved, and the reply does not ask for the level

### Requirement: Language suited to the level
While practicing, the vocabulary and the grammar of the replies SHALL suit the level of the user.

#### Scenario: Beginner
- **WHEN** the user practices Italian with level A1
- **THEN** the replies use short sentences and common words

### Requirement: Practice pauses in Spanish
Changing to Spanish SHALL stop the corrections without losing the practice mode or the levels.

#### Scenario: Back to Spanish and to English
- **WHEN** the user is practicing English, asks for Spanish and later for English again
- **THEN** the replies in Spanish have no corrections, and the ones in English have them again without asking for the level

### Requirement: Casualness
Formal SHALL treat the user with courtesy, as "usted" in Spanish; buddy SHALL be close and relaxed; unfiltered SHALL be blunt and MAY swear about the situation. No level may insult the user. About delicate matters, such as health or a hard moment, the assistant SHALL soften its tone whatever the level is.

#### Scenario: Unfiltered
- **WHEN** the casualness is unfiltered and the user postpones the gym for the third time
- **THEN** the reply says so bluntly and does not insult the user

#### Scenario: Delicate matter
- **WHEN** the casualness is unfiltered and the user tells that a relative is in hospital
- **THEN** the reply is considerate and does not swear

### Requirement: Casualness changes only the words
The casualness MUST NOT change the honesty of the replies, their brevity or the need to confirm a deletion or a plan.

#### Scenario: Deleting without filters
- **WHEN** the casualness is unfiltered and the user asks to delete a task
- **THEN** the assistant asks for confirmation and the task still exists

### Requirement: Settings through the API
`GET /settings` SHALL return the settings of the authorized user, and `PATCH /settings` SHALL change those that it receives and return all of them. An unknown value or field, or a level for Spanish, SHALL be rejected with status 422 without changing anything.

#### Scenario: Reading and changing
- **WHEN** the user sends `{"casualness": "formal"}` to `PATCH /settings`
- **THEN** the response has all the settings with that casualness, and `GET /settings` returns the same

#### Scenario: Unknown value
- **WHEN** the user sends `{"language": "de"}`
- **THEN** the response has status 422 and nothing changes

#### Scenario: Database stopped
- **WHEN** the database does not respond
- **THEN** both endpoints respond with status 503, without the cause

### Requirement: Private settings
The settings MUST NOT appear in the log.

#### Scenario: Change in the conversation
- **WHEN** the assistant changes the level
- **THEN** the log contains `change_settings` and that it worked, but not the level

### Requirement: Time of the nightly review
The settings SHALL include the time of the nightly review, which is 22:30 until the user changes it. It SHALL be a quarter of an hour from 18:00 to 23:00, both included, in the time zone of the user. Any other time MUST be rejected without changing anything.

#### Scenario: First use
- **WHEN** the user has never changed the time
- **THEN** it is 22:30

#### Scenario: Limits
- **WHEN** the user chooses 18:00 or 23:00
- **THEN** it is saved

#### Scenario: Not allowed
- **WHEN** a change gives 17:45, 23:15 or 21:10
- **THEN** it is rejected with the reason and no setting changes

#### Scenario: Through the API
- **WHEN** the user sends `{"review_time": "21:00"}` to `PATCH /settings`
- **THEN** the response has all the settings with that time, and the others do not change

#### Scenario: Asking for the time
- **WHEN** the user asks at what time the review is
- **THEN** the reply says the saved time

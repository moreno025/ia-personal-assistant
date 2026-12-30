# web-appearance Specification

## Purpose
Defines how the app looks and is laid out on the phone and on the desktop, so that it feels calm, is in Spanish and can be used by anyone.

## Requirements

### Requirement: Phone layout
On a narrow screen, the app SHALL open in the chat, with the landscape and a greeting above. The field to write SHALL stay visible when the keyboard is open.

#### Scenario: Opening on the phone
- **WHEN** the user opens the app on a screen 390 pixels wide
- **THEN** the greeting, the conversation and the field to write are visible, without horizontal scrolling

### Requirement: Desktop layout
On a wide screen, the landscape and the greeting SHALL be the center and the chat SHALL be closed at first. A button opens it on the right and another one closes it.

#### Scenario: Opening the chat
- **WHEN** the user presses "Hablar"
- **THEN** the chat opens on the right and the field to write has the focus

#### Scenario: Closing during a reply
- **WHEN** the user closes the chat while a reply is being written and opens it again
- **THEN** the reply is there and was not interrupted

### Requirement: Two themes
The user SHALL be able to choose between the themes Pond ("Estanque"), light, and Snow ("Nieve"), dark. The first one is the default, and the choice SHALL be remembered in that browser.

#### Scenario: Changing the theme
- **WHEN** the user chooses Snow and reloads the page
- **THEN** the page appears in Snow from the first moment, without showing Pond before

### Requirement: Only sections with content
The app MUST NOT show tabs or sections of functions that do not exist yet.

#### Scenario: This phase
- **WHEN** the user opens the app
- **THEN** there are no entries for tasks, garden, goals or journal

### Requirement: Greeting
The greeting SHALL depend on the time of the device: morning, afternoon or night, in Spanish.

#### Scenario: In the afternoon
- **WHEN** it is 17:00 in the device
- **THEN** the greeting is "Buenas tardes"

### Requirement: Interface in Spanish
Every text of the interface SHALL be in Spanish, including errors, dates and the texts for screen readers, and the page SHALL declare its language. The language of the interface MUST NOT change the language in which the assistant replies.

#### Scenario: Error of the API
- **WHEN** the API answers with an error, whose text is in English
- **THEN** the app shows its own text in Spanish

#### Scenario: Conversation in another language
- **WHEN** the user asks the assistant to reply in English
- **THEN** the replies are in English and the interface stays in Spanish

### Requirement: Accessible
Everything SHALL be usable with the keyboard and with a screen reader, with a contrast of at least 4.5 to 1 for text in both themes. Animations SHALL stop if the device asks for less motion.

#### Scenario: Less motion
- **WHEN** the device asks to reduce motion
- **THEN** the koi does not move and the thinking state is still shown with text

#### Scenario: Screen reader
- **WHEN** a reply finishes
- **THEN** the screen reader announces it once, and not each piece of text

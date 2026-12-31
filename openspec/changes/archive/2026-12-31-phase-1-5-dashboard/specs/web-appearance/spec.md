# Spec Delta

## MODIFIED Requirements

### Requirement: Phone layout
On a narrow screen, the app SHALL open in the chat, with the landscape and a greeting above, and two tabs at the bottom: "Chat" and "Hoy". The field to write SHALL stay visible when the keyboard is open.

#### Scenario: Opening on the phone
- **WHEN** the user opens the app on a screen 390 pixels wide
- **THEN** the greeting, the conversation, the field to write and the tabs are visible, without horizontal scrolling

#### Scenario: Changing tab during a reply
- **WHEN** the user opens "Hoy" while a reply is being written and goes back to "Chat"
- **THEN** the reply is there and was not interrupted

#### Scenario: Keyboard open
- **WHEN** the user writes a message with the keyboard of the phone open
- **THEN** the tabs do not take the space of the field to write

### Requirement: Desktop layout
On a wide screen, the center SHALL be the landscape with the greeting and the day of the user, and the chat SHALL be closed at first. A button opens it on the right and another one closes it. The day SHALL stay visible with the chat open.

#### Scenario: Opening the chat
- **WHEN** the user presses "Hablar"
- **THEN** the chat opens on the right and the field to write has the focus

#### Scenario: Closing during a reply
- **WHEN** the user closes the chat while a reply is being written and opens it again
- **THEN** the reply is there and was not interrupted

#### Scenario: Long day
- **WHEN** the day has more tasks than fit on the screen
- **THEN** all of them can be reached by scrolling, and the button "Hablar" does not cover any

### Requirement: Only sections with content
The app MUST NOT show tabs or sections of functions that do not exist yet.

#### Scenario: This phase
- **WHEN** the user opens the app
- **THEN** there are entries for the chat and the day, and none for garden, goals or journal

# Spec Delta

## ADDED Requirements

### Requirement: The review is seen when opening the app
If the last message is the one of a review when the app is opened, the chat SHALL be shown, also on a wide screen, where it is closed at first. It MUST NOT take the focus. If the user closes it, it SHALL stay closed until the app is opened again or another review arrives.

#### Scenario: Opening on the desktop
- **WHEN** the user opens the app on a wide screen and the last message is a review
- **THEN** the chat is open, with that message in view

#### Scenario: Already answered
- **WHEN** the user has written after the review and opens the app on a wide screen
- **THEN** the chat is closed, as usual

#### Scenario: Closing the chat
- **WHEN** the user closes the chat without answering and later returns to the app, which was still open
- **THEN** the chat stays closed

### Requirement: Messages up to date when returning
When the user returns to an open app, the chat SHALL show the messages stored since then, and a review that has arrived SHALL be shown as when opening the app. This MUST NOT interrupt a reply, discard an unsent text or hide a failed message. If the messages cannot be read, the conversation SHALL stay as it was, without an error.

#### Scenario: Review while the app was in the background
- **WHEN** the app was open since the afternoon and the user returns to it at 23:00
- **THEN** the message of the review is shown without reloading the page

#### Scenario: Text not sent
- **WHEN** the user returns to the app with a text written and not sent
- **THEN** the new messages are shown and the text is still in the field

#### Scenario: Reply in progress
- **WHEN** the user returns to the app while a reply is being written
- **THEN** the reply is not interrupted or repeated

#### Scenario: Failed message
- **WHEN** the last message failed and the user returns to the app
- **THEN** the message and its button to retry are still there

#### Scenario: No connection
- **WHEN** the user returns to the app without a connection
- **THEN** the conversation on screen stays the same

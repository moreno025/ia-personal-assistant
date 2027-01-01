# web-chat Specification

## Purpose
Defines how the user converses with the assistant in the browser, so that it is always clear what is happening and no text is lost.

## Requirements

### Requirement: Conversation on screen
When the chat opens, it SHALL show the last stored messages, with the most recent one in view.

#### Scenario: Reloading the page
- **WHEN** the user reloads the page after a conversation
- **THEN** the same messages are shown

#### Scenario: First time
- **WHEN** there are no messages
- **THEN** the chat invites the user to write, with an example

#### Scenario: Conversation not available
- **WHEN** the messages cannot be loaded
- **THEN** the chat says so and offers to try again

### Requirement: Sending a message
The user SHALL be able to send a message of up to 4000 characters. While a reply is in progress another one MUST NOT be sent, but the user can write it.

#### Scenario: Sending
- **WHEN** the user sends "Hola"
- **THEN** the message appears in the conversation at once and the field is empty

#### Scenario: Blank message
- **WHEN** the field only contains spaces
- **THEN** it cannot be sent

#### Scenario: Message too long
- **WHEN** the text has more than 4000 characters
- **THEN** it cannot be sent and the chat shows the limit, without cutting the text

### Requirement: Reply while it is written
The chat SHALL show that the assistant is thinking until there is text, and then the text as it arrives. Text that turns out not to be part of the reply SHALL be replaced by the thinking state.

#### Scenario: Reply in progress
- **WHEN** the assistant is writing a long reply
- **THEN** the first words are visible before the reply is finished

#### Scenario: The assistant uses a tool
- **WHEN** the assistant writes something, uses a tool and then replies
- **THEN** only the final reply stays in the conversation

#### Scenario: Reading previous messages
- **WHEN** the user has scrolled up while the reply is being written
- **THEN** the chat does not move the text that the user is reading

### Requirement: Failed reply
If a reply fails or the connection is lost, the chat SHALL keep the text received, mark it as incomplete and offer to try again. If changes may have been saved, it SHALL say so.

#### Scenario: Cut off in the middle
- **WHEN** the connection is lost after part of the reply has arrived
- **THEN** that part stays visible, marked as incomplete, with a button to retry

#### Scenario: Failure without text
- **WHEN** the assistant is not available
- **THEN** the message of the user stays visible, with the error and a button to retry

#### Scenario: Failure after a change
- **WHEN** the error tells that changes were saved
- **THEN** the chat warns that something may already be saved before retrying

### Requirement: Retry without repeating
When retrying, the chat SHALL first check whether the message was answered in the meantime. If it was, it SHALL show that reply instead of sending the message again.

#### Scenario: The reply was stored
- **WHEN** the connection was lost, the reply was stored and the user retries
- **THEN** the stored reply is shown and the message is not sent again

#### Scenario: The message was not answered
- **WHEN** the reply was not stored and the user retries
- **THEN** the message is sent again and appears only once

### Requirement: Expired session
If the session cannot be renewed, the chat SHALL say it and offer to sign in. The message that was not answered and the text being written SHALL be there after signing in.

#### Scenario: Session closed while writing
- **WHEN** the session has ended and the user sends a message
- **THEN** the chat offers to sign in, and after doing it the text is in the field, not sent

### Requirement: Confirming a deletion
When the last reply asks to confirm a deletion, the chat SHALL show the buttons "Borrar" and "Conservar". Each one sends an ordinary message with that answer, and the user can also write it.

#### Scenario: Confirming
- **WHEN** the assistant asks whether to delete the dentist and the user presses "Borrar"
- **THEN** the answer appears as a message of the user and the task is deleted

#### Scenario: Keeping
- **WHEN** the user presses "Conservar"
- **THEN** the task is not deleted

#### Scenario: Old question
- **WHEN** there are messages after the question
- **THEN** its buttons are not shown

### Requirement: Safe content
The chat SHALL show basic formatting of the replies, such as lists and bold. It MUST NOT run code or load images or other content that a message contains.

#### Scenario: Reply with an image or HTML
- **WHEN** a reply contains an image of another site or an HTML tag
- **THEN** nothing is loaded or run

### Requirement: Plan on screen
A reply that proposes a plan SHALL show it as a card, with its day, its hours and its tasks in order. The card SHALL tell apart the tasks that already had a time and the durations that are proposed. It SHALL still be there after reloading.

#### Scenario: Plan with an appointment
- **WHEN** the assistant proposes a plan for a day with the dentist at 10:00
- **THEN** the card shows the dentist in its place, marked as fixed, together with the proposed tasks

#### Scenario: Screen reader
- **WHEN** a reply with a plan finishes
- **THEN** the screen reader announces that there is a plan to review, and the card can be read as a list

### Requirement: Confirming a plan
When the last reply proposes a plan, the card SHALL show the buttons "Guardar plan" and "Descartar". Each one sends an ordinary message with that answer, and the user can also write it or ask for a change.

#### Scenario: Saving
- **WHEN** the user presses "Guardar plan"
- **THEN** the answer appears as a message of the user, the plan is saved and the panel shows the new times

#### Scenario: Discarding
- **WHEN** the user presses "Descartar"
- **THEN** no task changes

#### Scenario: Old plan
- **WHEN** there are messages after the plan
- **THEN** the card stays without its buttons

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

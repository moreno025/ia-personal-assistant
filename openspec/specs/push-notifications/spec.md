# push-notifications Specification

## Purpose
Defines how the user receives notifications with the app closed: how each device starts and stops receiving them, when one is sent, what it says and what happens when it fails.

## Requirements

### Requirement: Turned on in each device
Each device SHALL receive notifications only after the user turns them on in it and accepts the request of the system. The app MUST NOT ask for that permission before the user presses the control.

#### Scenario: Turning them on
- **WHEN** the user turns the notifications on in the installed app of the iPhone and accepts
- **THEN** that device receives the next notification, and the other devices do not change

#### Scenario: Opening the app for the first time
- **WHEN** the user opens the app on a new device
- **THEN** the system does not ask for any permission

#### Scenario: Two devices
- **WHEN** the iPhone and the desktop have the notifications on and the review arrives
- **THEN** each one receives one notification

### Requirement: Notification of the review
When the message of the nightly review is stored, the system SHALL send a notification to every device that has them on, without the user or any of their devices taking part. A review without a message MUST NOT send one.

#### Scenario: App closed
- **WHEN** the app is closed on the iPhone and the message of the review is stored
- **THEN** the iPhone shows the notification

#### Scenario: Nothing to review
- **WHEN** the day had no tasks, so its review has no message
- **THEN** no notification is sent

#### Scenario: Before the time
- **WHEN** the clock runs before the chosen time
- **THEN** no notification is sent

### Requirement: Once per review and device
A device MUST NOT receive more than one notification of the same review, even if two runs coincide or one stops halfway. If it is not known whether a notification left, it SHALL be treated as sent.

#### Scenario: Next run of the clock
- **WHEN** the notification was sent at 22:30 and the clock runs again at 22:45
- **THEN** no device receives another one

#### Scenario: Two runs at once
- **WHEN** two runs of the same night coincide
- **THEN** each device receives one notification

#### Scenario: No answer from the push service
- **WHEN** the push service receives the request and does not answer in time
- **THEN** it is not sent again that night

#### Scenario: App opened after the notification
- **WHEN** a device received the notification and the user opens the app in it before the next run
- **THEN** it does not receive another one

#### Scenario: Turned on after the review
- **WHEN** the message of the review was stored at 22:30 and the user turns the notifications on at 22:40
- **THEN** that device receives the first one on the next review

### Requirement: Retry on the same night
If a notification certainly did not leave, the system SHALL try again in the next runs of that night. After midnight it MUST NOT send the one of the previous day.

#### Scenario: Push service not available
- **WHEN** the push service answers at 22:30 that it is not available, and works at 22:45
- **THEN** the device receives the notification then

#### Scenario: All night without service
- **WHEN** every attempt fails until 23:45
- **THEN** there is no notification of that day, and the message is still in the chat

### Requirement: A failure stays isolated
A failure of a notification MUST NOT change the review, its message or the notifications of the other devices. The run SHALL end as failed, so that the hosting shows it.

#### Scenario: One of two devices fails
- **WHEN** the notification of the desktop fails and the one of the iPhone does not
- **THEN** the iPhone receives it, the review and its message are kept, and the run is shown as failed

### Requirement: Devices that no longer exist
When the push service answers that a device no longer receives notifications, the system SHALL forget it. This MUST NOT count as a failure.

#### Scenario: App removed from the phone
- **WHEN** the user removed the app from the iPhone and the push service answers that the device is gone
- **THEN** it is forgotten, and the run does not fail because of it

### Requirement: Device that is off
A notification SHALL be kept for a device without a connection for 12 hours, and discarded afterwards.

#### Scenario: Phone turned on the next morning
- **WHEN** the phone was off at 22:30 and is turned on at 8:00
- **THEN** it receives the notification of the night

#### Scenario: Phone turned on the next afternoon
- **WHEN** the phone was off at 22:30 and is turned on at 15:00 of the next day
- **THEN** it does not receive it

### Requirement: Nothing private in the notification
The notification SHALL have a fixed text in the language that the interface has in that device. It MUST NOT contain tasks, messages or other data of the user.

#### Scenario: Locked phone
- **WHEN** the notification arrives with the phone locked
- **THEN** it says that the review of the day is ready, without naming any task

#### Scenario: Assistant in another language
- **WHEN** the assistant replies in English and the interface of the iPhone is in Spanish
- **THEN** the notification is in Spanish

#### Scenario: Changing the language of the interface
- **WHEN** the user changes the interface to English in a device with notifications
- **THEN** its next notification is in English, and those of the other devices do not change

### Requirement: Pressing the notification
Pressing a notification SHALL open the app, or show it if it was already open, with the chat and the message of the review. An unsent text MUST NOT be lost.

#### Scenario: App closed
- **WHEN** the user presses the notification with the app closed
- **THEN** the app opens with the message of the review in view

#### Scenario: App open behind another window
- **WHEN** the app was open on the desktop since the afternoon, with an unsent text, and the user presses the notification
- **THEN** that window is shown with the message of the review, and the text is still in the field

#### Scenario: Session ended
- **WHEN** the user presses the notification and the session has expired
- **THEN** the login screen is shown

### Requirement: Turned off in each device
The user SHALL be able to turn the notifications of a device off from the settings panel, and signing out SHALL do it too. Signing out MUST work even if turning them off fails.

#### Scenario: Turning them off
- **WHEN** the user turns the notifications off on the desktop
- **THEN** the desktop receives no more, and the iPhone still does

#### Scenario: Signing out
- **WHEN** the user signs out in a device with notifications
- **THEN** that device receives no more

#### Scenario: Signing out without the API
- **WHEN** the user signs out and the API does not respond
- **THEN** the session is closed and that device shows no more notifications

### Requirement: Up to date when opening the app
When the app is opened in a device with notifications, it SHALL register the current data of that device again, without asking anything. If it fails, the app SHALL work as usual.

#### Scenario: The system changed the address of the device
- **WHEN** the system gave the device a new address and the user opens the app
- **THEN** the next notification reaches it

#### Scenario: Without the API
- **WHEN** the user opens the app and the registration fails
- **THEN** no error is shown because of it

### Requirement: Test notification
The user SHALL be able to send a test to the device that they are using, at any time. The app SHALL say whether it was sent, and it MUST NOT count as the notification of a review.

#### Scenario: Test
- **WHEN** the user presses the button of the test
- **THEN** only that device receives a notification, which says that it is a test

#### Scenario: Test before the review
- **WHEN** the user sends a test at 20:00 and the review arrives at 22:30
- **THEN** the device receives the one of the review too

#### Scenario: The device was forgotten
- **WHEN** the user sends a test from a device that the push service no longer knows
- **THEN** the panel shows the notifications as off and says that they have to be turned on again

### Requirement: Protected registration
Registering, removing and testing a device SHALL require the session of the user. The API MUST only accept secure addresses of the known push services, and keys with the right format.

#### Scenario: Without a session
- **WHEN** somebody without a session tries to register a device
- **THEN** the response has status 401 and nothing is stored

#### Scenario: Another address
- **WHEN** a device is registered with an address of another server, or of the private network
- **THEN** the response has status 422 and the API never sends a request to it

#### Scenario: The script without a session
- **WHEN** somebody without a session requests the script that shows the notifications
- **THEN** they receive it, and it has no data of the user

### Requirement: Private log of the notifications
The log SHALL say how many notifications were sent and how the others failed. It MUST NOT contain the address or the keys of a device.

#### Scenario: Rejected notification
- **WHEN** the push service rejects a notification
- **THEN** the log has the status of the answer, without the address of the device

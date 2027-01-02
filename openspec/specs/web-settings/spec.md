# web-settings Specification

## Purpose
Defines the panel where the user sees and changes the preferences of the app in this browser and those of the assistant, which are shared by every device.

## Requirements

### Requirement: Settings panel
A button of the bar SHALL open a panel with the settings, on the phone and on the desktop, over the current screen. Closing it SHALL return the focus to the button. A reply being written and an unsent text MUST NOT be lost.

#### Scenario: Opening during a reply
- **WHEN** the user opens and closes the panel while a reply is being written
- **THEN** the reply was not interrupted and the unsent text is still in the field

#### Scenario: Keyboard
- **WHEN** the user opens the panel with the keyboard and presses Escape
- **THEN** the panel closes and the focus is on its button

### Requirement: Two groups
The panel SHALL tell apart the settings of the app, which only affect this browser (theme, language of the interface and notifications), and those of the assistant, which affect every device (language, practice mode, level, casualness and time of the nightly review). It SHALL also have the button to sign out.

#### Scenario: Opening the panel
- **WHEN** the user opens the panel
- **THEN** both groups are shown with their current values, and it says which one applies to every device

### Requirement: Practice only when it applies
The practice mode SHALL only be offered when the assistant does not reply in Spanish, and the level only when the practice mode is on. If the language has no level, the panel SHALL ask to choose one.

#### Scenario: Assistant in Spanish
- **WHEN** the assistant replies in Spanish
- **THEN** the panel does not show the practice mode or the level

#### Scenario: Language without a level
- **WHEN** the practice mode is on and the user changes from English to French, which has no level
- **THEN** no level is selected and the panel says that there are no corrections until one is chosen

### Requirement: Changes of the assistant
Each setting of the assistant SHALL be saved when it is changed, without another button, and SHALL affect the next message. The panel SHALL read the current values each time that it opens.

#### Scenario: Changing the casualness
- **WHEN** the user chooses formal and then sends a message
- **THEN** the reply is formal

#### Scenario: Changed by talking
- **WHEN** the user asks the assistant to speak in English and then opens the panel
- **THEN** the panel shows English

### Requirement: Failures of the panel
If the settings of the assistant cannot be read, the panel SHALL say so and offer to try again, while those of the app keep working. If a change is not saved, the control SHALL show the previous value and the panel SHALL say so. An expired session SHALL offer to sign in.

#### Scenario: Not loaded
- **WHEN** the API does not respond and the user opens the panel
- **THEN** the theme and the language of the interface can be changed, and the group of the assistant offers to try again

#### Scenario: Not saved
- **WHEN** the user chooses formal and the API does not respond
- **THEN** buddy is selected again and the panel says that the change was not saved

#### Scenario: Expired session
- **WHEN** the session has ended and the user changes a setting of the assistant
- **THEN** the panel says so and offers to sign in

### Requirement: Time of the review in the panel
The panel SHALL show the time of the nightly review among the settings of the assistant, with only the allowed times to choose from, and SHALL say that it can arrive some minutes later.

#### Scenario: Choosing a time
- **WHEN** the user chooses 21:00
- **THEN** it is saved without another button, and it is shown the next time that the panel opens

#### Scenario: Not saved
- **WHEN** the user chooses 21:00 and the API does not respond
- **THEN** the previous time is selected again and the panel says that the change was not saved

### Requirement: Notifications in the panel
The panel SHALL show whether the notifications are on in this device, with a control to change it and, when they are on, a button to send a test. If they cannot be turned on, it SHALL say why and what to do. A failure SHALL leave the control as it was and say so.

#### Scenario: Turned on
- **WHEN** the user turns them on, accepts and opens the panel again
- **THEN** they are shown as on, with the button of the test

#### Scenario: iPhone without installing the app
- **WHEN** the user opens the panel in the browser of the iPhone, where notifications are not available
- **THEN** it says that the app has to be added to the home screen, and there is no control to press

#### Scenario: Permission denied
- **WHEN** the user has denied the permission in this device
- **THEN** the panel says that it has to be changed in the settings of the system or the browser

#### Scenario: Not registered
- **WHEN** the user accepts the permission and the API does not respond
- **THEN** they are shown as off and the panel says that they could not be turned on

### Requirement: Tabs of the panel
The panel SHALL have three tabs: the settings, shown first each time that it opens, what the assistant remembers of the user, and the phrases. They SHALL work with the keyboard and tell assistive technology which one is selected.

#### Scenario: Changing the tab
- **WHEN** the user opens the panel and chooses the tab of the memories
- **THEN** the memories replace the settings inside the panel, which stays open

#### Scenario: Keyboard
- **WHEN** the focus is on the selected tab and the user presses an arrow key
- **THEN** the next tab in that direction is selected and has the focus, and after the last one comes the first

# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Two groups
The panel SHALL tell apart the settings of the app, which only affect this browser (theme, language of the interface and notifications), and those of the assistant, which affect every device (language, practice mode, level, casualness and time of the nightly review). It SHALL also have the button to sign out.

#### Scenario: Opening the panel
- **WHEN** the user opens the panel
- **THEN** both groups are shown with their current values, and it says which one applies to every device

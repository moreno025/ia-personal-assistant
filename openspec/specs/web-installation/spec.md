# web-installation Specification

## Purpose
Defines the web app as an installed app on the phone and the desktop: how it is identified, how it uses the screen and how the user gets a new version.

## Requirements

### Requirement: Installable
The user SHALL be able to install the app on the phone and on the desktop. Once installed, it SHALL open the home without the bars of the browser.

#### Scenario: On an iPhone
- **WHEN** the user adds the app to the home screen and opens it from there
- **THEN** it opens on the whole screen, and after signing in the chat is shown

#### Scenario: On the desktop
- **WHEN** the user installs the app from the browser of the desktop
- **THEN** it opens in its own window

#### Scenario: Opening it again
- **WHEN** the user closes the installed app and opens it the next day
- **THEN** the conversation is shown without signing in again, unless the session has expired

### Requirement: Own identity
The installed app SHALL have an original icon, legible at the size of the home screen, and the name of the app in the language of the interface at the moment of installing it. The name and the icon MUST NOT contain data of the user.

#### Scenario: Installing in Spanish
- **WHEN** the user installs the app with the interface in Spanish
- **THEN** the home screen shows the koi and the name "Asistente"

#### Scenario: Icon cut by the system
- **WHEN** the system cuts the icon as a circle
- **THEN** the koi is still complete

### Requirement: Whole screen
In the installed app, nothing that can be read or pressed SHALL be under the status bar, the camera or the home indicator. The color around the app SHALL match the chosen theme.

#### Scenario: Phone with rounded corners
- **WHEN** the user opens the installed app on a phone with a camera in the screen and a home indicator
- **THEN** the settings button, the field to write and the tabs are completely visible and can be pressed

#### Scenario: Dark theme
- **WHEN** the user has chosen Snow
- **THEN** there are no light bands around the app

### Requirement: Notice of a new version
When the user returns to an open app and a newer version is published, the app SHALL say so and offer to update. It MUST NOT reload on its own, and the text being written SHALL be kept after updating.

#### Scenario: Returning after an update
- **WHEN** a version is published while the app is in the background and the user returns to it
- **THEN** a notice offers to update, and the app can still be used

#### Scenario: Updating
- **WHEN** the user has an unsent text and presses the button to update
- **THEN** the new version opens with the text in the field

#### Scenario: Same version
- **WHEN** the user returns and there is no other version
- **THEN** no notice is shown

#### Scenario: Without a connection
- **WHEN** the user returns without a connection
- **THEN** no notice of a new version is shown

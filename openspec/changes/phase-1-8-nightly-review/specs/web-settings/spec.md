# Spec Delta

## ADDED Requirements

### Requirement: Time of the review in the panel
The panel SHALL show the time of the nightly review among the settings of the assistant, with only the allowed times to choose from, and SHALL say that it can arrive some minutes later.

#### Scenario: Choosing a time
- **WHEN** the user chooses 21:00
- **THEN** it is saved without another button, and it is shown the next time that the panel opens

#### Scenario: Not saved
- **WHEN** the user chooses 21:00 and the API does not respond
- **THEN** the previous time is selected again and the panel says that the change was not saved

## MODIFIED Requirements

### Requirement: Two groups
The panel SHALL tell apart the settings of the app, which only affect this browser (theme and language of the interface), and those of the assistant, which affect every device (language, practice mode, level, casualness and time of the nightly review). It SHALL also have the button to sign out.

#### Scenario: Opening the panel
- **WHEN** the user opens the panel
- **THEN** both groups are shown with their current values, and it says which one applies to every device

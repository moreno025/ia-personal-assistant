# Spec Delta

## ADDED Requirements

### Requirement: Tabs of the panel
The panel SHALL have two tabs: the settings, shown first each time that it opens, and what the assistant remembers of the user. They SHALL work with the keyboard and tell assistive technology which one is selected.

#### Scenario: Changing the tab
- **WHEN** the user opens the panel and chooses the tab of the memories
- **THEN** the memories replace the settings inside the panel, which stays open

#### Scenario: Keyboard
- **WHEN** the focus is on the selected tab and the user presses an arrow key
- **THEN** the other tab is selected and has the focus

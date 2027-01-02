# Spec Delta

## MODIFIED Requirements

### Requirement: Tabs of the panel
The panel SHALL have three tabs: the settings, shown first each time that it opens, what the assistant remembers of the user, and the phrases. They SHALL work with the keyboard and tell assistive technology which one is selected.

#### Scenario: Changing the tab
- **WHEN** the user opens the panel and chooses the tab of the memories
- **THEN** the memories replace the settings inside the panel, which stays open

#### Scenario: Keyboard
- **WHEN** the focus is on the selected tab and the user presses an arrow key
- **THEN** the next tab in that direction is selected and has the focus, and after the last one comes the first

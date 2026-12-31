# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Interface in Spanish`
- TO: `### Requirement: Language of the interface`

## ADDED Requirements

### Requirement: Language remembered in the browser
The language of the interface SHALL be remembered in that browser, also for the login screen. Changing it MUST NOT interrupt a reply or lose an unsent text.

#### Scenario: Reloading
- **WHEN** the user chooses English and reloads the page
- **THEN** the page appears in English from the first moment, without showing Spanish before

#### Scenario: After signing out
- **WHEN** the user chose English and signs out
- **THEN** the login screen is in English

#### Scenario: Changing it during a reply
- **WHEN** the user changes the language while a reply is being written
- **THEN** the texts of the app change and the reply continues

#### Scenario: Unknown value
- **WHEN** the browser has stored a language that does not exist
- **THEN** the interface is in Spanish

## MODIFIED Requirements

### Requirement: Two themes
The user SHALL be able to choose, in the settings panel, between the themes Pond ("Estanque"), light, and Snow ("Nieve"), dark. The first one is the default, and the choice SHALL be remembered in that browser.

#### Scenario: Changing the theme
- **WHEN** the user chooses Snow and reloads the page
- **THEN** the page appears in Snow from the first moment, without showing Pond before

### Requirement: Greeting
The greeting SHALL depend on the time of the device: morning, afternoon or night. It SHALL be in the language of the interface.

#### Scenario: In the afternoon
- **WHEN** it is 17:00 in the device
- **THEN** the greeting is "Buenas tardes", or "Good afternoon" with the interface in English

### Requirement: Language of the interface
The user SHALL be able to choose between Spanish, the default one, and English. Every text of the interface SHALL be in that language, including errors, dates, texts for screen readers and those that the buttons send, and the page SHALL declare it. The language of the interface and the one of the assistant MUST NOT change each other.

#### Scenario: Error of the API
- **WHEN** the API answers with an error, whose text is in English and written for developers
- **THEN** the app shows its own text in the language of the interface

#### Scenario: Conversation in another language
- **WHEN** the user asks the assistant to reply in English
- **THEN** the replies are in English and the interface stays in Spanish

#### Scenario: Interface in English
- **WHEN** the user chooses English for the interface and the assistant replies in Spanish
- **THEN** every text and date of the app is in English, and the messages and the titles of the tasks do not change

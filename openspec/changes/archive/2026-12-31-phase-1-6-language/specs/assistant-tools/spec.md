# Spec Delta

## ADDED Requirements

### Requirement: Change the settings
The assistant SHALL be able to change its settings, following the rules of `assistant-settings`, only when the user asks for a lasting change. It does not need a confirmation. The reply that tells the change SHALL already follow it.

#### Scenario: Lasting change
- **WHEN** the user says "Háblame en inglés a partir de ahora"
- **THEN** the language is saved and the reply is in English

#### Scenario: Casualness
- **WHEN** the user says "Trátame de usted"
- **THEN** the casualness is formal and the other settings do not change

#### Scenario: The user writes in another language
- **WHEN** the language is Spanish and the user writes a message in English without asking for a change
- **THEN** no setting changes

### Requirement: Settings out of reach of the assistant
The assistant SHALL say that it cannot change the language of the interface or the theme, and that they are in the settings panel of the app. It MUST NOT change its own settings instead.

#### Scenario: Language of the app
- **WHEN** the user says "Pon la aplicación en inglés"
- **THEN** no setting changes and the reply says where to do it

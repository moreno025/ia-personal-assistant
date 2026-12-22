# Spec Delta

## ADDED Requirements

### Requirement: Time zone configuration
The API SHALL require `TIME_ZONE`, the name of a time zone in the IANA database, such as `Europe/Madrid`. It MUST NOT start if it is missing, empty or unknown. It SHALL work on systems that do not include that database.

#### Scenario: Unknown time zone
- **WHEN** the API starts with `TIME_ZONE=Europe/Nowhere`
- **THEN** startup fails with an error that names `time_zone` and does not contain that value

#### Scenario: Example file
- **WHEN** a developer copies `api/.env.example`
- **THEN** `TIME_ZONE` is already `Europe/Madrid`

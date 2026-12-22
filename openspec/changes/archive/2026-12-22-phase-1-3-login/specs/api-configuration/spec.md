# Spec Delta

## MODIFIED Requirements

### Requirement: User configuration
The API SHALL require `USER_ID`, the identifier of the only user in Supabase, which is a UUID. It decides both whose data the API uses and whose session it accepts. The API MUST NOT start if it is missing or has another format.

#### Scenario: Wrong format
- **WHEN** the API starts with `USER_ID=me`
- **THEN** startup fails with an error that names `user_id` and does not contain that value

#### Scenario: Example file
- **WHEN** a developer copies `api/.env.example`
- **THEN** `SUPABASE_URL` and `USER_ID` already have the values of the local database, and the secret key is empty

#### Scenario: Changing the user
- **WHEN** `USER_ID` changes to another user and the API restarts
- **THEN** the API accepts only the sessions of that user and uses only their data

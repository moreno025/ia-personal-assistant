# Spec Delta

## ADDED Requirements

### Requirement: Database configuration
The API SHALL require `SUPABASE_URL`, the address of the Supabase project, and `SUPABASE_SECRET_KEY`, its secret key. It MUST NOT start if either is missing or empty. The address MUST use HTTPS unless it is the local machine, so that the key is never sent unencrypted over a network.

#### Scenario: Missing key
- **WHEN** the API starts and `SUPABASE_SECRET_KEY` is missing or empty
- **THEN** startup fails with an error that names `supabase_secret_key`

#### Scenario: Unencrypted address
- **WHEN** the API starts with `SUPABASE_URL=http://example.com`
- **THEN** startup fails with an error that names `supabase_url` and does not contain that value

#### Scenario: Local database
- **WHEN** the API starts with `SUPABASE_URL=http://127.0.0.1:54321`
- **THEN** the address is accepted

#### Scenario: Changing the database
- **WHEN** the three variables of the database change to those of the hosted project and the API restarts
- **THEN** it uses the hosted data, without code changes

### Requirement: User configuration
The API SHALL require `USER_ID`, the identifier of the only user in Supabase, which is a UUID. It MUST NOT start if it is missing or has another format.

#### Scenario: Wrong format
- **WHEN** the API starts with `USER_ID=me`
- **THEN** startup fails with an error that names `user_id` and does not contain that value

#### Scenario: Example file
- **WHEN** a developer copies `api/.env.example`
- **THEN** `SUPABASE_URL` and `USER_ID` already have the values of the local database, and the secret key is empty

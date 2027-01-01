# api-configuration Specification

## Purpose
Defines how the API receives its configuration from the environment, how it reacts when that configuration is wrong, and how secrets stay out of the repository and the logs.

## Requirements

### Requirement: Configuration comes from the environment
The API SHALL read its configuration from environment variables and, if it exists, from the file `api/.env`. An environment variable SHALL take precedence over the same variable in the file.

#### Scenario: Value from the file
- **WHEN** `APP_ENV` is only defined in `api/.env`
- **THEN** the API uses that value, whatever folder it is started from

#### Scenario: Value in both places
- **WHEN** `APP_ENV` is defined in the environment and in `api/.env` with different values
- **THEN** the API uses the value from the environment

### Requirement: Invalid configuration prevents startup
The API MUST NOT start if a required variable is missing or has a value that is not allowed. The error SHALL name the variable. `APP_ENV` is required and only accepts `development` or `production`.

#### Scenario: Missing variable
- **WHEN** the API starts and `APP_ENV` is not defined anywhere
- **THEN** startup fails with an error that names `app_env`

#### Scenario: Value not allowed
- **WHEN** the API starts with `APP_ENV=test`
- **THEN** startup fails with an error that names `app_env` and lists the allowed values

### Requirement: Configuration errors do not reveal values
Configuration errors MUST NOT include the values that were received, because some of them can be secrets.

#### Scenario: Rejected value
- **WHEN** startup fails because a variable has a value that is not allowed
- **THEN** the error does not contain that value

### Requirement: Documented variables without secrets
The repository SHALL contain `api/.env.example` with every variable the API uses and no secrets: variables that hold a secret are empty. Git MUST ignore `api/.env`.

#### Scenario: Preparing a new machine
- **WHEN** a developer copies `api/.env.example` to `api/.env` and fills in the empty variables
- **THEN** the API starts in `development`

#### Scenario: Secrets not filled in
- **WHEN** a developer copies `api/.env.example` to `api/.env` without changing it
- **THEN** startup fails with an error that names the empty variables

#### Scenario: Local file stays out of Git
- **WHEN** `api/.env` exists
- **THEN** Git does not list it as a file to add

### Requirement: Interactive documentation only in development
The API SHALL serve its interactive documentation and its OpenAPI schema when `APP_ENV` is `development`, and MUST respond 404 to both when it is `production`.

#### Scenario: Development
- **WHEN** `APP_ENV` is `development` and a client requests `/docs`
- **THEN** the response has status 200

#### Scenario: Production
- **WHEN** `APP_ENV` is `production` and a client requests `/docs`, `/redoc` or `/openapi.json`
- **THEN** each response has status 404

### Requirement: Model configuration
The API SHALL require `ANTHROPIC_API_KEY`, the key of the model provider, and `CHAT_MODEL`, the identifier of the model that replies. It MUST NOT start if either is missing or empty.

#### Scenario: Missing key
- **WHEN** the API starts and `ANTHROPIC_API_KEY` is missing or empty
- **THEN** startup fails with an error that names `anthropic_api_key`

#### Scenario: Missing model
- **WHEN** the API starts and `CHAT_MODEL` is missing or empty
- **THEN** startup fails with an error that names `chat_model`

#### Scenario: Changing the model
- **WHEN** `CHAT_MODEL` changes to another model of the same provider and the API restarts
- **THEN** the next messages are answered by that model, without code changes

### Requirement: The key only goes to its provider
The API MUST send the key only to the official address of the provider, even if the environment contains variables of the provider's tools that point to another one.

#### Scenario: Another address in the environment
- **WHEN** the environment defines `ANTHROPIC_BASE_URL` with another address and a message is sent
- **THEN** the request goes to the official address

### Requirement: Time zone configuration
The API SHALL require `TIME_ZONE`, the name of a time zone in the IANA database, such as `Europe/Madrid`. It MUST NOT start if it is missing, empty or unknown. It SHALL work on systems that do not include that database.

#### Scenario: Unknown time zone
- **WHEN** the API starts with `TIME_ZONE=Europe/Nowhere`
- **THEN** startup fails with an error that names `time_zone` and does not contain that value

#### Scenario: Example file
- **WHEN** a developer copies `api/.env.example`
- **THEN** `TIME_ZONE` is already `Europe/Madrid`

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

### Requirement: Notification configuration
The API SHALL require `VAPID_PRIVATE_KEY`, the secret key that signs the notifications, and `VAPID_CONTACT`, the `mailto:` or `https://` address that the push services receive to contact the owner. It MUST NOT start if either is missing or has another format.

#### Scenario: Missing key
- **WHEN** the API starts and `VAPID_PRIVATE_KEY` is missing or empty
- **THEN** startup fails with an error that names `vapid_private_key`

#### Scenario: Wrong key
- **WHEN** the API starts with a `VAPID_PRIVATE_KEY` that is not a private key of that kind
- **THEN** startup fails with an error that names `vapid_private_key` and does not contain that value

#### Scenario: Wrong contact
- **WHEN** the API starts with `VAPID_CONTACT=me`
- **THEN** startup fails with an error that names `vapid_contact` and does not contain that value

#### Scenario: Public key
- **WHEN** a device of the user turns the notifications on
- **THEN** it receives the public key that belongs to that private key, without another variable

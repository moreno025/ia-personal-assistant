# access-control Specification

## Purpose
Defines who can use the API, how it checks the session of whoever calls it, and what it answers when that session is missing, not valid or belongs to someone else.

## Requirements

### Requirement: Session required
Every endpoint except `GET /health` SHALL require an access token issued by the Supabase project, in the header `Authorization: Bearer <token>`. Without one, the API MUST respond with status 401 and the header `WWW-Authenticate: Bearer`, and MUST NOT read data or call the model.

#### Scenario: No token
- **WHEN** a client sends a valid message to `POST /chat` without the `Authorization` header
- **THEN** the response has status 401, the model is not called and no message is stored

#### Scenario: Another authentication scheme
- **WHEN** the header is `Authorization: Basic abc`
- **THEN** the response has status 401

#### Scenario: Token in the address
- **WHEN** a valid token is sent only as a parameter of the address
- **THEN** the response has status 401

#### Scenario: Health without a session
- **WHEN** a client sends `GET /health` without a token
- **THEN** the response has status 200

### Requirement: Protected by default
The project checks SHALL fail if an endpoint other than `GET /health` answers without a session. The interactive documentation, which exists only in development, is not an endpoint of the application.

#### Scenario: New endpoint without protection
- **WHEN** a developer adds an endpoint and forgets to protect it
- **THEN** the project checks fail and name it

### Requirement: Only authentic and current tokens
The API MUST accept a token only if it was signed with a current key of the configured Supabase project, was issued by that project for a signed-in user, and has not expired, with a margin of 10 seconds between clocks. The token MUST NOT decide how it is verified. Any other token SHALL receive status 401.

#### Scenario: Expired
- **WHEN** the token expired one minute ago
- **THEN** the response has status 401

#### Scenario: Changed content
- **WHEN** the user in a valid token is replaced without signing it again
- **THEN** the response has status 401

#### Scenario: Another project
- **WHEN** the token was issued by another Supabase project
- **THEN** the response has status 401

#### Scenario: Unsigned or signed with another method
- **WHEN** the token declares that it has no signature, or one based on a shared secret
- **THEN** the response has status 401

#### Scenario: Missing data
- **WHEN** a correctly signed token has no user or no expiry
- **THEN** the response has status 401

### Requirement: Only the authorized user
The API MUST accept only the user configured in `USER_ID`. A valid token of any other user SHALL receive status 403, and the API MUST NOT read data or call the model.

#### Scenario: Authorized user
- **WHEN** the authorized user sends a message with a valid token
- **THEN** the message is answered

#### Scenario: Another user of the same project
- **WHEN** another user sends a message with a valid token
- **THEN** the response has status 403, the model is not called and no message is stored

### Requirement: Failures do not open the door
If a token cannot be verified because the public keys are not available, the API MUST respond with status 503 and MUST NOT accept the request. While it still has recent keys, it SHALL keep verifying tokens without requesting them again.

#### Scenario: Keys out of reach
- **WHEN** the API has just started, Supabase does not respond and a client sends a token
- **THEN** the response has status 503 and the model is not called

#### Scenario: Short interruption
- **WHEN** Supabase stops responding one minute after the keys were obtained
- **THEN** a valid token is still accepted

#### Scenario: New signing key
- **WHEN** the project starts signing with a new key
- **THEN** its tokens are accepted without restarting the API, after a few minutes at most

### Requirement: Rejections reveal nothing
The response to a rejected request MUST NOT say why the token is not valid or which user is authorized. The log SHALL contain the kind of rejection, and MUST NOT contain the token, its content or the identifier of any user.

#### Scenario: Different causes, same answer
- **WHEN** one client sends an expired token and another one sends a forged token
- **THEN** both receive the same response

#### Scenario: Log of a rejection
- **WHEN** a token is rejected
- **THEN** the log contains the kind of rejection, but not the token or its user

### Requirement: Token for development
The repository SHALL include a command that asks for the email and password of the account and shows an access token of the configured Supabase project. The password MUST NOT be shown while typing, accepted as an argument or stored.

#### Scenario: Correct credentials
- **WHEN** a developer enters the credentials of the invented local user
- **THEN** the command shows a token that `POST /chat` accepts

#### Scenario: Wrong credentials
- **WHEN** the password is wrong
- **THEN** the command ends with an error that does not contain the password or any key

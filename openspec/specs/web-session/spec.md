# web-session Specification

## Purpose
Defines how the only user enters and leaves the web app, how the session stays open without effort, and which secrets never reach the code of the page.

## Requirements

### Requirement: Nothing is visible without a session
Without a session, the web app SHALL only show the login screen, with no data of the user.

#### Scenario: Opening the app without a session
- **WHEN** somebody without a session opens any page of the app
- **THEN** the login screen is shown

#### Scenario: Requesting data without a session
- **WHEN** somebody without a session requests the messages from the web app
- **THEN** the response has status 401 and no data

### Requirement: Sign in
The user SHALL sign in with email and password. A failed attempt MUST NOT tell which of the two is wrong, and SHALL be told apart from a service that does not respond.

#### Scenario: Correct credentials
- **WHEN** the user enters the correct email and password
- **THEN** the chat opens with the stored conversation

#### Scenario: Wrong credentials
- **WHEN** the email or the password is wrong
- **THEN** the screen says that the email or the password is not correct, and keeps the email

#### Scenario: Service not available
- **WHEN** the login service does not respond
- **THEN** the screen says that it is not possible to sign in right now, and not that the password is wrong

#### Scenario: Account that is not allowed
- **WHEN** another account signs in and the API rejects it
- **THEN** its session is closed and the login screen says that this account cannot enter

### Requirement: The session renews itself
While the user keeps using the app, the session SHALL be renewed without asking for the password. A temporary failure while renewing it MUST NOT close it.

#### Scenario: Coming back after an hour
- **WHEN** the access token has expired but the session is still open and the user sends a message
- **THEN** the message is answered without signing in again

#### Scenario: No connection with the login service
- **WHEN** the session has to be renewed and the login service does not respond
- **THEN** the app says that it is not available and the session is still there when the service returns

### Requirement: Sign out
The user SHALL be able to sign out from the settings panel. The session of that browser SHALL be closed and its unsent text deleted.

#### Scenario: Signing out
- **WHEN** the user signs out and goes back with the browser
- **THEN** the login screen is shown and there is no unsent text

### Requirement: Tokens out of reach of the page
The access and refresh tokens SHALL be kept in cookies that the code of the page cannot read. The page, its code and its addresses MUST NOT contain them, nor the address of the API.

#### Scenario: Code of the page looks for the session
- **WHEN** code that runs in the page reads its cookies and its storage
- **THEN** it does not find any token

### Requirement: Requests only from the app itself
The web app MUST reject a request that changes something or sends a message when it comes from another site.

#### Scenario: Another site sends a message
- **WHEN** a page of another site makes the browser of the user send a message to the app
- **THEN** it is rejected and the API is not called

### Requirement: Safe configuration
The web app MUST NOT start if a variable is missing or not valid, and the error SHALL name it without its value. If the hosting provides the address of the API, it is checked while the app runs: without it, the app SHALL answer that it is not available and the log SHALL name it. That address MUST use HTTPS, except in the local machine or the private connection of the hosting. The secret key of the database MUST NOT be used by the web app.

#### Scenario: Missing variable
- **WHEN** the web app starts outside the hosting without the address of the API
- **THEN** it does not start and the error names that variable

#### Scenario: Secret key by mistake
- **WHEN** the variable of the public key contains a secret key
- **THEN** it does not start, and the error does not show the key

#### Scenario: Building in the hosting
- **WHEN** the web app is built in the hosting without the address of the API
- **THEN** the build finishes

#### Scenario: Private connection missing
- **WHEN** the published web app runs without the address of the API and the user sends a message
- **THEN** the chat says that the assistant is not available, and the log names the variable

### Requirement: Not indexed or embedded
Every page SHALL ask search engines not to index it, and MUST NOT be shown inside pages of other sites.

#### Scenario: Login screen
- **WHEN** a search engine requests the login screen
- **THEN** the response asks not to be indexed

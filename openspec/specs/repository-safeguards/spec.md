# repository-safeguards Specification

## Purpose
Protects the secrets, the stored data and the checks of a public repository with barriers that run on their own, instead of depending on written instructions.

## Requirements

### Requirement: Commits with secrets are rejected
In a configured copy of the repository, a commit whose changes contain a secret SHALL be rejected before it is created. The message MUST say the file and the line without showing the secret.

#### Scenario: Key of a known provider
- **WHEN** a staged file contains a key with the format of Anthropic or a secret key of Supabase
- **THEN** the commit is not created and the message gives the file and the line, with the value hidden

#### Scenario: Private key of the notifications
- **WHEN** a staged file gives `VAPID_PRIVATE_KEY` a value with the format of a real key
- **THEN** the commit is not created

#### Scenario: Example without secrets
- **WHEN** the staged changes only contain the names of the variables or the invented values of the examples and the tests
- **THEN** the commit is created

### Requirement: Real environment files are never stored
A file named `.env`, or `.env.` followed by anything except `example`, SHALL be rejected in the commit and in the checks of the project, even if it contains no secret.

#### Scenario: Forced file
- **WHEN** `api/.env` is added ignoring `.gitignore` and a commit is attempted
- **THEN** the commit is not created

#### Scenario: Example file
- **WHEN** `api/.env.example` is changed and a commit is attempted
- **THEN** the name of the file does not prevent the commit

### Requirement: The check of secrets cannot be missing in silence
The commit SHALL be rejected if the tool that looks for secrets is not installed. The checks of the project SHALL fail on a computer where the check of the commits is not turned on.

#### Scenario: Tool not installed
- **WHEN** a commit is attempted without the tool
- **THEN** the commit is not created and the message says how to install it

#### Scenario: Copy without configuring
- **WHEN** the checks of the project run on a computer whose copy has not turned on the check of the commits
- **THEN** they fail and show the command that turns it on

### Requirement: GitHub looks for secrets in the whole history
Every pull request and every change of `main` SHALL be checked for secrets in all its commits, and a pull request with a secret MUST NOT be accepted in `main`.

#### Scenario: Secret removed in a later commit
- **WHEN** a pull request adds a secret in one commit and removes it in the next one
- **THEN** the check fails

### Requirement: The coding agent does not reach a database
The coding agent SHALL be prevented from using the connectors of Supabase and Neon, the database clients, and the commands that query, change or delete a local or hosted database. The reason MUST tell it to give the command to the user.

#### Scenario: Connector
- **WHEN** the agent tries to run SQL with the connector of Supabase or Neon
- **THEN** the tool is not available or the call is denied

#### Scenario: Command that deletes the local data
- **WHEN** the agent tries to run `npx supabase@3.7.0 db reset`, also inside a longer command
- **THEN** the command does not run and the agent receives the reason

#### Scenario: Database client
- **WHEN** the agent tries to run `psql`, directly or inside a container
- **THEN** the command does not run

#### Scenario: Command that only creates a file
- **WHEN** the agent runs `npx supabase@3.7.0 migration new NAME`
- **THEN** the command is not blocked

### Requirement: The coding agent does not open environment files
The coding agent SHALL be prevented from reading, searching, writing or naming in a command a real `.env` file. The example files MUST stay available.

#### Scenario: Script that opens the file
- **WHEN** the agent tries to run a command with code that names `api/.env`
- **THEN** the command does not run

#### Scenario: Another environment
- **WHEN** the agent tries to read `web/.env.production`
- **THEN** the call is denied

#### Scenario: Similar text
- **WHEN** the agent runs a command that contains `process.env.API_URL` or `api/.env.example`
- **THEN** the command is not blocked

### Requirement: The coding agent does not turn off the protections
The coding agent SHALL be prevented from skipping the check of a commit or changing where Git looks for it. Changing the files of the protections SHALL need the confirmation of the user.

#### Scenario: Commit without check
- **WHEN** the agent tries to run `git commit --no-verify` or `git commit -n`
- **THEN** the command does not run

#### Scenario: Reading where Git looks for the check
- **WHEN** the agent runs the command that only reads that option
- **THEN** the command is not blocked

#### Scenario: Change of the permissions
- **WHEN** the agent tries to edit the file with its permissions
- **THEN** the user is asked first

### Requirement: A failure of the guard blocks the action
If the guard of the coding agent cannot start, fails or does not understand what it receives, the action SHALL be blocked.

#### Scenario: Guard that cannot start
- **WHEN** the program that runs the guard is missing and the agent tries to run a command
- **THEN** the command does not run

#### Scenario: Unreadable input
- **WHEN** the guard receives something that is not a valid request
- **THEN** it answers that the action is blocked

### Requirement: Destructive migrations need a written reason
The checks of the project SHALL fail if a migration deletes a table, a schema, a column or rows without a condition, updates rows without a condition, empties a table or turns off the access rules, unless the statement has a comment with its reason.

#### Scenario: Table deleted without a reason
- **WHEN** a migration contains `drop table public.tasks;`
- **THEN** the checks fail and show the file, the line and how to write the reason

#### Scenario: Written reason
- **WHEN** the statement has `-- destructive: REASON` in the line above, with a reason
- **THEN** the checks accept it

#### Scenario: Empty reason
- **WHEN** the comment has no text after the colon
- **THEN** the checks fail

#### Scenario: Harmless uses of the same words
- **WHEN** a migration contains `on delete cascade`, `grant delete`, `drop constraint`, or those words in a comment or in a text
- **THEN** the checks accept it

### Requirement: Every agent receives the same instructions
The common instructions of the project SHALL be in one file that the coding agents read, without a second copy.

#### Scenario: Claude Code
- **WHEN** a session of Claude Code starts in the repository
- **THEN** it loads the common instructions

### Requirement: Commits with private words are rejected
In a configured copy of the repository, a commit SHALL be rejected if its files, their names or its message contain a word or phrase of the private list of the user, without distinguishing capital letters. The list MUST NOT be stored in Git.

#### Scenario: Private word in a file
- **WHEN** a file of the commit contains an email address of the list
- **THEN** the commit is not created and the message gives the file and the line, without showing the text

#### Scenario: Private word in the message
- **WHEN** the message of the commit contains a phrase of the list with other capital letters
- **THEN** the commit is not created

#### Scenario: Missing or empty list
- **WHEN** a commit is attempted and the list does not exist or has no words
- **THEN** the commit is not created and the message says where it is explained

# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

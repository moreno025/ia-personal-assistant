# Spec Delta

## ADDED Requirements

### Requirement: A session does not open the database
A session SHALL only be useful through the API. A real access token, even that of the authorized user, MUST NOT read or change any table when it is sent directly to the data service of Supabase.

#### Scenario: Going around the API
- **WHEN** the authorized user signs in and requests or changes `tasks` or `messages` directly in Supabase, with their token and the public key
- **THEN** every request is rejected and no data changes

### Requirement: Invented credentials stay local
The password of the invented user is public, so that user MUST exist only in the local database. The hosted project SHALL contain only the account of the authorized user, and sign-up MUST be disabled in both.

#### Scenario: Users of the hosted project
- **WHEN** the users of the hosted project are listed
- **THEN** only the account created by hand appears

#### Scenario: Sign-up
- **WHEN** someone tries to create an account with the public key
- **THEN** the request is rejected

### Requirement: Preparing the local user keeps the data
Preparing the invented user SHALL be repeatable: doing it again on an existing local database MUST leave the user able to sign in, without duplicating them or deleting tasks or messages.

#### Scenario: Existing local database
- **WHEN** the seed runs on a local database that already has the user and some tasks
- **THEN** the user can sign in and the tasks are still there

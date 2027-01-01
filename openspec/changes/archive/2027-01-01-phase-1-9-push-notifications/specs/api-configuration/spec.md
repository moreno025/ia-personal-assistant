# Spec Delta

## ADDED Requirements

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

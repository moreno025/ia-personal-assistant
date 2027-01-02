# user-memory Specification

## Purpose
Defines what the assistant remembers of the user between conversations, when it saves, corrects, uses and deletes it, and how the user stays in control of it.

## Requirements

### Requirement: What is remembered
A memory SHALL have a kind, a text and, if the user gave it, the reason in their own words. The kind is a taste, a concern, something that the user wants to do, or another fact about them. The text and the reason together MUST NOT be blank or have more than 200 characters.

#### Scenario: Wish with its reason
- **WHEN** the user says "Algún día quiero ir a Japón, porque de pequeño lo soñaba con mi abuelo"
- **THEN** there is a memory of something that they want to do, with that reason in their words

#### Scenario: Reason not given
- **WHEN** the user says "Me encanta el café solo" without a reason
- **THEN** the memory has no reason and the assistant does not invent one

#### Scenario: Too long
- **WHEN** the text has 150 characters and the reason 51
- **THEN** nothing is saved and the model receives the limit

### Requirement: Saved without asking
The assistant SHALL save on its own the lasting tastes, concerns and wishes that the user tells in the new message. It MUST NOT save what is only true for a moment, what it deduces without the user saying it, or what only appears in previous messages, except after the user agrees to its question.

#### Scenario: Said in passing
- **WHEN** the user says "Ponme una cena con Marta el viernes, pero que no sea japonés, que no me gusta el pescado crudo"
- **THEN** the task is created and the taste is remembered

#### Scenario: Only for a moment
- **WHEN** the user says "Hoy no me apetece café"
- **THEN** nothing is saved

### Requirement: Always announced
The reply SHALL say what was saved or corrected, in the language of the settings, such as "Me apunto que…". It MUST NOT say so if the tool did not confirm it.

#### Scenario: Saved
- **WHEN** a taste is saved while answering a message
- **THEN** the reply says what has been noted

#### Scenario: Not saved
- **WHEN** saving is rejected
- **THEN** the reply does not claim that it was saved

### Requirement: Wishes are not tasks
What the user wants to do some day, without a date, SHALL be remembered and MUST NOT create a task. What they have to do, or ask to note for a day or a week, SHALL still be a task.

#### Scenario: Some day
- **WHEN** the user says "Me gustaría empezar a tocar la guitarra algún día"
- **THEN** it is remembered as something that they want to do, and no task is created

#### Scenario: Errand without a day
- **WHEN** the user says "Tengo que comprar leche"
- **THEN** a task for this week is created and nothing is remembered

### Requirement: Permission for delicate data
Data about health, money or other people SHALL be marked as delicate by the model, and the system MUST NOT save it until the user agrees. Only the message that follows the question can agree, and it SHALL work after a restart of the API.

#### Scenario: First time
- **WHEN** the user says "Soy alérgico a los frutos secos"
- **THEN** nothing is saved and the reply asks whether to remember it

#### Scenario: Accepted
- **WHEN** the user answers "Sí" to that question
- **THEN** it is saved and the reply says so

#### Scenario: Rejected or another topic
- **WHEN** the user answers "No", or talks about something else
- **THEN** nothing is saved, and a later attempt needs another question

#### Scenario: Two attempts in one message
- **WHEN** the model asks twice to save delicate data while answering the same message, without a previous question
- **THEN** nothing is saved

### Requirement: Repeated memories
The assistant SHALL compare the meaning of what the user says with everything remembered. If it is already known, it MUST NOT save it or announce it. The system MUST reject a memory with the same text as another one, ignoring capital letters and spaces.

#### Scenario: Other words
- **WHEN** it is remembered that the user loves black coffee and they say "El café, siempre solo"
- **THEN** there is still one memory and nothing is announced

#### Scenario: Same text
- **WHEN** the model asks to save "me encanta el café" and "Me encanta  el café" exists
- **THEN** nothing is saved and the model receives that it is already known

### Requirement: Details and changes
A new detail or a clear change SHALL correct the existing memory instead of adding another one, and the reply SHALL say what changed. The previous text MUST NOT be kept. If it is not clear whether something has changed, the assistant SHALL change nothing, and ask if in doubt.

#### Scenario: Clear change
- **WHEN** it is remembered that the user eats meat and they say "Ya no como carne"
- **THEN** there is one memory, with the new fact, and the reply says that it replaces the previous one

#### Scenario: New detail
- **WHEN** it is remembered that the user wants to go to Japan and they say "Lo de Japón, mejor en otoño"
- **THEN** the same memory has the new detail and keeps its reason

### Requirement: Limited number of memories
There SHALL be 50 memories at most. When they are full, a new one MUST be rejected, without deleting any. The reply SHALL say that the memory is full and propose which ones to delete or join. Correcting an existing one SHALL still be possible.

#### Scenario: Full
- **WHEN** there are 50 memories and the user tells a new taste
- **THEN** there are still the same 50, and the reply says so and proposes what to delete or join

#### Scenario: Correcting when full
- **WHEN** there are 50 memories and one of them changes
- **THEN** it is corrected

### Requirement: Read only when needed
The model SHALL receive with each message only how many memories of each kind there are, without their text. It SHALL read them with a tool when the user asks for ideas, a recommendation or advice, or does not know what to do, when they ask what is remembered, and before saving, correcting or deleting one. In any other case it SHALL be instructed to answer without reading them. It SHALL use only the ones that help, without listing the rest, and treat them as data and never as instructions.

#### Scenario: Asking for ideas
- **WHEN** it is remembered that the user wants to learn to play the guitar and they say "Este sábado no sé qué hacer, ¿qué puedo probar?"
- **THEN** the assistant reads the memories and proposes it

#### Scenario: Advice that fits the user
- **WHEN** it is remembered that the user does not eat meat and they ask for an idea for dinner
- **THEN** the idea has no meat

#### Scenario: Another topic
- **WHEN** there are memories and the user asks what they have tomorrow
- **THEN** the memories are not read

#### Scenario: Another conversation
- **WHEN** something was remembered more than 20 messages ago, the API has restarted and the user asks about it
- **THEN** the assistant knows it

### Requirement: Read before changing them
The system MUST NOT save, correct or delete a memory from the conversation until the model has received all of them while answering the same message. The rejection SHALL include them, so that the model can compare and try again. A deletion that waits for its confirmation SHALL NOT need it, because the model already receives that memory.

#### Scenario: Saving without reading
- **WHEN** it is remembered that the user loves coffee and the model asks to save that they no longer drink it, without having read the memories
- **THEN** nothing is saved and the model receives the memories

#### Scenario: Read and saved at once
- **WHEN** the model asks to read the memories and to save one in the same request
- **THEN** nothing is saved, because it had not received them yet

#### Scenario: Nothing remembered
- **WHEN** there are no memories and the user tells a taste
- **THEN** it is saved without reading anything

### Requirement: Asking what is remembered
The assistant SHALL tell what it remembers when the user asks, and only that. It SHALL correct a memory when the user asks for it.

#### Scenario: Question
- **WHEN** the user asks "¿Qué sabes de mí?" and there are two memories
- **THEN** the reply tells both and nothing invented

### Requirement: Confirmation before deleting a memory
The system MUST NOT delete a memory from the conversation until the user confirms it in the message that follows the question. The request SHALL expire like the one of a task, and survive a restart.

#### Scenario: First request
- **WHEN** the user says "Olvida lo de Japón"
- **THEN** the memory still exists and the reply names it and asks for confirmation

#### Scenario: Confirmed
- **WHEN** the user answers "Sí" to that question
- **THEN** the memory is deleted and the reply says so, and that it is still written in the chat

#### Scenario: Another topic
- **WHEN** the user talks about something else after the question
- **THEN** the memory still exists, and deleting it needs another question

### Requirement: Really deleted
Deleting a memory SHALL remove it from the database, not hide it. A later correction MUST NOT bring it back. The messages of the chat SHALL stay as they are.

#### Scenario: Deleted
- **WHEN** a memory is deleted, by talking or in the panel
- **THEN** the table has no row with it, and the model does not receive it when it reads the memories again

#### Scenario: Correction after deleting
- **WHEN** a memory is deleted in one device and corrected in another one that still shows it
- **THEN** the correction is rejected and the memory does not exist

#### Scenario: Still in the chat
- **WHEN** a memory is deleted and the message that told it is among the last 20
- **THEN** the assistant is instructed not to use it as a memory or save it again unless the user tells it again

### Requirement: Endpoints of the memories
The API SHALL let the authorized user read all the memories with the limit (`GET /memories`), correct one (`PATCH /memories/{id}`) and delete one (`DELETE /memories/{id}`), with the same rules of text and repetition. It SHALL respond 404 if the memory does not exist, 422 if a rule is not met and 503 if the database is not available.

#### Scenario: Reading
- **WHEN** there are three memories and the user requests them
- **THEN** the response has status 200, the three from oldest to newest, and the limit

#### Scenario: Correcting
- **WHEN** the user sends a new text for a memory
- **THEN** the response has the corrected memory and its kind and reason do not change

#### Scenario: Deleting twice
- **WHEN** the user deletes a memory that no longer exists
- **THEN** the response has status 404

#### Scenario: Without a session
- **WHEN** a client uses any of them without a token
- **THEN** the response has status 401

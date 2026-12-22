# Progress

- **Current phase:** 1.1, task tools in memory and with tests
- **Active OpenSpec change:** none
- **Last closed phase:** 0.3, `POST /chat` with the model

## Next step

Propose the change for phase 1.1 with `/opsx:propose`. It also starts the assistant guardrails, the evals and the `new-tool` skill described in the requirements.

## Open problems

- The GitHub Actions workflow has not run yet: the repository is not on GitHub.
- `/health` and `/chat` have no authentication, and `/chat` costs money. The API must only run locally until phase 1.3, which also decides whether `/health` stays open.
- With tools and history, the estimated cost of Claude Sonnet 5.6 is around the monthly limit. Review it with the token counts of the log in phases 1.1 and 1.2.

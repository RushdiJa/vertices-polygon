# Vertices — Coding Agent Instructions

## Project context

Vertices is an open-source, AI-powered tool for authoring competitive programming problems. Read [DOCS.md](DOCS.md) before implementing features or making architectural decisions. It is the source of truth for approved technologies, architecture, epic scope, and requirements.

## Core development rules

- Follow KISS (Keep It Simple, Stupid). Choose the simplest correct, maintainable approach that meets the ticket's acceptance criteria.
- Stay within the assigned ticket and touch only relevant files. Avoid invented requirements, speculative features, and premature abstractions.
- Reuse existing functionality and follow project conventions. Ask for clarification when a significant requirement is ambiguous.
- Get approval before introducing technologies or dependencies or changing an architectural decision. Work on future features only when explicitly requested.

## Architecture

- Follow the Clean Architecture dependency rules in [DOCS.md](DOCS.md) and preserve module and layer boundaries.
- Keep domain rules independent of infrastructure and business logic outside API endpoints.
- Introduce design patterns and repository or service abstractions only when they solve a concrete problem.

## Frontend

- Use React with TypeScript and Bun for dependency management.
- Use Redux Toolkit for shared application state when needed and RTK Query for server data fetching and caching. Keep a single copy of server state.
- Keep components focused and reusable. Handle relevant loading and error states.
- Follow the existing ESLint and Prettier configuration.

## Backend

- Use ASP.NET Core and C#. Use Entity Framework Core for PostgreSQL persistence.
- Follow existing validation and error-handling conventions. Use asynchronous APIs and cancellation tokens where appropriate.
- Enforce authentication and resource ownership on the backend.
- Use RabbitMQ only when a workflow requires background processing.

## Testing

- Add relevant tests for new or changed behavior, including failure and authorization cases where applicable.
- Use xUnit for backend tests and NSubstitute when mocking is necessary. Use WebApplicationFactory and Testcontainers for integration tests and ArchUnitNET for architecture tests.
- Use Vitest and Vitest Browser Mode for frontend tests. Use Playwright Test for critical end-to-end workflows.
- Test meaningful behavior. Avoid trivial implementation assertions and unnecessary duplication. Never remove or weaken tests just to make an implementation pass.
- Run relevant tests and quality checks before completing the task. Report checks you could not run.

## Security

- Never commit secrets, API keys, credentials, or private configuration. Keep AI provider and Polygon credentials out of AI model inputs and away from unauthorized clients.
- Enforce authorization on the backend. Treat external inputs and AI-generated content as untrusted.
- Execute untrusted code only inside an approved isolated execution environment. Keep security checks active during development and testing.

## Dependencies

- Check the existing dependencies first. Add an approved dependency only when it solves a concrete problem.
- Prefer maintained, open-source libraries. Keep lockfiles consistent and leave unrelated dependencies at their current versions.

## Task workflow

1. Read the assigned ticket and relevant project documentation. Inspect the existing implementation and identify the simplest solution that meets the acceptance criteria.
2. Make focused changes that follow the architecture and coding conventions. Add relevant tests and preserve existing functionality outside the ticket's scope.
3. Run the relevant build, test, lint, and formatting checks. Review the diff and confirm the acceptance criteria are satisfied. Summarize the changes and report any remaining limitations or checks you could not run.

## Git

- Keep changes within the assigned task and preserve unrelated user changes.
- Commit, push, or modify unrelated branches only when requested.
- Follow established repository naming and commit conventions when available.

## Documentation and commands

- Update relevant documentation when behavior or approved technical decisions change. Keep it consistent with the implementation and use simple, clear English.
- Record approved decisions explicitly and keep pending requirements labeled as pending.
- Document actual build, development, lint, format, and test commands once the corresponding project scripts exist.

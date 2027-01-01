# Vertices project foundation

Vertices is an open-source, AI-assisted tool for competitive programming problem setters. It gives setters an independent workspace where they can turn rough ideas into validated, contest-ready problems. Setters develop and verify their problems in Vertices, then export them to Codeforces Polygon. Vertices complements Polygon.

## Contents

- [Project principles](#project-principles)
- [Technology stack](#technology-stack)
- [System and backend architecture](#system-and-backend-architecture)
- [Repository and local development](#repository-and-local-development)
- [RabbitMQ and background processing](#rabbitmq-and-background-processing)
- [Authentication and authorization](#authentication-and-authorization)
- [Polygon integration](#polygon-integration)
- [Product workflow](#product-workflow)
- [Testing strategy](#testing-strategy)
- [MVP epics](#mvp-epics)
- [Epic 01 scope](#epic-01--core--problem-workspace)
- [Epic 01 tickets](#epic-01-tickets)
- [Epic 01 definition of done](#epic-01-definition-of-done)
- [Pending decisions](#pending-decisions)

## Project principles

- Develop Vertices as open source.
- Keep it simple (KISS). Use the simplest approach that satisfies the current requirement.
- Build the MVP first and deliver it incrementally.
- Keep problem setters in control of important decisions and approvals.
- Prioritize problem correctness over generation speed. Verify generated artifacts before relying on them.
- Keep the code maintainable and testable. Defer optimizations and abstractions until a concrete need arises.

## Technology stack

### Frontend

| Component | Technology |
| --- | --- |
| UI and language | React and TypeScript |
| Build tool | Vite |
| Package manager and development scripts | Bun |
| JavaScript runtime | Bun where compatible with development tooling |
| Shared state | Redux Toolkit |
| Server data fetching and caching | RTK Query |
| Linting | ESLint |
| Formatting | Prettier |

Commit and maintain the Bun lockfile. Use it for reproducible installs in CI. Use RTK Query as the single server data fetching and caching layer. Keep TanStack Query out of the stack and consider Axios only when a concrete requirement justifies it.

### Backend

| Component | Technology |
| --- | --- |
| HTTP API | ASP.NET Core Web API |
| Language | C# |
| ORM | Entity Framework Core |
| Database | PostgreSQL |
| Message broker | RabbitMQ |
| Background processing | .NET Worker Service |
| Application sessions | ASP.NET Core Cookie Authentication |
| API documentation | OpenAPI |
| Logging | ASP.NET Core built-in logging |

### Infrastructure and development

| Component | Technology or approach |
| --- | --- |
| Containerization | Docker |
| Local infrastructure | Docker Compose |
| CI/CD | GitHub Actions |
| Version control and hosting | Git and GitHub |
| Repository strategy | Monorepo |
| Editor configuration | EditorConfig |
| System architecture | Modular monolith |
| Backend architecture | Clean Architecture |

### Testing tools

| Purpose | Tool |
| --- | --- |
| Backend tests | xUnit |
| Backend mocks when needed | NSubstitute |
| Backend API integration tests | WebApplicationFactory |
| Infrastructure integration tests | Testcontainers for .NET |
| Architecture tests | ArchUnitNET |
| Frontend unit tests | Vitest |
| Frontend component tests | Vitest Browser Mode with Playwright as the browser provider |
| End-to-end tests | Playwright Test |

Prefer existing framework capabilities and open-source dependencies where practical. Add dependencies for concrete needs and assume only libraries available to this project. Record exact versions when they are selected during initialization.

## System and backend architecture

Vertices uses a modular monolith. The React frontend and ASP.NET Core Web API live in the same repository and communicate over HTTP. PostgreSQL stores application data. RabbitMQ and a .NET Worker Service support asynchronous work when a feature needs it. The backend integrates with external AI providers and the Polygon API in their respective epics. Keep sensitive service credentials in backend components and outside frontend and AI-agent access.

### Clean Architecture layers

| Project | Responsibilities | Allowed application project references |
| --- | --- | --- |
| `Vertices.Domain` | Domain entities, rules, domain-specific types, and value objects where needed | None |
| `Vertices.Application` | Use cases, business workflows, interfaces, application validation, and coordination of domain operations | Domain |
| `Vertices.Infrastructure` | EF Core, PostgreSQL persistence, migrations, identity persistence, RabbitMQ and external-service integrations when needed, and implementations of application interfaces | Application and Domain as needed |
| `Vertices.Api` | HTTP endpoints, request and response handling, middleware, authentication and authorization, HTTP error handling, OpenAPI, and dependency injection as the composition root | Application and Infrastructure |

Keep dependencies pointing inward. Keep Domain independent of EF Core and other infrastructure frameworks. Put business rules in Domain or Application and keep API endpoints focused on HTTP. Use architecture tests to enforce these boundaries.

Grow modules within the four projects as features need them. Create interfaces with a clear purpose. Leave generic repositories, a custom Unit of Work, CQRS, MediatR, AutoMapper, and Redis out of the baseline. Revisit them only if a concrete requirement justifies them. Keep separate projects per feature, microservices, and Kubernetes outside the approved architecture.

## Repository and local development

Use this layout as a starting point. Add paths when they have a purpose.

```text
vertices/
├── src/
│   ├── backend/
│   │   ├── Vertices.Api/
│   │   ├── Vertices.Application/
│   │   ├── Vertices.Domain/
│   │   └── Vertices.Infrastructure/
│   └── frontend/
├── tests/
│   ├── Vertices.UnitTests/
│   ├── Vertices.IntegrationTests/
│   ├── Vertices.ArchitectureTests/
│   └── e2e/
├── docs/
├── .github/
│   └── workflows/
├── docker-compose.yml
├── .editorconfig
└── README.md
```

Keep frontend unit and component tests close to the code they cover. Add `Vertices.Worker` with the first background-processing feature. Defer empty projects, folders, and placeholder abstractions until they are needed.

Epic 0 provides a local Docker Compose setup with separate frontend, API, and persistent PostgreSQL services. Document a single startup command, a localhost URL, configuration, explicit migration procedures, and local checks. Keep real secrets out of Git, images, and logs. Defer RabbitMQ until a genuine need and approval; defer production hosting and deployment infrastructure.

## RabbitMQ and background processing

Use RabbitMQ for asynchronous or resource-intensive work when required. Candidate workflows include AI generation, solution and test generation, code execution, stress testing, problem verification, and Polygon export. Keep regular CRUD synchronous.

1. The frontend submits a request to the backend.
2. The backend creates and persists a job.
3. The backend publishes a message to RabbitMQ and returns the job identifier.
4. The .NET Worker Service consumes the message and processes the job.
5. The worker stores the result and updates the job status.

Implement only what the workflow needs. Account for message acknowledgments, failures and retries, duplicate delivery, idempotency, consistency between the persisted job and the published message, and job status. RabbitMQ provisioning, workers, consumers, job persistence, and messaging logic are deferred until needed and approved.

When code execution is introduced, run untrusted code only inside an isolated, resource-limited environment outside the API process and any unrestricted worker.

## Authentication and authorization

Use ASP.NET Core Cookie Authentication for Vertices sessions. The sign-in method and identity provider remain pending Product Owner approval; confirm their integration requirements before implementation.

Support sign-in, necessary identity persistence, logout, and protected API endpoints. Configure secure cookies and appropriate CSRF protection. Enforce resource ownership on the backend. A custom access and refresh token system requires a demonstrated need. Custom password management requires an approved authentication decision.

Vertices sign-in and Polygon account linking are separate. Users can sign in and prepare problems without Polygon credentials.

## Polygon integration

Users can create problems, save incomplete ideas, refine them, generate statements, solutions and testing artifacts, and verify their work independently of Polygon. Export finalized problems in Epic 06.

Request the Polygon API Key and API Secret only when the user wants to export. Keep the Polygon account password out of the workflow. Retain the Polygon Problem ID after a successful export so future exports can update the existing problem.

## Product workflow

1. Create a problem workspace.
2. Describe the initial problem idea.
3. Clarify, analyze, and refine the idea.
4. Generate and finalize the problem statement.
5. Develop the intended solution.
6. Generate test cases, validators, generators, and checkers as needed.
7. Execute and verify the problem artifacts.
8. Export the finalized problem to Polygon.

The problem setter makes important decisions and approves the work as it progresses. Add workflow machinery only if a concrete need arises.

## Testing strategy

Add tests as functionality ships. Each ticket includes the tests relevant to its changes.

| Layer | What to test |
| --- | --- |
| Unit | Use xUnit for domain rules, application logic, and validation. Use NSubstitute for dependencies that need substitutes. Use Vitest for isolated frontend logic. Cover meaningful edge cases and failure paths. |
| Backend integration | Use xUnit and WebApplicationFactory for HTTP behavior, authentication, authorization, ownership, and interactions between application components. Use Testcontainers for .NET with isolated PostgreSQL for persistence and database-specific behavior. |
| Frontend component and integration | Use Vitest Browser Mode with Playwright where real browser behavior matters. Exercise components, user interactions, forms, validation feedback, loading, success, and error states. |
| Architecture | Use xUnit and ArchUnitNET. Verify that Domain has no dependencies on Application, Infrastructure, API, or EF Core. Verify that Application has no dependencies on Infrastructure or API and that Infrastructure has no dependency on API. Add rules only for meaningful architectural decisions. |
| End-to-end | Use Playwright Test for critical flows through the running app. Cover authentication, problem creation and management, workspace navigation, and persistence after refresh or reopen. Use isolated test environments and controlled test identities. |
| Security | Use the existing API integration and end-to-end tools. Cover unauthenticated access, protected endpoints, access to another user's private problems, ownership, authentication and logout, and relevant session and CSRF behavior. |
| Smoke | Use the existing test frameworks to verify startup, essential endpoints, and critical functionality. |

Keep most tests fast and focused. Use integration tests for real boundaries and end-to-end tests for critical user flows. Add regression tests for important fixes. Avoid duplicating assertions across layers, mocking every dependency, testing implementation details, arbitrary coverage thresholds such as 100%, and extra testing libraries or abstractions. Routine CI and local automated tests must run without real external account credentials or paid API calls.

| Later tests | When to introduce them |
| --- | --- |
| AI evaluation | AI Infrastructure, Problem Design, and Solution & Test Generation |
| RabbitMQ integration | First background-processing feature |
| Code execution and sandbox security | Epic 05 |
| Polygon API contract | Epic 06 |
| Performance and load | When measurable performance requirements exist |

## MVP epics

**Product Owner direction, 1 January 2027:** Epic 0 is the foundation described below. The existing Epic 01 product scope and its tickets are historical proposals pending a separate scope review; its former setup, database, and CI tickets are superseded by Epic 0 and must not be implemented a second time. Authentication provider, user profile, problem naming and account connections remain pending. The shared Kanban board is the live ticket and approval record.

### Epic 0 — Foundation

Product Owner decisions establish the direction below; detailed ticket scope and execution remain subject to final Product Owner approval and Commander handoff. No implementation or merge is authorized by the decision record alone.

1. **Application structure:** runnable React/TypeScript and ASP.NET Core four-layer architecture with PostgreSQL, version-controlled migrations, and a health endpoint reporting actual database readiness. Document clean setup and provide a functional frontend health check.
2. **Shared component:** an unstyled native-behavior Button triggers the health check. Preserve native semantics and functional tests; dedicated accessibility testing and audit are deferred to a separate post-MVP epic.
3. **Local quality:** reproducible local build, lint, formatting, type, dependency/version and test checks, including permanent real PostgreSQL integration and migration tests. Migration failures fail tests.
4. **CI:** run applicable checks and real frontend, backend, API and PostgreSQL tests on PRs. The browser harness PR adds a meaningful functional component test. Full application E2E starts with the first critical user-facing flow in the same PR; foundation still verifies browser-to-API-to-database smoke behavior.
5. **PR review:** CodeRabbit free public/open-source offering only, subject to verifying eligibility, permissions and authorization; no paid usage without Product Owner approval. Required CodeRabbit and GitHub Copilot Code Review gates remain in force.
6. **Containers:** one reproducible local Compose setup with separate frontend, backend and persistent PostgreSQL services, documented migrations and a localhost URL. Verify healthy and database/API failure paths. No RabbitMQ or production hosting in Epic 0.

First scaffold delivery includes meaningful frontend and backend/API tests and operational mandatory checks, including PostgreSQL integration and migration tests, or establishes prerequisites before the first merge. No skipped or empty suites count. There is no first-PR exception: applicable CI, independent QA, CodeRabbit, Copilot Code Review, resolution of blocking findings, Commander verification, and human merge authorization remain required; unavailable mandatory gates block merge.

| Epic | Name | Priority |
| --- | --- | --- |
| 01 | Core & Problem Workspace | P0 |
| 02 | AI Infrastructure | P0 |
| 03 | Problem Design | P1 |
| 04 | Solution & Test Generation | P1 |
| 05 | Execution & Verification | P1 |
| 06 | Polygon Integration | P1 |

All six epics are required for the MVP. Priority reflects implementation order and dependencies. Each epic includes the frontend, backend, infrastructure, documentation, and tests it needs. Organize the work around product epics and keep a single development team at this stage.

## Epic 01 — Core & Problem Workspace

**Historical proposal — scope pending Product Owner review.** The former 01.1–01.3 foundation work below is superseded by Epic 0; do not treat it as approved or duplicate it. References to RabbitMQ provisioning, early full E2E and a database-independent foundation in this historical section do not override the Epic 0 direction above. Product features and their sequencing remain open for review.

**Priority** P0

### Objective

Establish the technical foundation and let authenticated users create, manage, and store their competitive programming problems independently of AI and Polygon.

### In scope

- Initialize the monorepo, React, TypeScript, Vite, Bun, Redux Toolkit, and RTK Query.
- Set up ASP.NET Core Web API, the four Clean Architecture projects, OpenAPI, and basic logging.
- Configure linting, formatting, automated test foundations, and GitHub Actions CI.
- Configure EF Core, PostgreSQL, and Docker Compose with PostgreSQL and RabbitMQ.
- Implement authentication, secure sessions, problem ownership, and backend authorization.
- Implement problem CRUD, the problem workspace, and persistence for the initial idea.

### Initial data model

| Entity | Fields |
| --- | --- |
| User | User identifier and necessary identity information |
| Problem | Problem identifier, owner identifier, name, initial idea, creation timestamp, and last update timestamp |

Use framework identity storage where required. Add only the entities and tables needed for this epic.

### Out of scope

- AI integration, agents, prompt management, and feasibility analysis.
- Statement, solution, and test generation.
- Code execution and stress testing.
- Background job processing, RabbitMQ consumers, and the Worker Service.
- Polygon integration.
- Advanced roles and permissions, real-time collaboration, and artifact version control.
- Complex workflow engines and production deployment infrastructure.

## Epic 01 tickets

| Ticket | Name | Priority |
| --- | --- | --- |
| 01.1 | [Initialize Project Structure](#ticket-011--initialize-project-structure) | P0 |
| 01.2 | [Configure Database & Local Infrastructure](#ticket-012--configure-database--local-infrastructure) | P0 |
| 01.3 | [Setup CI Pipeline](#ticket-013--setup-ci-pipeline) | P0 |
| 01.4 | [Implement User Authentication](#ticket-014--implement-user-authentication) | P0 |
| 01.5 | [Implement Problem Management](#ticket-015--implement-problem-management) | P0 |
| 01.6 | [Implement Problem Workspace](#ticket-016--implement-problem-workspace) | P0 |

Include ordinary feature tests within these tickets.

### Ticket 01.1 — Initialize Project Structure

Initialize the monorepo and establish runnable frontend and backend projects.

**Scope**

- Set up React, TypeScript, and Vite. Configure Bun, commit its lockfile, and set up Redux Toolkit and RTK Query.
- Set up the ASP.NET Core Web API and four Clean Architecture projects with the approved references.
- Establish frontend-to-backend communication. Configure OpenAPI and basic logging.
- Configure ESLint, Prettier, and EditorConfig.
- Set up xUnit, Vitest, Vitest Browser Mode, Playwright, and ArchUnitNET. Add the initial architecture tests.
- Document the project structure and development commands.

**Acceptance criteria**

- The frontend and backend build and run locally.
- Bun manages frontend dependencies and the lockfile is committed.
- The frontend can communicate with the backend.
- OpenAPI documentation is available in development.
- Formatting and linting tools are configured.
- Backend project references follow Clean Architecture. Architecture tests enforce the approved rules.
- Frontend and backend test foundations are runnable.
- The setup uses only the abstractions needed for current requirements.

### Ticket 01.2 — Configure Database & Local Infrastructure

Provide persistent storage, reproducible local infrastructure, and database integration tests.

**Scope**

- Configure PostgreSQL, EF Core in Infrastructure, and database migrations.
- Configure Docker Compose with PostgreSQL and RabbitMQ. Configure environment variables.
- Set up Testcontainers for PostgreSQL and add basic connectivity and persistence tests.
- Document local infrastructure and setup.

**Acceptance criteria**

- PostgreSQL and RabbitMQ run locally through Docker Compose.
- The backend connects to PostgreSQL and migrations can be applied.
- Integration tests run against an isolated PostgreSQL container.
- Developers can reproduce the local environment from the documentation.
- Git contains no committed secrets.
- RabbitMQ work is limited to local infrastructure setup.

### Ticket 01.3 — Setup CI Pipeline

Validate the project automatically in GitHub Actions.

**Scope**

- Configure Bun and .NET in CI. Install frontend dependencies using the committed lockfile.
- Run TypeScript, ESLint, and formatting checks, then build the frontend. Restore and build the backend.
- Run backend unit, integration, and architecture tests.
- Run frontend unit tests, browser component tests, and available Playwright end-to-end tests.
- Configure test infrastructure and browser installation as needed.

**Acceptance criteria**

- CI runs on pull requests and validates both builds.
- Dependency installation is reproducible.
- All implemented automated tests run successfully in CI.
- Build, type-check, lint, formatting, or test failures cause CI to fail.
- Tests run without production credentials or paid external AI calls.
- The workflow stays focused on the approved checks and is easy to maintain.

### Ticket 01.4 — Implement User Authentication

Provide sign-in, identity persistence, and cookie-based sessions.

**Scope**

- Confirm the external sign-in provider and integration requirements.
- Implement sign-in and logout. Configure ASP.NET Core Cookie Authentication and persist necessary user identity information.
- Protect authenticated endpoints. Configure secure cookies and appropriate CSRF protection.
- Build the frontend authentication interface and add authentication and authorization tests.

**Acceptance criteria**

- Users can sign in and sign out. Sessions use secure cookie settings and appropriate CSRF protection.
- Protected functionality rejects unauthenticated requests.
- The backend can identify the authenticated user.
- Relevant tests cover authentication and authorization.
- Routine automated tests run without real external account credentials.
- Vertices authentication works without Polygon credentials.

### Ticket 01.5 — Implement Problem Management

Let authenticated users manage their own competitive programming problems.

**Scope**

- Add the Problem entity and create and apply its migrations.
- Create, list, retrieve, update basic information, and delete problems in Vertices. Limit each user's list to their own problems.
- Enforce ownership on the backend and validate requests.
- Implement the frontend problem management interface and add relevant unit, API integration, and frontend tests.

**Acceptance criteria**

- A signed-in user can create, list, retrieve, update, and delete their own problems.
- Problem data persists in PostgreSQL.
- The backend enforces ownership. Users cannot access or change another user's private problems.
- The API handles invalid requests appropriately.
- API integration tests cover CRUD and ownership. Frontend tests cover important user interactions.
- Problem management works without AI provider or Polygon credentials.

### Ticket 01.6 — Implement Problem Workspace

Give each problem a workspace for developing its initial idea.

**Scope**

- Link from the problem list to the workspace and display basic problem information.
- Provide a simple initial-idea editor. Save changes through the existing problem APIs and load persisted progress when the workspace reopens.
- Handle loading and error states. Keep the interface simple to extend as later stages arrive.
- Add frontend component and Playwright end-to-end tests.

**Acceptance criteria**

- Each problem has a dedicated workspace that users can reach from the problem list.
- Users can open, write, edit, and save the initial idea.
- Saved changes are available after refresh or reopening.
- Loading and error states are handled appropriately.
- Playwright end-to-end tests cover the critical workspace flows.
- The workspace works without AI or Polygon integration.
- Later stages can extend the workspace using the existing foundation. Infrastructure for those stages is added when needed.

## Epic 01 definition of done

- Developers can reproduce the documented local setup. PostgreSQL and RabbitMQ run locally through Docker Compose.
- The frontend and backend communicate. PostgreSQL persistence works.
- The backend follows the approved dependency rules and architecture tests enforce them.
- Code quality tools and OpenAPI are configured.
- GitHub Actions validates the project and relevant automated tests pass.
- Users can authenticate, manage their own problems, and open a workspace to save and reopen an initial idea.
- The backend enforces problem ownership.
- The application works independently of AI and Polygon.
- All six tickets meet their acceptance criteria.

## Pending decisions

- Open-source project license. The checkout contains an MIT license file. The project license decision remains pending in this brief.
- Authentication method and provider, including the Product Owner's proposed Google sign-in or email/password alternatives; no provider is confirmed.
- Exact technology versions. Record them as they are selected during project initialization.
- UI component library.
- AI SDK and providers.
- Code execution and sandboxing technology.
- Production hosting and deployment strategy.

Resolve each decision when its ticket or epic requires it.

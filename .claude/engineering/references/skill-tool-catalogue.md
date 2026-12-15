# Specialist search and deterministic tool catalogue

These are **search seeds**, not an exhaustive registry or an endorsement of current versions. Discover actual skills and validate compatibility on every project. Choose only relevant rows, search precise framework/version and problem terms, and verify first-party documentation, license and operation. Never send private project contents to public search.

## Search channels

- Host-visible skills and plugins, local team skill directories, approved internal registries.
- [Agent Skills standard](https://agentskills.io/), [Skills directory](https://skills.sh/), [skills CLI](https://github.com/vercel-labs/skills), [Anthropic skill examples](https://github.com/anthropics/skills), [Superpowers](https://github.com/obra/superpowers).
- When an approved compatible CLI is available, `npx skills find "python fastapi architecture"` is a search example (npx may download and execute a package; use a reviewed pinned CLI or web instead). Repeat with specific framework, testing, migration and security terms. Consult the current CLI docs for installation syntax. For Claude plugins also use the host marketplace; verify original repository and revision rather than installing from an unverified list.
- First-party framework documentation, official examples, package registries and the [scaffolding catalogue](scaffolding.md). A tool may be a better fit than a skill.

## Example starting queries and tools to investigate

| Detected project | Related skill search terms | Deterministic scaffolding, refactoring or generation candidates |
|---|---|---|
| Python CLI/library | python src layout, packaging, typing, pytest, CLI architecture | [uv](https://docs.astral.sh/uv/), [Cookiecutter](https://cookiecutter.readthedocs.io/), [Copier](https://copier.readthedocs.io/), [Ruff](https://docs.astral.sh/ruff/), [LibCST codemods](https://libcst.readthedocs.io/en/latest/codemods.html), [Rope](https://github.com/python-rope/rope) |
| Django / FastAPI | django service layer, django migrations, fastapi clean architecture, pydantic contracts | [Django admin commands](https://docs.djangoproject.com/en/stable/ref/django-admin/), [Alembic](https://alembic.sqlalchemy.org/), [datamodel-code-generator](https://github.com/koxudaxi/datamodel-code-generator) |
| React / Next.js / TypeScript | react architecture, nextjs app router, i18n, accessibility, design tokens, performance, playwright | [create-next-app](https://nextjs.org/docs/app/api-reference/cli/create-next-app), [Vite](https://vite.dev/), [jscodeshift](https://github.com/facebook/jscodeshift), [ts-morph](https://ts-morph.com/), [ESLint](https://eslint.org/), [Prettier](https://prettier.io/) |
| Vue / Angular / Svelte | framework architecture, state, component patterns, accessibility, migrations | [create-vue](https://github.com/vuejs/create-vue), [Angular CLI](https://angular.dev/tools/cli), [Svelte CLI](https://svelte.dev/docs/cli/overview) |
| Java / Kotlin / Spring | spring modular monolith, hexagonal architecture, Java migration, JPA, integration tests | [Maven archetypes](https://maven.apache.org/archetype/), [Spring Initializr](https://start.spring.io/), [OpenRewrite](https://docs.openrewrite.org/), [Gradle Wrapper](https://docs.gradle.org/current/userguide/gradle_wrapper.html) |
| .NET / C# | aspnet core clean architecture, EF Core, dependency injection, C# analyzers | [.NET templates](https://learn.microsoft.com/dotnet/core/tools/dotnet-new), [Roslyn](https://github.com/dotnet/roslyn), [dotnet format](https://learn.microsoft.com/dotnet/core/tools/dotnet-format), [EF Core migrations](https://learn.microsoft.com/ef/core/managing-schemas/migrations/) |
| Go / Rust | go package architecture, concurrency, rust workspace, async, testing | [Go tooling](https://go.dev/doc/), [gofmt](https://pkg.go.dev/cmd/gofmt), [Cargo](https://doc.rust-lang.org/cargo/), [cargo fix](https://doc.rust-lang.org/cargo/commands/cargo-fix.html), [Clippy](https://doc.rust-lang.org/clippy/) |
| API / event-driven | API design, OpenAPI, protobuf, schema evolution, contract testing | [OpenAPI Generator](https://openapi-generator.tech/), [Protocol Buffers](https://protobuf.dev/), [Buf](https://buf.build/), [Spectral](https://github.com/stoplightio/spectral) |
| Data / ML | dbt architecture, reproducible ML pipelines, data quality, lineage, Azure ML | [dbt](https://docs.getdbt.com/), [SQLFluff](https://docs.sqlfluff.com/), [Azure ML CLI](https://learn.microsoft.com/azure/machine-learning/), [MLflow](https://mlflow.org/) |
| Database / persistence | database migrations, SQL schema, repository, transaction design | [Flyway](https://documentation.red-gate.com/flyway), [Liquibase](https://docs.liquibase.com/), ORM-native migration tools |
| Infrastructure / DevOps | terraform modules, Azure landing zones, Kubernetes, security, CI/CD | [Terraform](https://developer.hashicorp.com/terraform), [Bicep](https://learn.microsoft.com/azure/azure-resource-manager/bicep/), [Helm](https://helm.sh/), [Kustomize](https://kustomize.io/), [Checkov](https://www.checkov.io/) |
| AI agents / RAG / LLM | ReAct, MAST, agent orchestration, RAG, token efficiency, grounding, tool security, evals | [Agent patterns and tooling catalogue](agent-architecture.md) |
| Cross-stack rework | code audit, AST refactoring, dependency boundaries, code duplication, characterization testing | [ast-grep](https://ast-grep.github.io/), [tree-sitter](https://tree-sitter.github.io/tree-sitter/), [Semgrep](https://semgrep.dev/), language-native IDE/compiler refactoring |
| UI / design | design systems, accessibility, content externalization, visual regression | [Storybook](https://storybook.js.org/), [Style Dictionary](https://styledictionary.com/), [Playwright](https://playwright.dev/), [axe-core](https://github.com/dequelabs/axe-core) |

For every proposed tool or skill record: source, version/revision, relevance, licensing and trust, availability, command/operation, expected outputs, limitations, and decision. Do not use any command solely because it appears here. Prefer deterministic tools for precise transformations, not an artificial percentage of tool-driven changes.

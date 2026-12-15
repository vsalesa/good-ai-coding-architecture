# Scaffolding and template catalogue

Use as a discovery seed, not a fixed vendor allowlist. Check current tool/template versions, license, activity, artifacts and generated dependencies. An initializer is not necessarily a complete architectural template.

| Ecosystem | Tool / reference | Typical use / caveat |
|---|---|---|
| Cross-language | [Cookiecutter](https://cookiecutter.readthedocs.io/en/latest/) | Parameterized repository templates; inspect hooks; template quality varies. |
| Cross-language | [Copier](https://copier.readthedocs.io/en/stable/) and [update workflow](https://copier.readthedocs.io/en/stable/updating/) | Versioned templates, answers and controlled upgrades; conflicts require review. |
| Python | [uv init](https://docs.astral.sh/uv/concepts/projects/init/) | Minimal application/package initialization; add structure and checks according to needs. |
| Python | [PyPA packaging tutorial](https://packaging.python.org/en/latest/tutorials/packaging-projects/) | Packaging metadata and source layout. |
| Django | [Django startproject/startapp tutorial](https://docs.djangoproject.com/en/stable/intro/tutorial01/) | Native project/app structure; MVT conventions. |
| FastAPI | [Full Stack FastAPI Template](https://fastapi.tiangolo.com/project-generation/) | Full application; inspect frontend, database, auth and deployment complexity. |
| Java | [Maven Archetype plugin](https://maven.apache.org/archetype/maven-archetype-plugin/) | Reusable artifact-based project scaffolds; pin archetype group/artifact/version. |
| Spring | [Spring Initializr](https://start.spring.io/), [reference](https://docs.spring.io/initializr/docs/current/reference/html/) | Dependency-aware Spring/JVM scaffold; choose compatible release and build system. |
| JVM | [Gradle Build Init](https://docs.gradle.org/current/userguide/build_init_plugin.html) | Native Gradle build initialization. |
| Web | [Vite](https://vite.dev/guide/) | Minimal vanilla/TypeScript/framework frontend; not full architecture. |
| React/Next | [create-next-app](https://nextjs.org/docs/pages/api-reference/cli/create-next-app) | Framework initialization; choose SSR/routing only if required. |
| Angular | [Angular CLI](https://angular.dev/tools/cli), [generate](https://angular.dev/cli/generate) | Projects, components, services and other framework artifacts. |
| Vue | [create-vue](https://vuejs.org/guide/quick-start.html) | Native Vue project scaffold. |
| Svelte | [Svelte CLI](https://svelte.dev/docs/cli/overview) | Svelte project initialization and add-ons. |
| .NET | [dotnet new](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new), [SDK templates](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new-sdk-templates) | Projects, solutions, templates and individual artifacts. |
| Rust | [cargo new](https://doc.rust-lang.org/cargo/commands/cargo-new.html), [cargo-generate](https://github.com/cargo-generate/cargo-generate) | Basic crate; reusable remote templates if approved. |
| Go | [go mod init](https://go.dev/ref/mod#go-mod-init) | Module initialization, not complete architecture. |
| Terraform | [module structure](https://developer.hashicorp.com/terraform/language/modules/develop/structure), [registry](https://registry.terraform.io/) | Conventional reusable infrastructure modules; review provider/module versions. |
| Kubernetes | [Helm chart creation](https://helm.sh/docs/helm/helm_create/) | Chart scaffold; inspect generated defaults. |
| API artifacts | [OpenAPI Generator](https://openapi-generator.tech/docs/), [GraphQL Code Generator](https://the-guild.dev/graphql/codegen/docs/getting-started), [Protocol Buffers](https://protobuf.dev/getting-started/) | Contract-driven client/server/types generation; version contract and generator. |
| Organization templates | [GitHub template repositories](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template) | Reuse internal reviewed standards; template updates may need separate tooling. |

## Selection report
Compare native minimal, richer template and retain/manual fallback, where available. Record exact source/registry, release, license, commands, tree, dependency footprint, test/CI/security/i18n/design-token support, update model, human familiarity and risk. Have user select before implementation; review executable scripts before running. Verify links and versions in target environment; these are entry points, not a tested compatibility matrix.

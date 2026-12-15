# Architecture, design, data and quality patterns

These are complementary decisions, not mandatory ingredients. Choose by problem and human-maintenance cost; prefer simple solutions. References are learning entry points, not proof a pattern fits the project.

## Architecture styles
| Pattern | When useful | Avoid / implications | Reference |
|---|---|---|---|
| MVC | Distinct UI, controllers and domain; server-rendered or controller-based apps | Thick controllers, coupling business rules to view; Django calls its convention MVT | [Fowler MVC](https://martinfowler.com/eaaCatalog/modelViewController.html), [Django FAQ](https://docs.djangoproject.com/en/stable/faq/general/) |
| MVVM | Reactive UI with view state/actions separated from view | Not every React hook is a viewmodel; avoid duplicate reactive state | [Microsoft MVVM](https://learn.microsoft.com/en-us/dotnet/architecture/maui/mvvm) |
| Layered / N-tier | Standard business CRUD and clear responsibilities | Logical layers differ from physical tiers; avoid pass-through services | [Microsoft N-tier](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/n-tier) |
| Hexagonal / ports and adapters | Domain independent of external systems | Avoid excessive interfaces for trivial CRUD | [Alistair Cockburn](https://alistair.cockburn.us/hexagonal-architecture/) |
| Clean Architecture | Business rules with dependency direction toward domain | Do not blindly create every layer in a small app | [Robert C. Martin](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html) |
| Vertical Slice | Organize by feature/use case; changes localized | Avoid duplication of genuine domain invariants across slices | [Jimmy Bogard](https://www.jimmybogard.com/vertical-slice-architecture/) |
| Event-driven (EDA) | Asynchronous processes/integrations, decoupled producers/consumers | Idempotency, delivery semantics, ordering, consistency, tracing | [Azure architecture](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven) |
| Modular monolith | Clear bounded modules, simple single deployment | Prevent private cross-module imports; shared database can erode boundaries | [Spring Modulith](https://spring.io/projects/spring-modulith), [Martin Fowler monolith first](https://martinfowler.com/bliki/MonolithFirst.html) |
| Microservices | Independent deployability and ownership proven necessary | Distributed failure, consistency, operational overhead; do not choose by size alone | [Fowler/Lewis](https://martinfowler.com/articles/microservices.html), [Azure microservices](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/microservices) |
| Bounded Context | Define explicit domain language/ownership | Avoid identical names with different meanings leaking across domains | [Fowler bounded context](https://martinfowler.com/bliki/BoundedContext.html) |

## Design patterns
The [GoF design pattern catalogue](https://refactoring.guru/design-patterns/catalog) offers examples; original book: Gamma, Helm, Johnson and Vlissides, *Design Patterns* (Addison-Wesley, 1994).
| Pattern | Problem / decision | Reference |
|---|---|---|
| Factory Method | Defer concrete creation; simple function may suffice | [Factory Method](https://refactoring.guru/design-patterns/factory-method) |
| Builder | Complex incremental construction; prefer ordinary defaults for simple data | [Builder](https://refactoring.guru/design-patterns/builder) |
| Singleton | Unique lifecycle; prefer explicit sharing and test isolation over global state | [Singleton](https://refactoring.guru/design-patterns/singleton) |
| Adapter | Translate incompatible interfaces at boundary | [Adapter](https://refactoring.guru/design-patterns/adapter) |
| Decorator | Compose behavior without modifying core; limit wrapper chains | [Decorator](https://refactoring.guru/design-patterns/decorator) |
| Facade | Narrow API for complex subsystem | [Facade](https://refactoring.guru/design-patterns/facade) |
| Strategy | Swap algorithms; use functions where idiomatic | [Strategy](https://refactoring.guru/design-patterns/strategy) |
| Observer | Notify about state changes; document unsubscribe/lifecycle | [Observer](https://refactoring.guru/design-patterns/observer) |
| Command | Encapsulate actions where dispatch/queue/undo is useful | [Command](https://refactoring.guru/design-patterns/command) |

## Data access and API contracts
| Pattern / style | Use and warning | Reference |
|---|---|---|
| Repository | Domain-facing collection-like persistence boundary; do not duplicate ORM for ceremony | [Fowler Repository](https://martinfowler.com/eaaCatalog/repository.html) |
| DTO | Explicit transport and validation; avoid exposure of entities | [Fowler DTO](https://martinfowler.com/eaaCatalog/dataTransferObject.html) |
| CQRS | Independently evolving read/write behavior; separate stores not mandatory | [Azure CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs) |
| REST | Resource/representation design, HTTP semantics; contract with OpenAPI | [Fielding, chapter 5](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm), [OpenAPI specification](https://spec.openapis.org/oas/latest.html) |
| GraphQL | Client-directed queries over a typed schema; address auth and query cost | [GraphQL spec](https://spec.graphql.org/), [learn](https://graphql.org/learn/) |
| gRPC | Typed RPC/streaming; evaluate browser constraints, lifecycle and deadlines | [gRPC docs](https://grpc.io/docs/), [Protocol Buffers](https://protobuf.dev/) |

## Principles and standards
- SOLID (SRP, OCP, LSP, ISP, DIP): [Robert C. Martin, design principles and patterns](https://www.cs.utexas.edu/~downing/papers/DesignPrinciplesAndDesignPatterns-2000.pdf). Prefer cohesive modules; not small classes for their own sake.
- Dependency Injection (DI): [Martin Fowler](https://martinfowler.com/articles/injection.html). Pass external collaborators explicitly via constructor/function/framework; manual DI is often enough.
- DRY: [The Pragmatic Programmer](https://pragprog.com/titles/tpp20/the-pragmatic-programmer-20th-anniversary-edition/). Remove duplicate knowledge, not every similar line.
- KISS / simplicity and YAGNI: [Fowler YAGNI](https://martinfowler.com/bliki/Yagni.html), [Google engineering practices](https://google.github.io/eng-practices/review/reviewer/looking-for.html). Avoid speculative complexity.
- Separation of concerns / information hiding: D. L. Parnas, [On the Criteria To Be Used in Decomposing Systems into Modules](https://doi.org/10.1145/361598.361623).
- PEP 8 [Python style](https://peps.python.org/pep-0008/), [PEP 257 docstrings](https://peps.python.org/pep-0257/), [Google style guides](https://google.github.io/styleguide/), [TypeScript handbook](https://www.typescriptlang.org/docs/handbook/intro.html), [EditorConfig](https://editorconfig.org/).
- [WCAG](https://www.w3.org/WAI/standards-guidelines/wcag/) for accessibility, [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) for application security, [Twelve-Factor App](https://12factor.net/) for service configuration/deployment.
- [ADR concept](https://adr.github.io/), [C4 model](https://c4model.com/), [Refactoring catalog](https://refactoring.com/catalog/), [Semantic Versioning](https://semver.org/).

Do not impose every standard. Document the subset relevant to runtime, domain, user requirements and team conventions. Check applicability/current references before adoption. Some reference URLs are reading leads, not live-tested by this kit.

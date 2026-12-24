# Tactics by stack

Read only the rows for the stack of the project. Each item is a question to ask, not an order. Check it against the lowest version that the project supports, its conventions, and its installed dependencies.

For a stack that is not here, find the same four things in its official documentation: a finder for unused code, built-in features that replace own code, the usual ceremony, and what a finder cannot see.

## Languages and frameworks

| Stack | Finds unused code | Can replace own code | Ceremony to question | Finders do not see |
| --- | --- | --- | --- | --- |
| TypeScript, JavaScript | `knip`, `tsc --noUnusedLocals --noUnusedParameters` | `Object.groupBy`, `structuredClone`, `toSorted`, `util.parseArgs` (refuses `--amount -3`, and has its own error texts), `AbortSignal.timeout`, `Intl`, types derived from the schema | files that only export again, a type next to the schema that says the same, an interface for one class, a class without state | `exports` and `bin` in `package.json`, dynamic imports, routes found by file name |
| React | `knip` | derived values in place of state and effects, `<dialog>`, `<details>`, CSS for layout logic, the data library that is installed | memoization without a measured need, a context with one reader, wrapper components that only pass props on | file routes, stories, lazy imports, keyboard and screen reader behaviour of own widgets |
| Python | `vulture`, `ruff` (`F`, `ARG`, `ERA`) | `dataclasses`, `functools`, `itertools`, `contextlib`, `pathlib`, `argparse`, `tomllib` | abstract classes for one class, classes with only static methods, getters and setters, managers | entry points, registration by decorator, framework names, `getattr`, `importlib` |
| Go | `deadcode`, `staticcheck` (`U1000`) | `slices`, `maps`, `cmp`, `errors.Join`, `sync.OnceValue`, `log/slog`, patterns in `http.ServeMux` | an interface next to its only implementation, functional options for one option, `util` packages | build tags, reflection, exported names of a public module |
| Rust | compiler warnings, `cargo machete` | derives, `let else`, `is_some_and`, `LazyLock`, `From` with `?` | a trait with one implementation, generics for one type, a builder for two fields | features and targets that are off, public items of a library, FFI |
| C#, .NET | analyzers `IDE0051`, `IDE0052`, `IDE0060` | records, pattern matching, LINQ, `TimeProvider`, options binding, minimal APIs | an interface for each service, a repository over `DbContext`, handlers that call one method, mapping layers | dependency injection by scan, serializers, EF Core conventions, source generators |
| Java, Kotlin | IntelliJ inspections, PMD | records, sealed types, `switch` patterns, streams, `HttpClient`, Kotlin data classes | `Service` with one `ServiceImpl`, mappers between equal types, builders for small types | Spring and other reflection, serialization, annotation processors |

## Configuration, pipelines, and data

| Area | Can replace own code | Do not break |
| --- | --- | --- |
| Lint, format, compiler settings | a preset plus only the differences from it | rules that find real mistakes: plant one for each rule that you replace |
| Task runners and scripts | one entry point in place of a chain of runners | command names in documents, hooks, and pipelines |
| CI | one job or reusable workflow in place of copies | names of required checks, names of secrets, pinned versions |
| Packages in a workspace | one manifest, if only one package is published | public import paths, what a consumer installs |
| SQL and migrations | constraints and views in place of checks in code | applied migrations, stored rows, behaviour with several writers |

## Dependencies

A large dependency for one small function can cost more than own code. Measure install size and start time. The other direction needs care too: a new dependency that replaces own code moves the cost, so report it and do not count it as a plain reduction.

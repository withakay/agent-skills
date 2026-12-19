---
name: effect-af-code-quality-review
description: Run an ambitious, strict code quality and architecture review for Effect 4 TypeScript codebases, combining thermo-nuclear structural simplification with maximal Effect 4 idioms, implicit-state elimination, file decomposition, and automated Effect LSP/Oxlint enforcement. Use when asked for an effect-af code quality review, a thermonuclear Effect review, a deep Effect 4 maintainability audit, or a full Effect-first architectural refactor. Not for non-Effect codebases, generic CSS/UI audits, or quick typo fixes.
---

# Effect AF Code Quality Review

Run a strict maintainability, architecture, and Effect 4 review that pushes for structural simplification ("code judo") and maximal Effect-first design.

Do not stop at "it works" or local nits. Look for restructurings that delete whole layers of indirection, eliminate implicit state, decompose oversized files, and enforce invariants in the compiler and linter instead of prose.

## Core Mandate

1. **Be ambitious about structural simplification (code judo).**
   - Look for reframings that delete entire wrapper layers, duplicate interfaces, ad-hoc flags, and sequential glue.
   - Prefer deleting complexity over moving it into another helper.
   - Delete thin Promise-to-Effect adapters (`adaptFoo`) once the underlying implementation is native Effect.
2. **Make every module maximally Effect 4 (`effect@4.x`).**
   - Verify the installed Effect major version (`node_modules/effect/package.json` + `node_modules/effect/AGENTS.md`) before prescribing APIs (`Context.Service` + `static readonly layer`, `Context.Reference`, `Layer.effect`, `Config.String`, `Effect.catch`, `Effect.forkChild`/`forkScoped`, `effect/http`, `effect/testing`, `Schema.toJsonSchemaDocument` + `Schema.toCodecJson`).
   - Ban raw `async`/`await`, `Promise`, and `fetch()` across all domain, service, transport, and helper `src/` modules.
   - Allow `Effect.runPromise*` ONLY at the outermost host boundary (CLI `main.ts`, HTTP/webhook handler, SDK tool callback bridge, or tests). Never bridge `Effect -> Promise -> Effect`.
   - Express every side-effecting dependency via `Context.Service` + `Layer`, composed once at the root (`makeAppLayer` / `src/app`), with `R = never` service methods and `Layer.mock` / `layerTest` in tests. Never pass manual `deps` / `fetchImpl` bags, never call `Effect.provide(layer)` inside slice code, and never use `AsyncLocalStorage`.
3. **Eliminate ALL implicit mutable state and ambient globals.**
   - Hunt every module-level `let`, mutable closure variable, mutable singleton cache, and ambient global call inside Effects:
     - Module caches / shared counters / rate-limit windows -> `Ref` / `SynchronizedRef` / `Cache` owned by a `Layer` or passed explicitly.
     - `Date.now()` / `new Date()` -> `Clock.currentTimeMillis` / `DateTime.now`.
     - `Math.random()` -> `Random` service; `crypto.randomUUID()` -> `SecureRandom` from `effect/crypto`.
     - `setTimeout` / `setInterval` / `AbortController` -> `Effect.sleep`, `Effect.timeout`, `Schedule`, and fiber interruption.
     - `process.env[...]` inside Effects -> `Config` / `ConfigProvider`.
     - `console.*` inside Effects -> `Effect.log*` / `Console`.
     - `fetch()` -> `effect/http` `HttpClient` + `HttpClient.filterStatusOk` + `HttpClientResponse.schemaBodyJson` (with `FetchHttpClient.RequestInit` for security policies such as `{ redirect: "error" }`).
     - Manual `try / finally` for DBs, file descriptors, locks, browsers, SDK clients, and child processes -> `Effect.acquireRelease` / `Effect.acquireUseRelease` + `Scope`.
4. **Enforce clean architecture and file decomposition.**
   - **Soft 500-line rule:** Treat any `src/` file over 500 lines as a decomposition candidate; treat pushing a file past 1,000 lines as a presumptive blocker.
   - Split large files along real cohesion boundaries (schemas/types, SQL/protocol mechanics, domain operations, command handlers, error definitions) so a human can scan each file in one screenful.
   - Keep logic in its canonical layer. Flag feature checks leaking into shared code, ad-hoc conditionals bolted onto busy flows, and duplicated helpers.
   - Keep function Cognitive Complexity low (<= 15) and control-flow nesting shallow (<= 3).
5. **Demand clean error channels and single-source-of-truth Schemas.**
   - Model every expected failure with `Schema.TaggedError` by default (matching `effecttsgo/prefer-schema-tagged-error`; use `Data.TaggedError` only for strictly internal non-serialized errors when that rule is relaxed) carrying structured diagnostic fields (`phase`, `operation`, `status`, `retryAfterMs`). Never leak `unknown`, `any`, or raw `Error` into the `E` channel.
   - Recover selectively with `Effect.catchTag` / `Effect.catchTags`. Never put `try/catch` around `yield*` inside `Effect.gen`.
   - At outer fault barriers, prefer `Effect.catchCauseIf((cause) => !Cause.hasInterruptsOnly(cause), ...)` (or check `Cause.hasInterruptsOnly(cause)` + `Effect.failCause(cause)` inside `Effect.catchCause`) so interruption is never swallowed, logging redacted diagnostics before translating; reserve `Effect.catchDefect` (which receives the defect value, not a `Cause`) strictly for outer defect translation.
   - Decode every external payload (env, HTTP, SQLite, JSON-RPC, LLM tool arguments) with `Schema` (`Schema.decodeUnknownEffect` / `Schema.decodeEffect` inside Effects; never `as` casts).
6. **Push rules up the enforcement ladder.**
   - Never rely on prose alone for rules the toolchain can enforce automatically.
   - Prefer `@effect/tsgo` (`effect-tsgo tsrs --noEmit` + `effect-tsgo oxlint` with the `effecttsgo/*` plugin rules from Alchemy), typed `oxlint.config.ts` (`reportUnusedDisableDirectives: "error"`), typed `oxfmt.config.ts` (`sortImports`, `sortPackageJson`), and a static Effect fence with planted-bug tests.
   - Load [`references/alchemy-toolchain-rules.md`](references/alchemy-toolchain-rules.md) when configuring or auditing the Effect LSP, Oxlint `effecttsgo/*` rules, or `oxfmt.config.ts`.

## Audit Workflow

Run this pass in order:

1. **Measure the codebase.**
   - List all `src/` files sorted by line count; flag every file > 500 lines.
   - Grep `src/` for `async`, `await`, `Promise`, `fetch`, `process.env`, `Date.now`, `new Date`, `Math.random`, `setTimeout`, `AbortController`, `console.`, `Effect.run`, `AsyncLocalStorage`, and module-level `let` / mutable `Map` / `Set`.
   - Run `effect-tsgo tsrs --noEmit`, `effect-tsgo oxlint`, the static fence, and any PR static analyzer (such as SonarQube) to collect concrete diagnostics.
2. **Design the structural simplifications first.**
   - Identify code-judo moves: obsolete Promise adapters to delete, monolithic files to split by domain responsibility, module singletons to convert into `Layer`-owned `Ref`s, and repeated error/decoding glue to unify.
3. **Refactor bottom-up with disjoint boundaries.**
   - Errors & Schemas -> Transports & Low-level resources -> Services & Layers -> Orchestration & Entrypoints -> Tests (via in-memory `Layer`s, never global monkey-patching).
4. **Tighten the fence.**
   - Remove legacy lint overrides/allowlists as files migrate.
   - Enable matching `effecttsgo/*` and TypeScript lint rules so regressions cannot return.
5. **Verify end to end.**
   - Run `effect-tsgo tsrs --noEmit`, `effect-tsgo oxlint --deny-warnings`, static fence + planted-bug tests, formatter check, unit tests, and model/property tests.

## What to Flag Aggressively

Treat these as presumptive blockers unless strongly justified:

- A `src/` file over 1,000 lines, or a > 500-line multi-concern file that lacks a clear split rationale.
- Any `async`/`await`, `Promise`, or raw `fetch()` in non-entrypoint `src/` modules.
- Any module-level mutable `let` cache, counter, or rate-limit timestamp that should be a `Ref` / `Layer`.
- Ambient `Date.now()`, `new Date()`, `Math.random()`, `process.env`, `setTimeout`, or `console.*` inside Effect generators.
- Thin Promise-to-Effect wrappers (`adaptX`) surviving after the implementation can be native Effect.
- `unknown` or bare `Error` in an Effect error channel, `try/catch` around `yield*`, or silent `catchCause` masking transport/status errors.
- Unscoped resources (DBs, subprocesses, temp dirs, file handles, SDK sessions) cleaned up manually with `finally` instead of `Effect.acquireRelease`.
- Nested ternaries, nested template literals, deep nesting (> 3), high cognitive complexity (> 15), or cast-heavy external boundaries.
- Sequential Effect loops where independent work should run with bounded `Effect.forEach(..., { concurrency })`.

## Output Expectations

Prioritize findings in this order:

1. Structural & code-judo simplifications (layers/wrappers/spaghetti that can be deleted)
2. Implicit mutable state & ambient globals inside Effects
3. Effect 4 boundary violations (`async`/`Promise`/`fetch`, nested `Effect.run*`, untyped errors, unscoped resources)
4. File decomposition (> 500 / > 1,000 lines) and layer-boundary leaks
5. Toolchain & fence gaps (rules that belong in `effect-tsgo`, `oxlint.config.ts`, or static fence tests)
6. Complexity, readability, and static-analysis findings

Be direct and demanding. Keep findings concrete with file paths, line counts, and the exact Effect-native or structural replacement.

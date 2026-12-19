# Effect 4 Architecture & Guides Reference

<!-- toc -->
## Contents

- [Authoritative Source Precedence](#authoritative-source-precedence)
- [Service & Layer Conventions (Immutable State via `Ref`)](#service--layer-conventions-immutable-state-via-ref)
- [Errors, Config, Resources & Entrypoints](#errors-config-resources--entrypoints)
- [Testing & Planted-Bug Fence Contract](#testing--planted-bug-fence-contract)
- [Generating Repo-Local `.guides/effect/` & `CONTEXT.md`](#generating-repo-local-guideseffect--contextmd)
<!-- tocstop -->

Pair this reference with `$effect-af` (authoring/refactoring rules) and `$effect-af-code-quality-review` (strict architectural review).

## Authoritative Source Precedence

When writing or reviewing Effect 4 code in a scaffolded project, apply sources in this order (adapted from Stargate's `.guides/effect/README.md` and `kitlangton/skills`):

1. Project `AGENTS.md` safety, credential, boundary, and Git rules (plus `CONTEXT.md` domain vocabulary if present).
2. Installed library source: `node_modules/effect/AGENTS.md` (read completely before authoring Effect code), `node_modules/effect/ai-docs/src`, and `node_modules/effect/src`.
3. Version-matched `.local/effect` checkout cloned by `mise run effect-source` (`scripts/effect-source.ts`), which adds `migration/v3-to-v4.md`, `packages/effect/SCHEMA.md`, `packages/effect/CONFIG.md`, platform/SQL packages, and upstream tests. Search it for patterns; never import it.
4. Repo-local `.guides/effect/`.
5. External references (`effect.website/docs/v4/` only — default pages target Effect 3 — plus `Effect-TS/office-hours`, `Effect-TS/tsgo`, Dillon Mulroy's Effect 4 repos, `UsefulSoftwareCo/executor` & `motel`, `kitlangton/skills`). Verify every API name against installed `node_modules/effect`.

## Service & Layer Conventions (Immutable State via `Ref`)

Follow Stargate + Effect AF's `Context.Service` pattern with zero mutable closure variables (`Ref` owns in-memory state; verified against `effect@4.2.1`):

```ts
import { Context, Effect, Layer, Ref, Schema } from "effect";

export class WidgetStoreError extends Schema.TaggedError<WidgetStoreError>()(
  "WidgetStoreError",
  {
    operation: Schema.Literals(["get", "save"]),
    id: Schema.String,
  },
) {}

export interface WidgetStoreContract {
  readonly get: (
    id: string,
  ) => Effect.Effect<string | undefined, WidgetStoreError>;
  readonly save: (
    id: string,
    value: string,
  ) => Effect.Effect<void, WidgetStoreError>;
}

export class WidgetStore extends Context.Service<
  WidgetStore,
  WidgetStoreContract
>()("__APP_SLUG__/widgets/WidgetStore") {
  static readonly layer = Layer.effect(
    WidgetStore,
    Effect.gen(function* () {
      const config = yield* AppConfig;
      const entries = yield* Ref.make<ReadonlyMap<string, string>>(new Map());

      const get = Effect.fn("WidgetStore.get")(function* (id: string) {
        const current = yield* Ref.get(entries);
        return current.get(`${config.prefix}:${id}`);
      });

      const save = Effect.fn("WidgetStore.save")(function* (
        id: string,
        value: string,
      ) {
        yield* Ref.update(entries, (current) => {
          const next = new Map(current);
          next.set(`${config.prefix}:${id}`, value);
          return next;
        });
      });

      return WidgetStore.of({ get, save });
    }),
  );

  static readonly layerTest = Layer.effect(
    WidgetStore,
    Effect.gen(function* () {
      const entries = yield* Ref.make<ReadonlyMap<string, string>>(new Map());

      return WidgetStore.of({
        get: (id) => Ref.get(entries).pipe(Effect.map((m) => m.get(id))),
        save: (id, value) =>
          Ref.update(entries, (current) => {
            const next = new Map(current);
            next.set(id, value);
            return next;
          }),
      });
    }),
  );
}
```

Key rules:

- **One service per capability, owned by its slice**, with exact path-shaped key `"__APP_SLUG__/<slice>/<Name>"` (enforced via exact string equality by `effect-af/require-context-key`).
- **Methods expose `R = never`:** Yield dependencies once while constructing the Layer and close over them (`effecttsgo/leaking-requirements`).
- **Lazy zero-arg properties:** Expose `readonly check: Effect.Effect<boolean>` rather than `check(): Effect.Effect<boolean>` (`effecttsgo/lazy-effect`).
- **No mutable singletons or closure variables:** Own shared in-memory state in `Ref` / `SynchronizedRef` / `Cache` inside a Layer (`effect-af/no-module-mutable-state`, `import/no-mutable-exports`).
- **Single composition root:** Only `src/app/` wires cross-slice Layers (`Layer.provide`, `Layer.provideMerge`, `Layer.mergeAll`). Bind each parameterized Layer factory call to a constant once so Layer memoisation never builds duplicate resources. Never import `make*` / `create*` constructors from `service` or `internal/` modules (`effect-af/no-service-constructor-imports`).
- **No `AsyncLocalStorage`:** Pass per-turn/request context via `Context.Service` + `Effect.provideService` at the boundary that owns the turn, and reserve `Context.Reference` strictly for safe defaults (timeouts, poll intervals, feature tunables — never credentials, DBs, or authority).

## Errors, Config, Resources & Entrypoints

- **Errors:** Model expected failures with `Schema.TaggedError` carrying structured fields (`operation`, `status`, `phase`, optional `cause: Schema.Defect()`). Recover selectively with `Effect.catchTag` / `Effect.catchTags`. Never put `try/catch` around `yield*` (`effecttsgo/try-catch-in-effect-gen`). At outer fault barriers, prefer `Effect.catchCauseIf((cause) => !Cause.hasInterruptsOnly(cause), ...)` so fiber interruption is never swallowed (`effect-af/catch-cause-guard`, `effecttsgo/catch-conditional-refail-to-catch-if`).
- **Config:** Parse environment and file configuration once in `src/config/` using `Config` (`Config.String`, `Config.Int`, `Config.Boolean`, `Config.Duration`, `Config.Redacted`, `Config.schema`) and `ConfigProvider`. Keep missing defaults distinct from invalid supplied values (fail Layer startup on invalid input). Never read `process.env` outside `scripts/`, `tools/`, and `tests/` (`node/no-process-env`, `effecttsgo/process-env`).
- **HTTP:** Use `effect/http` (`HttpClient.HttpClient`, `HttpClient.filterStatusOk`, `HttpClientResponse.schemaBodyJson`, `FetchHttpClient.layer`) instead of raw `fetch()`, `axios`, `undici`, or `node-fetch`.
- **Resources & concurrency:** Acquire every database handle, file descriptor, lock, socket, and child process via `Effect.acquireRelease` inside `Layer.effect` (never `Layer.scoped` — removed in Effect 4). Fork background loops with `Effect.forkScoped` inside the owning Layer scope so shutdown drains in reverse acquisition order. Pass `signal` as a plain parameter in `Effect.tryPromise({ try: (signal) => ..., catch })` (never give `signal` a default or rest param, which makes `fn.length === 0` so Effect skips signal injection).
- **Declared runtime boundaries (`hostBridges`):** Only paths listed in `tests/architecture-policy.json`'s `hostBridges` (`["src/main.ts"]` by default, plus any explicitly declared webhook/SDK bridges at the `app` or `transports` layer) and `tests/**` may call Effect 4's `Effect.run*` APIs or `Layer.launch` (`effect-af/no-run-effect-outside-entrypoint`). `src/app/layer.ts` composes Layers and never executes them. For long-running daemons/servers using `Runtime.makeRunMain`, pass `disableErrorReporting: true` so raw causes never bypass the application logger.

## Testing & Planted-Bug Fence Contract

- **Runner:** Default to `bun:test` with core `effect` + `effect/testing` (`TestClock`). (If a project specifically chooses Vitest + `@effect/vitest`, enable `effecttsgo/floating-effect-in-vitest` and prefer `it.effect`.)
- **Return the Promise:** Every `bun:test` Effect test MUST return `Effect.runPromise(...)` (or `.pipe(..., Effect.runPromise)`) — returning a bare `Effect` passes silently without executing (`effect-af/test-returns-promise`).
- **Fresh Layer per test:** Provide a fresh `Layer` inside each `test(...)` (`Service.layerTest`, `Layer.succeed(Service, Service.of(...))`, or `Layer.mock(Service, ...)` for strict partial fakes that die on unexpected calls). Zero `mock.module` (`effect-af/no-bun-test-module-mock`) and zero production `allow*ForTest` flags (`effect-af/no-test-only-flag`).
- **Virtual time & deterministic sync:** Control `Effect.sleep`, `Schedule`, and `Clock` via `TestClock.layer()` + `TestClock.adjust(...)`. Synchronise concurrent fibers with `Deferred`, `Queue`, `Latch`, or `Ref` — never real timers.
- **Real local IO:** Test SQLite/filesystem layers against real `bun:sqlite` / temporary directories acquired via `Effect.acquireRelease` so cleanup runs even on failure.
- **Planted-bug fence (`tests/effect-fence.test.ts`):** Instantiate `assets/effect-fence.test.ts.template`, which creates a unique `mkdtempSync` workspace under `tests/.effect-fence-tmp/`, augments `architecture-policy.json` with a second slice (`billing`) and a declared host bridge (`src/webhook-bridge.ts`), runs `bun x --bun --no-install effect-tsgo oxlint -c oxlint.config.ts --no-ignore=vcs --type-aware --deny-warnings --format json src tests`, verifies `number_of_files` matches the planted workspace, and asserts that **all 10 custom `effect-af/*` rules**, key `effecttsgo/*` rules (`floating-effect`, `try-catch-in-effect-gen`, `run-effect-inside-effect`, `process-env-in-effect`, `global-json`), and high-value built-in/boundary rules (`oxc/no-async-await`, `node/no-top-level-await`, `node/no-process-env`, `eslint/no-restricted-globals`, `eslint/no-restricted-imports` for ALS/zod/axios/layer leaks/cross-slice private imports/undeclared neighbours, `typescript/consistent-type-assertions`, `import/no-cycle`, `import/no-mutable-exports`) reject their planted defects while valid negative controls pass with zero diagnostics.
- **Optional deeper testing:**
  - `@anomaly/tear` (`tests/tear/*.tear.ts`) for deterministic state-machine / concurrency model checking on fixed seeds + pinned failure replays.
  - `@hona/strobe` (`perf/*.bench.ts`) for CLI/runtime performance regression checks.
  - `test/types/{pass,fail}/` (`RhysSullivan/effect-discord-perms` pattern) for snapshot-tested public type-level contracts.

## Generating Repo-Local `.guides/effect/` & `CONTEXT.md`

Following Michael Arnaldi's `.guides/` pattern, Stargate's `.guides/effect/`, and `kitlangton/skills`'s branch-chooser layout, generate concise, repo-specific guides after running `mise run effect-source`:

| File | Purpose |
| --- | --- |
| `CONTEXT.md` (optional root) | Short ubiquitous domain vocabulary + "avoid these synonyms" table (`executor` / `cf-twitch` pattern) |
| `.guides/effect/README.md` | Precedence order, **task-to-guide branch chooser** ("read only the matching guide"), `mise run effect-source`, Effect 3 → 4 quick table |
| `.guides/effect/services-and-layers.md` | Repo's concrete `Context.Service` template (`Ref` state, `R = never`), slice key prefix, `src/app` composition rules |
| `.guides/effect/errors.md` | `Schema.TaggedError` taxonomy, redaction rules, boundary translation, interruption safety (`Effect.catchCauseIf` + `Cause.hasInterruptsOnly`) |
| `.guides/effect/config-and-logging.md` | `Config` / `ConfigProvider` usage, `Redacted` secrets, `Effect.log*` annotations & spans |
| `.guides/effect/resources-and-concurrency.md` | `acquireRelease`, `forkScoped`, shutdown ordering, bounded concurrency, idempotent retries |
| `.guides/effect/testing.md` | `bun:test` patterns, `TestClock`, `Layer.mock`, `ConfigProvider.fromUnknown`, temp SQLite/FS fixtures |
| `.guides/effect/anti-patterns.md` | Repo-specific anti-pattern list and PR review checklist |
| `.guides/effect/sources.md` | Exact installed `effect` version and primary references verified against `node_modules/effect/src` |

Keep `.guides/effect/` short, verified against the installed `effect` version, and free of stale Effect 3 examples.

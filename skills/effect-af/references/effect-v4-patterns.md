# Effect 4 Patterns & Ecosystem References

<!-- toc -->
## Contents

- [Effect 4.x API Quick Reference (verified against `effect@4.2.1`)](#effect-4x-api-quick-reference-verified-against-effect421)
- [Canonical Patterns](#canonical-patterns)
  - [1. Effect-Native Service & Scoped Layer (`R = never` methods)](#1-effect-native-service--scoped-layer-r--never-methods)
  - [2. Scoped Lock Without Effect → Promise → Effect](#2-scoped-lock-without-effect--promise--effect)
  - [3. Composing `AppLive` & Swapping Layers in `bun:test` with `TestClock`](#3-composing-applive--swapping-layers-in-buntest-with-testclock)
- [Community & Reference Sources](#community--reference-sources)
<!-- tocstop -->

## Effect 4.x API Quick Reference (verified against `effect@4.2.1`)

| Concept | Effect 4.2.1 API | Avoid (Effect 3 / Anti-pattern) |
| --- | --- | --- |
| Service definition | `class Foo extends Context.Service<Foo, FooShape>()("app/slice/Foo") { static readonly layer = ... }` | `Context.Tag`, `Context.GenericTag`, `Effect.Service`, `AsyncLocalStorage`, manual `deps` bags |
| Service construction | `Foo.of({ ... })` with `R = never` methods; `readonly check: Effect.Effect<...>` for 0-arg lazy Effects | Leaking `R` on methods; `check(): Effect.Effect<...>` thunks |
| Ambient defaults | `Context.Reference<T>("app/slice/Timing", { defaultValue: () => ... })` + `Effect.provideService` | `FiberRef`, `Effect.locally`, or hiding secrets/DBs behind defaults |
| Live & scoped Layer | `Layer.effect(Foo, Effect.gen(function* () { ... }))` / `Layer.effectDiscard` | `Layer.scoped` / `Layer.scopedDiscard` (Effect 3), constructing clients in callers |
| Scoped resource | `Layer.effect(Db, Effect.acquireRelease(open, close))` | Manual `try/finally` close in `main` or callers |
| Partial test fake | `Layer.mock(Foo, { onlyUsedMethod })` / `Layer.succeed(Foo, Foo.of(...))` | `mock.module`, global monkey-patching, `allowXForTest` flags |
| Config parsing | `Config.String("HOST")`, `Config.Redacted("TOKEN")`, `ConfigProvider.fromUnknown(...)` | `Config.string` / `Config.redacted` (Effect 3), scattered `process.env` |
| Typed error | `class FooError extends Schema.TaggedError<FooError>()("FooError", { ... }) {}` (default; `Data.TaggedError` only when non-serialized and `prefer-schema-tagged-error` is relaxed) | `Schema.TaggedErrorClass` (Effect 3), untyped `throw new Error(...)` |
| Named traced fn | `Effect.fn("Foo.op")(function* (arg) { ... })` / `Effect.fnUntraced` | Anonymous `async function` wrapping `Effect.gen` |
| Catch typed errors | `Effect.catch(...)` / `Effect.catchTag("FooError", ...)` / `Effect.catchFilter` | `Effect.catchAll` / `Effect.catchSome` (Effect 3), `try/catch` around `yield*` |
| Catch defects safely | `Effect.catchCauseIf((cause) => !Cause.hasInterruptsOnly(cause), ...)` | Swallowing fiber interruption or bare `try { ... } catch {}` |
| Forking fibers | `Effect.forkChild`, `Effect.forkScoped`, `Effect.forkDetach` | `Effect.fork`, `Effect.forkDaemon` (Effect 3), detached `void promise` |
| Callback / Promise bridge | `Effect.callback(...)`, `Effect.tryPromise({ try: (signal) => ..., catch })` (`signal` plain param) | `Effect.async` (Effect 3), ignoring `signal`, `signal = undefined` default |
| Captured context / host bridge | `Effect.context<R>()` + `Effect.runPromiseWith`, or `ManagedRuntime` at non-Effect host edge | `Effect.runtime`, `Runtime<R>` (Effect 3), nested `Effect.runPromise` inside Effects |
| HTTP client | `effect/http` (`HttpClient.HttpClient`, `HttpClient.filterStatusOk`, `HttpClientResponse.schemaBodyJson`, `FetchHttpClient.layer`) | Raw `fetch()` + `JSON.parse` + `as` casts |
| Retry / Backoff | `Effect.retry(eff, { times: 3, schedule: Schedule.exponential("100 millis").pipe(Schedule.jittered) })` | `Schedule.compose` (removed in Effect 4), `while (true) { await Bun.sleep(25); }` |
| JSON Schema for LLM tools | `Schema.toJsonSchemaDocument(S).schema` + `Schema.toCodecJson(S)`, `Schema.decodeUnknownEffect` | Hand-written JSON Schema, `Schema.decodeUnknownSync` inside Effects |
| Virtual clock in tests | `import { TestClock } from "effect/testing"` + `Effect.provide(TestClock.layer())` | Real `Bun.sleep` timers in unit tests |

## Canonical Patterns

### 1. Effect-Native Service & Scoped Layer (`R = never` methods)

```ts
import { Context, Effect, Layer, Schema } from "effect";

export class TeamsApiError extends Schema.TaggedError<TeamsApiError>()(
  "TeamsApiError",
  {
    operation: Schema.Literals(["replyWithCard", "updateCard"]),
    status: Schema.optionalKey(Schema.Number),
  },
) {}

export interface TeamsServiceContract {
  readonly replyWithCard: (
    thread: ThreadIdentity,
    card: AdaptiveCard,
  ) => Effect.Effect<string, TeamsApiError>;
  readonly updateCard: (
    thread: ThreadIdentity,
    messageId: string,
    card: AdaptiveCard,
  ) => Effect.Effect<void, TeamsApiError>;
}

export class TeamsService extends Context.Service<
  TeamsService,
  TeamsServiceContract
>()("app/teams/TeamsService") {
  // Dependencies are resolved once while building the layer so methods have R = never.
  static readonly layer = Layer.effect(
    TeamsService,
    Effect.gen(function* () {
      const config = yield* BotConfigService;

      const replyWithCard = Effect.fn("TeamsService.replyWithCard")(function* (
        thread: ThreadIdentity,
        card: AdaptiveCard,
      ) {
        return yield* Effect.tryPromise({
          try: (signal) => postCard(config, thread, card, signal),
          catch: (cause) =>
            new TeamsApiError({
              operation: "replyWithCard",
              status: extractHttpStatus(cause),
            }),
        });
      });

      const updateCard = Effect.fn("TeamsService.updateCard")(function* (
        thread: ThreadIdentity,
        messageId: string,
        card: AdaptiveCard,
      ) {
        yield* Effect.tryPromise({
          try: (signal) => patchCard(config, thread, messageId, card, signal),
          catch: (cause) =>
            new TeamsApiError({
              operation: "updateCard",
              status: extractHttpStatus(cause),
            }),
        });
      });

      return TeamsService.of({ replyWithCard, updateCard });
    }),
  );
}
```

### 2. Scoped Lock Without Effect → Promise → Effect

```ts
import { Effect } from "effect";

// Keep lock acquisition + finalizer registration atomic under an uninterruptible
// mask while making retry sleep interruptible and bounded by `maxAttempts`.
const withThreadLock = <A, E, R>(
  thread: ThreadIdentity,
  effect: Effect.Effect<A, E, R>,
  maxAttempts = 40,
) =>
  Effect.scoped(
    Effect.gen(function* () {
      const store = yield* BotStoreService;
      yield* Effect.uninterruptibleMask((restore) =>
        Effect.gen(function* () {
          for (let attempt = 1; attempt <= maxAttempts; attempt++) {
            const owner = store.tryAcquireThreadLock(thread);
            if (owner) {
              yield* Effect.addFinalizer(() =>
                Effect.sync(() => store.releaseThreadLock(thread, owner)),
              );
              return;
            }
            if (attempt === maxAttempts) {
              return yield* new LockBusyError({ thread });
            }
            yield* restore(Effect.sleep("25 millis"));
          }
        }),
      );
      return yield* effect;
    }),
  );
```

### 3. Composing `AppLive` & Swapping Layers in `bun:test` with `TestClock`

```ts
import { expect, test } from "bun:test";
import { Effect, Fiber, Layer } from "effect";
import { TestClock } from "effect/testing";

export function makeAppLayer(config: BotConfig) {
  const configLayer = Layer.succeed(BotConfigService, config);
  const storeLayer = BotStoreService.layer.pipe(Layer.provideMerge(configLayer));
  const teamsLayer = TeamsService.layer.pipe(Layer.provide(configLayer));
  const backendLayer = AgentBackendService.layer.pipe(Layer.provide(storeLayer));
  return Layer.mergeAll(storeLayer, teamsLayer, backendLayer, AdminOpsService.layer);
}

test("virtual time advances without sleeping", () =>
  Effect.runPromise(
    Effect.gen(function* () {
      const fiber = yield* Effect.forkChild(
        Effect.sleep("1 hour").pipe(Effect.as("done")),
      );
      yield* TestClock.adjust("1 hour");
      expect(yield* Fiber.join(fiber)).toBe("done");
    }).pipe(Effect.provide(TestClock.layer())),
  ));
```

In tests, provide a fresh Layer per test (`MyService.layerTest`, `Layer.succeed(MyService, MyService.of(...))`, or `Layer.mock(MyService, ...)` for strict partial fakes) — zero production test flags and zero `mock.module`.

## Community & Reference Sources

Use these primary references when deepening Effect 4 architecture or generating repo-local `.guides/effect/`:

- **Installed source first:** `node_modules/effect/AGENTS.md`, `node_modules/effect/ai-docs/src`, and `node_modules/effect/src` are the authoritative reference for the exact installed version.
- **Michael Arnaldi — Effect source & Office Hours:** `https://github.com/Effect-TS/effect` (clone as a read-only version-matched `.local/effect` checkout or subtree for `migration/v3-to-v4.md`, `SCHEMA.md`, `CONFIG.md`, and upstream tests; never import it), `https://github.com/Effect-TS/office-hours` (live-reviewed examples), `https://github.com/Effect-TS/tsgo` (`@effect/tsgo` 160-rule catalog + Oxlint presets), `https://github.com/Effect-TS/skills`, and generate module best-practice guides into repo-local `.guides/effect/`.
- **Dillon Mulroy — production backend DI & Effect SDKs:** `https://github.com/dmmulroy` (`shaledb`, `rex-sdk`, `cf-twitch`, `cf-workflow-pool`, `herdr-ts-sdk`, `overseer`, `anti-slop`), Effect Days talk *"Effect for Domains at Vercel"*, and *"Effect: the Good Parts"* video.
- **Rhys — Effect Atom, agent-written Effect & app frameworks:** `https://github.com/UsefulSoftwareCo/executor` (contracts/implementation split + custom Oxlint boundary plugin), `https://github.com/UsefulSoftwareCo/motel`, `https://github.com/RhysSullivan/effect-discord-perms`, `create-epoch-app` starter, Effect Atom, and Effect Days *"Building an Apps Framework on Effect"* talk.
- **Other high-signal Effect 4 production repos:** `https://github.com/anomalyco/opencode`, `https://github.com/alchemy-run/alchemy`, `https://github.com/livestorejs/livestore`, `https://github.com/joelhooks/rat-stack`, `https://github.com/backpine/effect-worker-mono`, `https://github.com/just-be-dev/cafe-stack`.
- **Docs, skills & guides:** `https://effect.website/docs/v4/` (Context & Layer docs — check `/docs/v4/` specifically because default pages target Effect 3), `https://github.com/kitlangton/skills` (`skills/effect`) and `https://github.com/kitlangton/effect-solutions`, and TypeOnce backend guide (`https://www.typeonce.dev/article/how-to-implement-a-backend-with-effect`, Effect 3 structure only — translate APIs to Effect 4).

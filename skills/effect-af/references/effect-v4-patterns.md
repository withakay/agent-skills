# Effect 4 Patterns & Ecosystem References

<!-- toc -->
## Contents

- [Effect 4.x API Quick Reference (verified against `effect@4.2.1`)](#effect-4x-api-quick-reference-verified-against-effect421)
- [Canonical Patterns](#canonical-patterns)
  - [1. Effect-Native Service & Scoped Layer](#1-effect-native-service--scoped-layer)
  - [2. Scoped Lock Without Effect → Promise → Effect](#2-scoped-lock-without-effect--promise--effect)
  - [3. Composing `AppLive` & Swapping Layers in Tests](#3-composing-applive--swapping-layers-in-tests)
- [Community & Reference Sources](#community--reference-sources)
<!-- tocstop -->

## Effect 4.x API Quick Reference (verified against `effect@4.2.1`)

| Concept | Effect 4 API | Avoid (Effect 3 / Anti-pattern) |
| --- | --- | --- |
| Service definition | `class Foo extends Context.Service<Foo, FooShape>()("app/Foo") {}` | `Context.Tag`, `AsyncLocalStorage`, manual `deps` bags |
| Live Layer | `Layer.effect(Foo, Effect.gen(function* () { ... }))` | Constructing clients inside business functions |
| Scoped resource | `Layer.effect(Db, Effect.acquireRelease(open, close))` | Manual `try/finally` close in `main` or callers |
| Typed error | `class FooError extends Data.TaggedError("FooError")<{ ... }> {}` | Untyped `throw new Error(...)` or `catch(() => undefined)` |
| Named traced fn | `Effect.fn("module.op")(function* (arg) { ... })` | Anonymous `async function` with manual spans |
| Catch all typed errors | `Effect.catch(...)` / `Effect.catchTag("FooError", ...)` | `Effect.catchAll` (Effect 3) or swallowing defects silently |
| Catch defects + errors | `Effect.catchCause(...)` + `Effect.tapCause(Effect.logError)` | Bare `try { ... } catch {}` |
| Interruption-aware Promise | `Effect.tryPromise({ try: (signal) => fetch(url, { signal }), catch })` | Ignoring `signal` or passing manual `AbortController` |
| Retry / Backoff | `Effect.retry(eff, Schedule.spaced("25 millis"))` | `while (true) { await Bun.sleep(25); }` |
| JSON Schema for LLM tools | `Schema.toJsonSchemaDocument(S).schema` + `Schema.toCodecJson(S)` | Hand-written JSON Schema duplicating Effect `Schema` |

## Canonical Patterns

### 1. Effect-Native Service & Scoped Layer

```ts
import { Context, Data, Effect, Layer } from "effect";

export class TeamsApiError extends Data.TaggedError("TeamsApiError")<{
  readonly operation: string;
  readonly status?: number;
  readonly cause?: unknown;
}> {}

export interface TeamsServiceShape {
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
  TeamsServiceShape
>()("app/TeamsService") {}

export const TeamsServiceLive = Layer.effect(
  TeamsService,
  Effect.gen(function* () {
    const config = yield* BotConfigService;
    return {
      replyWithCard: (thread, card) =>
        Effect.tryPromise({
          try: (signal) => postCard(config, thread, card, signal),
          catch: (cause) =>
            new TeamsApiError({ operation: "replyWithCard", cause }),
        }),
      updateCard: (thread, messageId, card) =>
        Effect.tryPromise({
          try: (signal) => patchCard(config, thread, messageId, card, signal),
          catch: (cause) =>
            new TeamsApiError({ operation: "updateCard", cause }),
        }),
    };
  }),
);
```

### 2. Scoped Lock Without Effect → Promise → Effect

```ts
const acquireLock = (store: Store, thread: ThreadIdentity) =>
  Effect.suspend(() => {
    const owner = store.tryAcquireThreadLock(thread);
    return owner
      ? Effect.succeed(owner)
      : Effect.fail(new LockBusyError({ thread }));
  }).pipe(Effect.retry(Schedule.spaced("25 millis")));

const withThreadLock = <A, E, R>(
  thread: ThreadIdentity,
  effect: Effect.Effect<A, E, R>,
) =>
  Effect.scoped(
    Effect.gen(function* () {
      const store = yield* BotStoreService;
      yield* Effect.acquireRelease(acquireLock(store, thread), (owner) =>
        Effect.sync(() => store.releaseThreadLock(thread, owner)),
      );
      return yield* effect;
    }),
  );
```

### 3. Composing `AppLive` & Swapping Layers in Tests

```ts
export function makeAppLayer(config: BotConfig) {
  const configLayer = Layer.succeed(BotConfigService, config);
  const storeLayer = BotStoreLive.pipe(Layer.provideMerge(configLayer));
  const teamsLayer = TeamsServiceLive.pipe(Layer.provide(configLayer));
  const backendLayer = AgentBackendLive.pipe(Layer.provide(storeLayer));
  return Layer.mergeAll(storeLayer, teamsLayer, backendLayer, AdminOpsLive);
}
```

In tests, swap only the boundary under test with `Layer.succeed(TeamsService, fakeTeams)` — zero production test flags.

## Community & Reference Sources

Use these primary references when deepening Effect architecture or generating repo-local `.guides/`:

- **Effect source & Office Hours (Michael Arnaldi):** `https://github.com/Effect-TS/effect` (clone/inspect as source-level pattern reference; Office Hours live-reviewed examples; generate module guides into `.guides/` when working in a dedicated Effect repo).
- **Production backend DI & Effect SDKs (Dillon Mulroy):** `https://github.com/dmmulroy` (`shaledb`, `rex-sdk`, `cf-workflow-pool`, `herdr-ts-sdk`, Vercel Domains talk, Effect Good Parts).
- **Agent-written Effect & app frameworks (Rhys):** `https://github.com/UsefulSoftwareCo/executor`, `create-epoch-app`, Effect Atom, Effect Days framework talks.
- **Documentation & guides:** `https://effect.website` (Context & Layer docs), Kit Langton Effect skill, TypeOnce backend guide.

# Alchemy & Effect AF Oxlint Toolchain Reference

<!-- toc -->
## Contents

- [Implicit State & Ambient Global Replacement Map](#implicit-state--ambient-global-replacement-map)
- [`@effect/tsgo` (`effecttsgo/*`) 160-Rule Catalog Highlights (`@effect/tsgo@0.79.0`)](#effecttsgo-effecttsgo-160-rule-catalog-highlights-effecttsgo0790)
  - [Verified Compatibility Matrix (as of 2026-12-19)](#verified-compatibility-matrix-as-of-2026-12-19)
  - [High-Value Effect 4 `effecttsgo/*` Rules](#high-value-effect-4-effecttsgo-rules)
  - [Effect 3-Only No-Ops & Deliberate `off` Rules](#effect-3-only-no-ops--deliberate-off-rules)
- [Verified Built-In `oxlint@1.98.0` Rules & Traps](#verified-built-in-oxlint1980-rules--traps)
- [Custom Oxlint JS Plugins & Community Ecosystem](#custom-oxlint-js-plugins--community-ecosystem)
- [Typed `oxfmt.config.ts`](#typed-oxfmtconfigts)
- [File Decomposition & Folder Discipline (Soft 500-Line Limit)](#file-decomposition--folder-discipline-soft-500-line-limit)
<!-- tocstop -->

Reference configuration patterns distilled from `alchemy-run/alchemy`, `Effect-TS/tsgo@0.79.0`, `Effect-TS/effect`, `dmmulroy` repos (`rex-sdk`, `shaledb`, `cf-twitch`, `anti-slop`), `UsefulSoftwareCo/executor`, Stargate, and live `oxlint@1.98.0` verification.

## Implicit State & Ambient Global Replacement Map

| Smell in `src/` | Effect 4 Replacement | Enforced By |
| --- | --- | --- |
| Module-level `let cache = null` or `const cache = new Map()` | `Ref.make(...)` / `SynchronizedRef` / `Cache` owned by a `Layer` | Custom `effect-af/no-module-mutable-state`, `import/no-mutable-exports` |
| `AsyncLocalStorage` / `node:async_hooks` | `Context.Service` + `Effect.provideService` (or `Context.Reference` for safe defaults) | `eslint/no-restricted-imports` (`node:async_hooks`, `async_hooks`) |
| `Date.now()` / `new Date()` | `Clock.currentTimeMillis` / `DateTime.now` | `effecttsgo/global-date`, `effecttsgo/global-date-in-effect`, `eslint/no-restricted-globals` (`Date`) |
| `Math.random()` / `randomUUID()` | `Random` / `SecureRandom` from `effect/crypto` | `effecttsgo/global-random`, `effecttsgo/global-random-in-effect`, `effecttsgo/crypto-random-uuid`, `effecttsgo/crypto-random-uuid-in-effect` |
| `process.env["FOO"]` | `Config.String("FOO")` / `Config.Redacted(...)` + `ConfigProvider` | `effecttsgo/process-env`, `effecttsgo/process-env-in-effect`, `node/no-process-env` |
| `fetch(url, ...)` / `globalThis.fetch` / `axios` / `undici` | `effect/http` `HttpClient` + `FetchHttpClient.layer` | `effecttsgo/global-fetch`, `effecttsgo/global-fetch-in-effect`, `eslint/no-restricted-globals` (`checkGlobalObject: true`), `eslint/no-restricted-imports` |
| `JSON.parse` / `JSON.stringify` / `as Record<string, unknown>` | `Schema.decodeUnknownEffect` + `Schema.fromJsonString` | `effecttsgo/global-json`, `effecttsgo/global-json-in-effect`, `typescript/consistent-type-assertions` (`"never"`) |
| `setTimeout` / `setInterval` / `AbortController` | `Effect.sleep`, `Effect.timeout`, `Schedule`, `Effect.abortSignal` | `effecttsgo/global-timers`, `effecttsgo/global-timers-in-effect`, `effecttsgo/abort-controller-in-effect`, `eslint/no-restricted-globals` |
| `console.log` / `console.error` | `Effect.log*` / `Console.log` | `effecttsgo/global-console`, `effecttsgo/global-console-in-effect`, `eslint/no-console` |
| `Schema.decodeUnknownSync` in Effect | `Schema.decodeUnknownEffect` / `Schema.decodeEffect` | `effecttsgo/schema-sync`, `effecttsgo/schema-sync-in-effect`, `effecttsgo/prefer-typed-schema-decoder` |
| `new Error(...)` / `catch: (e) => e` / `Effect.try(fn)` without `catch` | `Schema.TaggedError` (default; `Data.TaggedError` only if `prefer-schema-tagged-error` is relaxed) | `effecttsgo/unknown-in-effect-catch`, `effecttsgo/global-error-in-effect-failure`, `effecttsgo/effect-try-without-catch`, `effecttsgo/extends-native-error`, `effecttsgo/prefer-schema-tagged-error` |
| `async` / `await` / top-level `await` / `new Promise` / `Promise.all` | `Effect.fn`, `Effect.gen`, `Effect.forEach(..., { concurrency })` | `oxc/no-async-await`, `node/no-top-level-await`, `effecttsgo/async-function`, `effecttsgo/new-promise`, `effecttsgo/promise-all-in-effect`, `effecttsgo/promise-race-in-effect`, `eslint/no-restricted-globals` |
| `Effect.runPromise` outside entrypoints / `mock.module` / bare `Effect` in `bun:test` | Compose in `src/app`, launch in `src/main.ts`, `Layer.mock` + `Effect.runPromise` in tests | Custom `effect-af/no-run-effect-outside-entrypoint`, `effect-af/no-bun-test-module-mock`, `effect-af/test-returns-promise` |

## `@effect/tsgo` (`effecttsgo/*`) 160-Rule Catalog Highlights (`@effect/tsgo@0.79.0`)

`@effect/tsgo` ships 160 type-aware Oxlint rules plus official presets (`@effect/tsgo/oxlint-presets`: `recommended` [103 rules], `strict`, `correctness`, `antipattern`, `effect-native`, `style`, `maintainers`) and runs Effect-patched `tsrs`, `tsc`, and `oxlint` binaries without mutating `node_modules`:

- Primary fast typecheck: `bun x --bun --no-install effect-tsgo tsrs --noEmit`
- Fallback Go-native typecheck: `bun x --bun --no-install effect-tsgo tsc --noEmit`
- Type-aware Effect lint: `bun x --bun --no-install effect-tsgo oxlint -c oxlint.config.ts --type-aware --deny-warnings src tests scripts tools`
  - Uses `oxlint-tsgolint` when installed, or falls back directly to the Effect-patched `tsrs` binary when `oxlint-tsgolint` is omitted (also selectable via `--tsrs-lint`).
  - **Avoid duplicate diagnostics:** if `tsconfig.json` includes the `@effect/language-service` plugin for editor quick-fixes, set `"diagnostics": false` in that plugin block when Oxlint owns Effect diagnostics.
  - **Per-rule knobs:** all `effecttsgo/*` Oxlint rules are `RuleNoConfig`; options such as `brandedSchemaClasses`, `allowedUnstableApis`, `allowedExperimentalApis`, `barrelImportPackages`, `namespaceImportPackages`, and `keyPatterns` are read from `tsconfig.json`'s `@effect/language-service` plugin block.

### Verified Compatibility Matrix (as of 2026-12-19)

Always verify `@effect/tsgo`'s live README (`npm view @effect/tsgo readme`) before pinning versions. For `@effect/tsgo@0.79.0`:

| Package | Latest / Supported Versions |
| --- | --- |
| `effect` | `4.2.1` |
| `bun` / `@types/bun` | `1.5.0` |
| `@effect/tsgo` | `0.79.0` |
| `tsrs` | `7.1.0-rc.5`, `7.1.0` |
| `typescript` | `7.0.2`, `7.1.0-beta`, `7.1.1-rc`, `7.1.2`, `7.2.0-dev.20261217.1` |
| `oxlint` / `@oxlint/plugins` | `1.97.0`, `1.98.0` (keep `@oxlint/plugins` exact-matched to `oxlint`) |
| `oxlint-tsgolint` | `7.1.2000` (optional when running type-aware rules via `tsrs`) |
| `oxfmt` | `0.83.0` |

### High-Value Effect 4 `effecttsgo/*` Rules

Prefer extending `recommended` (or declaring an explicit list) and promoting Effect AF invariants to `"error"` rather than enabling `strict` or `effect-native` blindly (which turn on noisy suggestion rules like `prefer-effect-array`/`record`/`string` and `schema-class-missing-brand`):

- **Correctness, Services, Layers & Lifecycle:** `class-self-mismatch`, `missing-effect-context`, `missing-effect-error`, `missing-layer-context`, `leaking-requirements`, `service-not-as-class`, `layer-merge-all-with-dependencies`, `multiple-effect-provide`, `strict-effect-provide` (off only in `src/main.ts`, `src/app/**`, `tests/**`, `scripts/**`), `floating-effect`, `floating-effect-in-vitest`, `missing-return-yield-star`, `missing-star-in-yield-effect-gen`, `return-effect-in-gen`, `run-effect-inside-effect`, `run-of-exit-to-run-exit`, `try-catch-in-effect-gen`, `acquire-release-disposable`, `promise-in-effect-success`, `lazy-promise-in-effect-sync`, `promise-all-in-effect`, `promise-race-in-effect`, `effect-in-failure`, `effect-in-void-success`, `duplicate-package`, `outdated-api`, `obsolete-match-import`, `obsolete-schema-import`.
- **Typed Errors:** `any-unknown-in-error-context`, `unknown-in-effect-catch`, `global-error-in-effect-catch`, `global-error-in-effect-failure`, `effect-try-without-catch`, `unsafe-effect-type-assertion`, `extends-native-error`, `prefer-schema-tagged-error`, `error-payload-shadows-name`.
- **Ambient Globals (both outside-Effect and `-in-effect` variants in `src/**`):** `async-function`, `new-promise`, `abort-controller-in-effect`, `crypto-random-uuid`, `crypto-random-uuid-in-effect`, `global-console`, `global-console-in-effect`, `global-date`, `global-date-in-effect`, `global-fetch`, `global-fetch-in-effect`, `global-json`, `global-json-in-effect` (replaces deprecated `prefer-schema-over-json`), `global-random`, `global-random-in-effect`, `global-timers`, `global-timers-in-effect`, `process-env`, `process-env-in-effect`.
- **Schema Hygiene:** `schema-sync`, `schema-sync-in-effect`, `prefer-typed-schema-decoder`, `schema-struct-with-tag`, `schema-class-object-literal`, `schema-literal-non-finite`, `schema-opaque-instance-member`, `overridden-schema-constructor`, `redundant-schema-tag-identifier`, `empty-schema-struct-in-tool`, `new-schema-class`, `instance-of-schema`, `prefer-schema-type-property`.
- **Idiomatic Simplification:** `all-of-map-to-for-each`, `for-loop-push-to-for-each`, `catch-all-tag-dispatch-to-catch-tag`, `catch-all-to-map-error`, `catch-chain-to-first-success-of`, `catch-conditional-refail-to-catch-if`, `catch-die-to-or-die`, `catch-if-tag-to-catch-tag`, `catch-refail-to-tap-error`, `catch-tag-to-catch-reason`, `catch-to-ignore`, `catch-to-or-else-succeed`, `catch-unfailable-effect`, `effect-do-notation`, `effect-fn-iife`, `effect-fn-implicit-any`, `effect-fn-opportunity`, `effect-gen-uses-adapter`, `effect-map-flatten`, `effect-map-void`, `effect-sleep-zero-to-yield-now`, `effect-succeed-with-void`, `flat-map-ignored-param-to-and-then`, `flat-map-to-map`, `flat-map-to-tap`, `map-some-to-as-some`, `match-effect-to-map-both`, `match-effect-to-match`, `missed-pipeable-opportunity`, `multiple-catch-tag`, `nested-effect-gen-yield`, `option-match-to-from-option`, `prefer-succeed-some-or-none`, `provide-layer-succeed-to-provide-service`, `race-first-with-sleep-to-timeout`, `redundant-map-error`, `redundant-or-die`, `sync-to-succeed`, `timeout-catch-tag-to-timeout-or-else`, `unnecessary-arrow-block`, `unnecessary-effect-gen`, `unnecessary-fail-yieldable-error`, `unnecessary-pipe`, `unnecessary-pipe-chain`, `unnecessary-typeof-type`.

### Effect 3-Only No-Ops & Deliberate `off` Rules

- **Effect 3-only rules (no-ops on Effect 4 — omit from Effect 4 greenfield configs):** `generic-effect-services`, `non-object-effect-service-type`, `scope-in-layer-effect`, `missing-effect-service-dependency`, `schema-union-of-literals`.
- **Deprecated rule:** `prefer-schema-over-json` — use `global-json` + `global-json-in-effect` instead.
- **Deliberately `"off"` unless opted in:** `no-static-layer-on-service` (conflicts with `static readonly layer` on `Context.Service`), `schema-class-missing-brand` (default warn, no autofix; turn on only if adopting nominal Schema brands), `schema-number` (default warn; rewrites `Schema.Number` to `Schema.Finite`), `prefer-unsafe-constructor` (default warn), `lazy-effect` (enable `"error"` if enforcing readonly lazy Effect properties; turn `"off"` if exporting 0-arg Layer factories), `missing-concurrency-option` (optional strict concurrency discipline), `prefer-effect-array` / `prefer-effect-record` / `prefer-effect-string` (semantic caveats).

## Verified Built-In `oxlint@1.98.0` Rules & Traps

- **Rules verified PRESENT and essential for Effect AF:**
  - `oxc/no-async-await` + `node/no-top-level-await` (required together because `oxc/no-async-await` does not catch top-level `await`).
  - `eslint/no-restricted-globals`: supports `{ globals: [...], checkGlobalObject: true }` so both `fetch` and `globalThis.fetch` / `globalThis.Promise` are rejected.
  - `eslint/no-restricted-imports`: supports `paths` and `patterns` (`group` with leading `**/` globs and order-sensitive negations `!**/slice/index` — Rust regex rejects lookahead/lookbehind). Use it to ban `node:async_hooks` / `async_hooks` (ALS), `zod`, `axios`, `undici`, `node-fetch`, `got`, `bun:test` in `src/**`, and cross-slice private imports.
  - `typescript/consistent-type-assertions: ["error", { assertionStyle: "never" }]` + `typescript/no-unnecessary-type-assertion` + `typescript/no-unsafe-type-assertion` (eliminates `as Record<string, unknown>` and `as unknown as T` casts natively).
  - `import/no-cycle` (requires `"import"` in `plugins` — silently no-ops without it; misses dynamic `import()` cycles, so pair with an architecture test), `import/no-mutable-exports`, `import/no-self-import`, `import/no-duplicates`.
  - `unicorn/filename-case: ["error", { case: "kebabCase" }]` (checks basenames only, `index.ts` exempt).
  - `node/no-process-env`, `eslint/no-console`, `eslint/no-throw-literal`, `eslint/no-var`, `eslint/prefer-const`, `eslint/no-nested-ternary`, `eslint/curly: ["error", "all"]`, `eslint/complexity: ["error", 15]`, `eslint/max-depth: ["error", 3]`, `eslint/max-params: ["error", 5]`, `eslint/max-lines: ["error", { max: 1000, skipBlankLines: true }]`.
  - TypeScript strictness: `typescript/no-explicit-any`, `typescript/no-non-null-assertion`, `typescript/ban-ts-comment`, `typescript/no-floating-promises`, `typescript/no-misused-promises`, `typescript/await-thenable`, `typescript/no-unsafe-return`, `typescript/prefer-optional-chain`, `typescript/require-array-sort-compare`, `typescript/restrict-template-expressions`, `typescript/switch-exhaustiveness-check`, `typescript/unbound-method`.
- **Rules that DO NOT exist natively in `oxlint@1.98.0` (never put in stock config):** `eslint/no-restricted-syntax`, `import/no-restricted-paths`, `import/no-internal-modules`, `eslint/no-mutable-exports` (use `import/no-mutable-exports`).
- **Override replacement trap:** Oxlint `overrides` **replace** a rule's options rather than merging with base rules. Always compose shared base `bannedImports` into every override that configures `eslint/no-restricted-imports`.

## Custom Oxlint JS Plugins & Community Ecosystem

Because `@effect/tsgo` has zero rules for `AsyncLocalStorage`, module-level mutable state, `bun:test` `mock.module`, bare-Effect `bun:test` returns, `Effect.run*` outside entrypoints, `Promise` in service interfaces, `Cause.hasInterruptsOnly` in `catchCause`, or slice file placement, pair `oxlint.config.ts` with a lightweight `jsPlugins` module (`@oxlint/plugins` exact-pinned to `oxlint`; read `context.options` inside `create(context)` or visitors, never inside `createOnce(context)` in 1.98.0):

- **Minimal zero-dep custom plugin (`tools/oxlint/effect-af.ts`):** `no-module-mutable-state`, `no-run-effect-outside-entrypoint`, `no-bun-test-module-mock`, `test-returns-promise`, `no-promise-in-service-contract`, `no-service-constructor-imports`, `require-context-key`, `slice-file-placement`, `catch-cause-guard`, `no-test-only-flag`.
- **Optional community Oxlint JS plugins (single-file AST rules complementing `@effect/tsgo`):**
  - `dmmulroy/anti-slop` (MIT, vendored `tools/oxlint/anti-slop/`; generic rules are also migrating into `@cloudflare/oxlint-config`; `anti-slop/effect/` adds `no-manual-effect-error-tag`, `no-manual-tag-comparison`, `no-manual-tagged-construction`, `no-service-constructor-imports`, `prefer-effect-match`).
  - `oxlint-plugin-effect` (`cevr/effect-oxlint`), `@doubleloop-io/oxlint-plugin-effect`, `@enfect/oxlint`.
  - Folder/boundary plugins: `oxlint-plugin-boundaries`, `oxlint-plugin-go-internal`, `eslint-plugin-check-file` (ships official Oxlint example).

## Typed `oxfmt.config.ts`

```ts
import { defineConfig, type OxfmtConfig } from "oxfmt";

export default defineConfig({
  semi: true,
  singleQuote: false,
  tabWidth: 2,
  useTabs: false,
  printWidth: 80,
  endOfLine: "lf",
  trailingComma: "all",
  sortPackageJson: true,
  insertFinalNewline: true,
  sortImports: {
    newlinesBetween: false,
  },
} satisfies OxfmtConfig);
```

## File Decomposition & Folder Discipline (Soft 500-Line Limit)

Avoid top-level mechanism folders (`src/services/`, `src/schemas/`, `src/layers/`, `src/errors/`). Organize by vertical domain slice (`src/<slice>/`) and decompose any > 500-line slice along real cohesion boundaries:

1. **Contracts & Schemas (`schemas.ts` / `errors.ts`):** Pure Effect Schemas, branded IDs, and `Schema.TaggedError` definitions.
2. **Service & Layers (`service.ts`):** `Context.Service` contract, `static readonly layer`, and `static readonly layerTest` (keep `R = never` methods).
3. **Private Mechanics (`internal/*.ts`):** Isolated SQL/protocol/domain helpers unreachable from sibling slices (blocked by Oxlint `no-restricted-imports` + `tests/architecture.test.ts`).
4. **Public Entrypoint (`index.ts`):** Explicit public slice exports only (no cross-slice runtime wiring).

# Toolchain, Quality Gates & CI Reference

<!-- toc -->
## Contents

- [Verified Latest Stack Snapshot (2026-12-19)](#verified-latest-stack-snapshot-2026-12-19)
- [Tool Pins & Task Runner (`mise.toml` + `package.json` + `Makefile`)](#tool-pins--task-runner-misetoml--packagejson--makefile)
- [Package Hygiene (`bunfig.toml` + `dependabot.yml` + `arbitre.yaml`)](#package-hygiene-bunfigtoml--dependabotyml--arbitreyaml)
- [Typechecking (`@effect/tsgo` + `tsrs` + `typescript`)](#typechecking-effecttsgo--tsrs--typescript)
- [Linting, Custom Plugin & Formatting (`effect-tsgo oxlint` + `tools/oxlint/` + `oxfmt`)](#linting-custom-plugin--formatting-effect-tsgo-oxlint--toolsoxlint--oxfmt)
  - [Verified Built-In vs Non-Existent `oxlint@1.98.0` Rules](#verified-built-in-vs-non-existent-oxlint1980-rules)
  - [Zero-Dep Typed Custom Plugin (`tools/oxlint/effect-af.ts`)](#zero-dep-typed-custom-plugin-toolsoxlinteffect-afts)
  - [Optional Community Plugins](#optional-community-plugins)
- [Git Hooks (`prek.toml` + `pre-push-main.sh`)](#git-hooks-prektoml--pre-push-mainsh)
- [GitHub Actions CI & Red-Main Policy](#github-actions-ci--red-main-policy)
<!-- tocstop -->

## Verified Latest Stack Snapshot (2026-12-19)

Always query npm / GitHub releases and `@effect/tsgo`'s supported package matrix (`npm view @effect/tsgo readme`) before scaffolding. Snapshot verified on 2026-12-19:

| Component | Package / Tool | Verified Version | Notes |
| --- | --- | --- | --- |
| Runtime | `bun` (`mise.toml`, `engines.bun`, `packageManager`) | `1.5.0` | Pair with `@types/bun@1.5.0`; use `bun x --bun --no-install` so Node is not required |
| Effect | `effect` | `4.2.1` | Core includes `effect/http`, `effect/http-api`, `effect/rpc`, `effect/cli`, `effect/sql`, `effect/testing`, `effect/schema` |
| Effect LSP / Wrapper | `@effect/tsgo` | `0.79.0` | Ships 160 `effecttsgo/*` Oxlint rules + Effect-patched `tsrs`, `tsc`, `oxlint` without mutating `node_modules` (Linux glibc required; musl not supported by `@effect/tsgo`) |
| Fast Typechecker | `tsrs` | `7.1.0` | Supported by `@effect/tsgo@0.79.0` (`7.1.0-rc.5`, `7.1.0`) |
| Fallback Compiler | `typescript` | `7.1.2` | Native Go compiler + `typescript/{async,ast}` AST API; supported by `@effect/tsgo@0.79.0` (`7.0.2`..`7.1.2`) |
| Linter & Plugin SDK | `oxlint` + `@oxlint/plugins` | `1.98.0` | Supported by `@effect/tsgo@0.79.0` (`1.97.0`, `1.98.0`); pin `@oxlint/plugins` exact-matched to `oxlint` |
| Type-Aware Engine | `oxlint-tsgolint` | `7.1.2000` | Optional when `tsrs` is installed (`effect-tsgo oxlint` runs type-aware rules directly on `tsrs`) |
| Formatter | `oxfmt` | `0.83.0` | Typed `oxfmt.config.ts` with `sortImports` + `sortPackageJson` |
| Hook Runner | `prek` | `0.6.1` | Fast Rust pre-commit / pre-push runner (never Husky) |
| Secret Scanner | `gitleaks` | `8.30.1` | Runs against full Git index snapshot in `pre-commit` and CI |
| Workflow Linter | `arbitre` (`jdx/arbitre`) + `shellcheck` | `3.1.0` / `0.11.0` | Rust v3 successor to `jactionlint`; pin `"github:jdx/arbitre"` in `mise.toml` for compatibility across `mise` versions; offline validation (`--strict-exit --no-online`) paired with `.github/arbitre.yaml` |
| Optional Model Testing | `@anomaly/tear` | `0.4.0` | Deterministic concurrency / state-machine exploration |
| Optional Benchmarking | `@hona/strobe` | `0.44.1` | Head-to-head CLI / runtime perf comparisons |

## Tool Pins & Task Runner (`mise.toml` + `package.json` + `Makefile`)

- `mise.toml` owns system tool pins (`bun`, `prek`, `gitleaks`, `"github:jdx/arbitre"`, `shellcheck`) and top-level task orchestration (`deps`, `start`, `typecheck`, `typecheck-tsc`, `lint`, `format`, `test`, `check`, `check-affected`, `effect-source`, `hooks-install`, `hooks`, `workflow-check`).
- `package.json` owns exact JS/TS package pins (`effect`, `@effect/tsgo`, `tsrs`, `typescript`, `@types/bun`, `oxlint`, `@oxlint/plugins`, `oxfmt`), `engines.bun`, `packageManager`, and the underlying Bun scripts.
- All local JS CLI invocations use `bun x --bun --no-install` so Bun loads `oxlint.config.ts`, `oxfmt.config.ts`, and `tools/oxlint/*.ts` natively without requiring a system Node `>= 22.18.0` binary.
- `Makefile` delegates every target to `mise run "$@" -- $(ARGS)` and defaults plain `make` to `help` (`.DEFAULT_GOAL := help`). Never duplicate task implementations in `Makefile`.

## Package Hygiene (`bunfig.toml` + `dependabot.yml` + `arbitre.yaml`)

- `bunfig.toml` enforces:
  - `exact = true` (every installed version is pinned exactly).
  - `minimumReleaseAge = 86400` (24-hour supply-chain cooldown).
  - Explicit `minimumReleaseAgeExcludes` listing every platform optional binary by exact package name (Bun does not expand scoped globs in `minimumReleaseAgeExcludes`).
- `.github/dependabot.yml` matches `cooldown.default-days: 1`.
- `.github/arbitre.yaml` sets `strict-exit: true`, declares the required PR check (`Quality checks`), and sets `rules.dependabot-cooldown.days: 1` so `arbitre`'s 7-day default does not reject the 1-day Dependabot cooldown.

## Typechecking (`@effect/tsgo` + `tsrs` + `typescript`)

- **Primary gate (`typecheck`):** `bun x --bun --no-install effect-tsgo tsrs --noEmit -p tsconfig.json && bun x --bun --no-install effect-tsgo tsrs --noEmit -p tsconfig.tools.json` — checks both application/test/script code and the `tools/oxlint/*.ts` plugin/override helper without patching Bun's shared global store (`Effect-TS/tsgo` #746).
- **Parity fallback (`typecheck:tsc`):** `bun x --bun --no-install effect-tsgo tsc --noEmit -p tsconfig.json && bun x --bun --no-install effect-tsgo tsc --noEmit -p tsconfig.tools.json` — runs the native Go TypeScript 7 compiler in CI and on demand.
- **`tsconfig.json` & `tsconfig.tools.json`:**
  - Full strictness (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noPropertyAccessFromIndexSignature`, `noImplicitOverride`, `noImplicitReturns`, `noFallthroughCasesInSwitch`, `noUnusedLocals`, `noUnusedParameters`, `allowUnreachableCode: false`, `allowUnusedLabels: false`, `isolatedModules`, `noUncheckedSideEffectImports`, `verbatimModuleSyntax`, `skipLibCheck: true`, `noEmit: true`).
  - Omit only `oxlint.config.ts` from `include` because stock `oxlint` types do not declare the runtime-injected `"effecttsgo"` plugin name unless `effect-tsgo patch --oxlint` was run; typecheck `tools/**/*.ts` strictly via `tsconfig.tools.json`.
  - Set `"plugins": [{ "name": "@effect/language-service", "diagnostics": false }]` so Effect diagnostics are reported once by `effect-tsgo oxlint` (never double-reported by `tsrs`) while preserving `tsconfig.json` plugin option knobs (`brandedSchemaClasses`, `allowedUnstableApis`, `allowedExperimentalApis`) and editor completions.

## Linting, Custom Plugin & Formatting (`effect-tsgo oxlint` + `tools/oxlint/` + `oxfmt`)

- **Single strict lint command (`lint`):**
  ```sh
  bun x --bun --no-install effect-tsgo oxlint -c oxlint.config.ts --type-aware --deny-warnings src tests scripts tools && bun x --bun --no-install oxfmt --check
  ```
- **Effect 4 `effecttsgo/*` rules:** `assets/oxlint.config.ts.template` enables the verified Effect 4 rule set at `"error"` (dropping the 5 Effect 3-only no-ops `generic-effect-services`, `non-object-effect-service-type`, `scope-in-layer-effect`, `missing-effect-service-dependency`, `schema-union-of-literals`, and deprecated `prefer-schema-over-json`, while adding `effect-try-without-catch`, `prefer-schema-tagged-error`, `global-json` / `global-json-in-effect`, `async-function`, `new-promise`, `promise-all-in-effect`, `promise-race-in-effect`, `for-loop-push-to-for-each`, `empty-schema-struct-in-tool`, and both outside-Effect and `-in-effect` ambient global rules).
- **Formatting (`oxfmt.config.ts`):** Typed `defineConfig({ ... } satisfies OxfmtConfig)` with `semi: true`, `singleQuote: false`, `tabWidth: 2`, `printWidth: 80`, `trailingComma: "all"`, `sortPackageJson: true`, and `sortImports: { newlinesBetween: false }`.

### Verified Built-In vs Non-Existent `oxlint@1.98.0` Rules

- **Verified present and enabled in `assets/oxlint.config.ts.template`:**
  - `oxc/no-async-await` + `node/no-top-level-await` (required together — `oxc/no-async-await` misses top-level `await`).
  - `eslint/no-restricted-globals` with `{ globals: [...], checkGlobalObject: true }` (`Promise`, `fetch`, `setTimeout`, `setInterval`, `AbortController`, `Date` — catches `globalThis.*` too).
  - `eslint/no-restricted-imports` banning `node:async_hooks` / `async_hooks`, `zod`, `axios`, `undici`, `node-fetch`, `got`, `superagent`, `bun:test` in `src/**` (plus subpath patterns `zod/**`, `axios/**`, etc.) AND enforcing folder/slice/neighbour boundaries via `tools/oxlint/architecture-overrides.ts` using local relative/alias prefixes (`./`, `../`, `@/`, `~/`) so slice names never collide with third-party packages like `effect/http`. Every override preserves base banned imports because Oxlint overrides replace rule options.
  - `typescript/consistent-type-assertions: ["error", { assertionStyle: "never" }]` + `typescript/no-unnecessary-type-assertion` + `typescript/no-unsafe-type-assertion`.
  - `import/no-cycle` (requires `"import"` in `plugins`; pair with `tests/architecture.test.ts` for dynamic `import()` cycles), `import/no-mutable-exports`, `import/no-self-import`, `import/no-duplicates`.
  - `unicorn/filename-case: ["error", { case: "kebabCase" }]` (basenames only; `index.ts` auto-exempt).
  - `node/no-process-env`, `eslint/no-console`, `eslint/no-throw-literal`, `eslint/no-var`, `eslint/prefer-const`, `eslint/no-nested-ternary`, `eslint/curly: ["error", "all"]`, `eslint/complexity: ["error", 15]`, `eslint/max-depth: ["error", 3]`, `eslint/max-params: ["error", 5]`, `eslint/max-lines: ["error", { max: 1000, skipBlankLines: true }]`.
- **Verified ABSENT in `oxlint@1.98.0` (never configure natively):** `eslint/no-restricted-syntax`, `import/no-restricted-paths`, `import/no-internal-modules`, `eslint/no-mutable-exports` (use `import/no-mutable-exports`).

### Zero-Dep Typed Custom Plugin (`tools/oxlint/effect-af.ts`)

Shipped as `assets/effect-af-oxlint-plugin.ts.template` using real `@oxlint/plugins` ESTree types (zero `as` casts, typechecked by `tsconfig.tools.json`, using `create(context)` to avoid the 1.98.0 `createOnce` null-options bug). Production rules are scoped strictly to `src/**/*.ts` and test rules strictly to `tests/**/*.ts`:

| Rule | Scope | Enforces |
| --- | --- | --- |
| `effect-af/no-module-mutable-state` | `src/**/*.ts` | Bans module-scope `let`/`var` and module-scope `const x = new Map\|Set\|WeakMap\|WeakSet()`. |
| `effect-af/no-run-effect-outside-entrypoint` | `src/**/*.ts` (off on `policy.hostBridges`) | Bans all 12 Effect 4.2.1 `Effect.run*` APIs (`runPromise*`, `runSync*`, `runFork*`, `runCallback*`) and `Layer.launch` across named, aliased, namespace (`effect` / `effect/Effect` / `effect/Layer`), and `.pipe(...)` forms. |
| `effect-af/no-promise-in-service-contract` | `src/**/*.ts` | Rejects `Promise` / `PromiseLike` return types on `Context.Service` inline shapes and exported interfaces/types in `src/*/service.ts` and `src/contracts/**`. |
| `effect-af/no-service-constructor-imports` | `src/**/*.ts` | Bans importing or re-exporting `make*` / `create*` constructors from local `service` or `internal/` modules (named, default, and namespace access), while allowing pure schema/lib factories and `src/app/` composition helpers. |
| `effect-af/require-context-key` | `src/**/*.ts` | Enforces exact string equality `"<app>/<slice>/<ClassName>"` on `Context.Service` classes (no regex metacharacter interpolation). |
| `effect-af/slice-file-placement` | `src/**/*.ts` | Restricts slice root files to `index.ts`, `service.ts`, `errors.ts`, `schemas.ts` and rejects any non-`internal/` subdirectory inside a domain slice. |
| `effect-af/catch-cause-guard` | `src/**/*.ts` | Rejects opaque `Effect.catchCause` handlers and requires inline handlers to check `Cause.hasInterruptsOnly(cause)` with imported `Cause` and re-fail via `Effect.failCause(cause)` (guiding toward `Effect.catchCauseIf`). |
| `effect-af/no-test-only-flag` | `src/**/*.ts` | Bans `allow*ForTest` / `*ForTest` / `*TestOnly` identifiers in production modules. |
| `effect-af/no-bun-test-module-mock` | `tests/**/*.ts` | Bans `mock.module(...)` from `bun:test` (named, aliased, and namespace imports). |
| `effect-af/test-returns-promise` | `tests/**/*.ts` | Rejects `bun:test` `test`/`it` callbacks (named, aliased, or namespace) returning an unexecuted `Effect`, while allowing `Effect.runPromise(...)` and `.pipe(..., Effect.runPromise)`. |

### Optional Community Plugins

- `dmmulroy/anti-slop` (MIT, vendored `tools/oxlint/anti-slop/`; generic rules also moving to `@cloudflare/oxlint-config`; `anti-slop/effect/` adds `no-manual-effect-error-tag`, `no-manual-tag-comparison`, `no-manual-tagged-construction`, `prefer-effect-match`).
- `oxlint-plugin-effect` (`cevr/effect-oxlint`), `@doubleloop-io/oxlint-plugin-effect`, `oxlint-plugin-boundaries`, `oxlint-plugin-go-internal`, `eslint-plugin-check-file`.

## Git Hooks (`prek.toml` + `pre-push-main.sh`)

- `prek.toml` installs `pre-commit` + `pre-push` (`fail_fast = true`).
- `pre-commit`: built-in hygiene, full-index `gitleaks` snapshot (`git checkout-index`), `arbitre` workflow validation (reading `.github/arbitre.yaml`), and `mise run check-affected`.
- `pre-push`: executable `scripts/hooks/pre-push-main.sh` acts as a single-ref `origin/main` ancestry guard using Prek's `PRE_COMMIT_REMOTE_BRANCH` and `PRE_COMMIT_TO_REF` environment contract (Prek 0.6.1 invokes `pre-push` hooks with the first pushed ref containing commits; rely on GitHub branch protection / repository rulesets for `main` protection and multi-ref enforcement).

## GitHub Actions CI & Red-Main Policy

- Pin GitHub Actions to full commit SHAs with version comments.
- `check.yml` runs on `pull_request` and `push` to `main`: `mise install`, `mise run deps`, `mise run hooks`, `mise run typecheck-tsc` (TS 7 Go parity across `tsconfig.json` and `tsconfig.tools.json`), and full `mise run test` in an isolated `TMPDIR`.
- `flag-red-main` runs on `push` to `main`: opens/updates a `red-main` issue on failure and auto-closes it when `main` turns green.

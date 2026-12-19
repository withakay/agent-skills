# Project Contract & Encoded Folder Structures

<!-- toc -->
## Contents

- [Project Inputs](#project-inputs)
- [Ecosystem Folder-Structure Consensus](#ecosystem-folder-structure-consensus)
- [Default Archetype: Single-Package Vertical-Slice Layout](#default-archetype-single-package-vertical-slice-layout)
- [Monorepo Variant (Design Blueprint & Required Adaptations)](#monorepo-variant-design-blueprint--required-adaptations)
- [Two-Tier Mechanical Folder & Architecture Enforcement](#two-tier-mechanical-folder--architecture-enforcement)
  - [Layer Ordering & Rule of Three (from Stargate)](#layer-ordering--rule-of-three-from-stargate)
  - [Tier 1: Editor-Speed Oxlint (`oxlint.config.ts` + `tools/oxlint/`)](#tier-1-editor-speed-oxlint-oxlintconfigts--toolsoxlint)
  - [Tier 2: Authoritative Bun Test (`tests/architecture.test.ts` + `tests/effect-fence.test.ts`)](#tier-2-authoritative-bun-test-testsarchitecturetestts--testseffect-fencetestts)
- [Dependency & Pin Policy](#dependency--pin-policy)
- [First Verification Checklist](#first-verification-checklist)
<!-- tocstop -->

## Project Inputs

Ask for, infer, or choose clean defaults for:

- **Application slug (`__APP_SLUG__`):** lowercase kebab-case identifier (e.g. `acme-service`) used in service keys `"__APP_SLUG__/<slice>/<Name>"`, `Makefile` help, and CI `mktemp` prefixes (never use a scoped npm name like `@acme/service` here).
- **Package & CLI names:** npm `__PKG_NAME__` (may be scoped), optional CLI `__BIN_NAME__` (`package.json` `"bin"`), and GitHub `__OWNER__/__REPO__`.
- **Archetype:** single-package vertical-slice app (default, directly backed by `assets/`) vs monorepo (only when >= 2 deployables or independently consumed contracts exist).
- **Runtime shape:** CLI (`effect/cli`), long-running daemon/worker (`Layer.launch`), HTTP/RPC API (`effect/http` / `effect/http-api` / `effect/rpc`), or library (`"exports"` + `src/index.ts`, omitting `src/main.ts` and `hostBridges`).
- **Persistence:** none, synchronous `bun:sqlite` behind a scoped `Context.Service` Layer, or `effect/sql` / Postgres.
- **Optional modules:** `CONTEXT.md` ubiquitous glossary, vendored `dmmulroy/anti-slop` JS rules, `@anomaly/tear` deterministic model tests, `@hona/strobe` perf benchmarks, `test/types/` compile-time type tests, or `scripts/check-private-terms.ts`.

## Ecosystem Folder-Structure Consensus

Informed by 20+ production Effect 4 repositories (`aiconsultancy/stargate`, `alchemy-run/alchemy`, `Effect-TS/effect`, `Effect-TS/office-hours`, `anomalyco/opencode`, `livestorejs/livestore`, `joelhooks/rat-stack`, `backpine/effect-worker-mono`, `just-be-dev/cafe-stack`, `UsefulSoftwareCo/executor`, `UsefulSoftwareCo/motel`, `dmmulroy/{rex-sdk,shaledb,cf-twitch,herdr-ts-sdk,cf-workflow-pool,overseer}`, `RhysSullivan/effect-discord-perms`, `kitlangton/{skills,mail-control,effect-institute}`):

| Pattern | Consensus | Why |
| --- | --- | --- |
| **No top-level mechanism folders** | Avoid `src/services/`, `src/schemas/`, `src/layers/`, `src/errors/` | Scatters every feature across 4 folders and hides ownership (`cafe-stack`, Stargate, `executor`, `cf-twitch`). |
| **Vertical slice owns its full contract + implementation** | Put `schemas.ts`, `errors.ts`, `service.ts`, `index.ts`, and `internal/` inside `src/<slice>/` | One cohesive capability per directory; private mechanics stay unreachable cross-slice (`executor` `contracts/`+`implementation/`, Stargate slices, `dmmulroy` capability modules). |
| **Single composition root** | Only `src/app/` composes cross-slice Layers; only declared `hostBridges` (`src/main.ts`) run Effects | Prevents duplicate resources, broken Layer memoisation, and ad-hoc `Effect.provide` (`Effect-TS/office-hours`, Stargate, `mail-control`). |
| **Flat single-package first** | Do not start with a monorepo unless >= 2 deployables or independent contract consumers exist | Eliminates workspace/catalog/build-graph overhead on day 1 (`cafe-stack`, `motel`, `rex-sdk`). |
| **Kebab-case filenames + explicit public entrypoints** | Enforce `unicorn/filename-case: kebabCase` and declared public files (`index.ts`, `service.ts`) | Eliminates case-sensitivity bugs across macOS/Linux and deep private imports (`stargate`, `cf-twitch`, `opencode`). |

## Default Archetype: Single-Package Vertical-Slice Layout

```text
<app>/
├── .agents/
│   └── skills/
│       └── thermo-nuclear-code-quality-review/
│           ├── LICENSE        # MIT license from cursor/plugins@37a77f767cd0a409a746e00bff005f6a9166d218
│           ├── NOTICE.md      # upstream URL, pinned commit SHA, license, and local edits
│           └── SKILL.md       # thermos review skill
├── .github/
│   ├── arbitre.yaml           # strict-exit + required check name + dependabot-cooldown: 1 day
│   ├── dependabot.yml
│   └── workflows/
│       └── check.yml
├── .gitleaks.toml
├── .gitignore                 # ignores node_modules/, .local/, .arbitre/, coverage/, *.sqlite*, tests/.effect-fence-tmp/
├── .guides/
│   └── effect/                # branch-chooser README.md + focused Effect 4 guides tailored to <app>
├── AGENTS.md                  # concise commands, invariants, review policy, links to .guides/effect/
├── CONTEXT.md                 # optional ubiquitous domain glossary & avoid-list (executor/cf-twitch pattern)
├── Makefile                   # thin forwarding wrapper to mise (.DEFAULT_GOAL := help)
├── bunfig.toml                # exact = true, minimumReleaseAge = 86400 + explicit platform excludes
├── mise.toml                  # system tool pins (bun, prek, gitleaks, arbitre, shellcheck) + tasks
├── oxfmt.config.ts            # typed Oxfmt config
├── oxlint.config.ts           # calls buildArchitectureOverrides(policy) + effecttsgo/* + tools/oxlint/effect-af.ts
├── package.json               # exact JS/TS pins, engines.bun, packageManager, scripts (bun x --bun --no-install)
├── prek.toml                  # pre-commit (hygiene, gitleaks, arbitre, check) + pre-push ancestry guard
├── tsconfig.json              # strict TS 7 + @effect/language-service (diagnostics: false when Oxlint owns them)
├── tsconfig.tools.json        # strict TS 7 checking for tools/**/*.ts
├── scripts/
│   ├── effect-source.ts       # clones Effect-TS/effect@<installed> into .local/effect
│   └── hooks/
│       ├── affected-tests.ts  # optional import-graph affected test runner as repo scales
│       └── pre-push-main.sh   # executable: single-ref origin/main ancestry guard
├── tools/
│   └── oxlint/
│       ├── architecture-overrides.ts  # pure policy -> Oxlint override builder (tested by architecture.test.ts)
│       └── effect-af.ts               # zero-dep typed @oxlint/plugins Effect AF + folder placement plugin
├── src/
│   ├── main.ts                # default sole hostBridge (Layer.launch / Effect.runPromiseExit)
│   ├── app/                   # composition root ONLY (wires slice Layers; zero business logic)
│   │   └── layer.ts
│   ├── config/                # Config + ConfigProvider + validated AppConfig service
│   │   └── index.ts
│   ├── contracts/             # optional shared wire/API contracts (HttpApi / RpcGroup) depending ONLY on lib/shared
│   ├── <slice>/               # one vertical domain slice per capability (starter default: src/widgets/)
│   │   ├── index.ts           # public slice surface ONLY
│   │   ├── service.ts         # Context.Service + static readonly layer / layerTest (+ Service.of)
│   │   ├── errors.ts          # Schema.TaggedError classes
│   │   ├── schemas.ts         # single-source-of-truth Effect Schemas & branded IDs
│   │   └── internal/          # ALL private slice modules (blocked cross-slice by Oxlint + arch test)
│   ├── shared/                # dependency-free shared domain types (Rule of Three: >= 3 consuming slices)
│   └── lib/                   # domain-free Effect helpers (Rule of Three: >= 3 consuming slices)
└── tests/
    ├── architecture.test.ts   # TS 7 AST graph, boundaries, Rule of Three, cycles, parity, doc drift
    ├── architecture-policy.json
    ├── effect-fence.test.ts   # isolated mkdtempSync planted-bug fence test (--no-ignore=vcs)
    ├── support/               # shared fakes, in-memory HttpClient, test helpers (non-*.test.ts)
    └── <slice>.test.ts        # bun:test suites using fresh Layers + TestClock
```

If the app includes an **Effect UI** frontend (per `Effect-TS/effect/ai-docs` + `cafe-stack`), keep it isolated under `src/ui/` (`entry.ts` providing platform Layers only, `App.ts`, `routes.ts`, `domain/`, and `<slice>/{services,queries,components}` with zero cross-slice UI imports).

## Monorepo Variant (Design Blueprint & Required Adaptations)

Adopt a workspace monorepo ONLY when the project has >= 2 deployable surfaces (e.g., API + worker + CLI + web) or independently consumed contracts (`backpine/effect-worker-mono`, `anomalyco/opencode`, `joelhooks/rat-stack`, `UsefulSoftwareCo/executor`, `dmmulroy/shaledb`):

```text
<app>/
├── apps/
│   ├── api/src/{index.ts,runtime.ts,config.ts,http/handlers.ts}   # thin composition root + handlers
│   ├── cli/src/{main.ts,commands/}                                # effect/cli over shared contracts/services
│   └── worker/src/{index.ts,runtime.ts}                           # optional background/queue worker
├── packages/
│   ├── domain/src/<slice>/{schemas,errors,service,index}.ts       # pure schemas, errors, service contracts (effect only)
│   ├── contracts/src/{http.ts,rpc.ts}                             # HttpApi / RpcGroup + wire errors (depends on domain only)
│   ├── db/src/{client.ts,schema/,queries/}                        # persistence Layer implementations
│   └── platform/src/                                              # runtime/cloud adapters
├── tools/oxlint/{architecture-overrides,effect-af}.ts             # shared custom Oxlint plugin
├── oxlint.config.ts                                               # root lint config with package-direction overrides
└── tests/architecture.test.ts                                     # workspace boundary + cycle checks
```

Monorepo dependency direction: `apps/* -> contracts / db / platform -> domain`; `contracts -> domain`; `domain -> effect` only.

Because the shipped `assets/*.template` files assume a root `src/`, adapting them to a monorepo requires:

1. **Workspace manifest & package manager:** Use Bun workspaces with root `catalog` for internal app-only monorepos, or pnpm + Turborepo catalogs (updating `mise.toml`, `prek.toml`, and `check.yml` to pnpm) when publishing packages to npm.
2. **TypeScript references:** Keep `tsconfig.base.json` at root and per-package `tsconfig.json` files (project references + `tsrs -b`).
3. **Lint & placement globs:** Point `package.json` `lint` at `apps packages tests scripts tools`, anchor `oxlint.config.ts` overrides to `packages/*/src/**/*.ts` and `apps/*/src/**/*.ts`, and update `slice-file-placement` / `architecture.test.ts` to walk workspace roots and check package export boundaries instead of a single root `src/`.

## Two-Tier Mechanical Folder & Architecture Enforcement

### Layer Ordering & Rule of Three (from Stargate)

Declare every directory's layer in `tests/architecture-policy.json` using strict downward-only dependency order:

```text
lib (0) -> shared (1) -> contracts (2) -> config (3) -> slices (4) -> transports (5, optional) -> app (6)
```

- A lower-layer file may **never** import a higher layer. `src/contracts/` holds shared wire/API schemas, `HttpApi` / `RpcGroup` definitions, and wire errors depending only on `lib` and `shared` (never slice implementations); domain slices import contracts. If a surface needs slice-specific adapters/handlers above slices, add an optional `transports` layer above `slices` and below `app`.
- Cross-slice imports require **both**: (1) target file is listed in target slice's `public` (`index.ts` or `service.ts`), AND (2) target slice is listed in source slice's `neighbours`.
- **Rule of Three (enforced in `tests/architecture.test.ts`, counting distinct non-shared consuming slices — never files, `lib`/`shared`, or tests):**
  - Any file in `src/lib/` or `src/shared/` consumed by `< 3` distinct slices fails `rule-three:underused:<file>`.
  - Any non-public, non-`retained` file in a domain slice consumed by `>= 3` distinct slices fails `rule-three:extract:<file>`. Mark owner stores/services explicitly in `retained: { "src/<slice>/internal/store.ts": "store" | "service" }` to exempt them from forced promotion.
- **Size ceiling:** soft 500-line guideline (review flag), hard 1,000 non-blank-line cap enforced by both `oxlint.config.ts` and `tests/architecture.test.ts`. Start greenfield repos with zero baseline exceptions and zero `largeFiles`.

### Tier 1: Editor-Speed Oxlint (`oxlint.config.ts` + `tools/oxlint/`)

Gives immediate IDE/CLI feedback with actionable error messages:

- `tools/oxlint/architecture-overrides.ts` reads `tests/architecture-policy.json` directly and generates per-slice `eslint/no-restricted-imports` overrides (enforcing layer direction, `neighbours`, and declared `public` entrypoints via local relative/alias prefixes `./`, `../`, `@/`, `~/` so slice names like `http` or `sql` never collide with `effect/http` or `effect/sql`), plus the runtime-boundary override directly from `policy.hostBridges`. Every override preserves `SRC_BANNED_IMPORT_PATHS` and subpath patterns (`zod/**`, `axios/**`, `node:async_hooks/**`, etc.) because Oxlint overrides replace rule options.
- Enforces `import/no-cycle` (`plugins: ["import"]`) and `unicorn/filename-case` (`kebabCase` basenames).
- Anchors overrides strictly to `src/**/*.ts`, `tests/**/*.ts`, `scripts/**/*.ts`, and `tools/**/*.ts` so test/script relaxations can never match nested directories inside `src/`.
- Uses typed `tools/oxlint/effect-af.ts` (`@oxlint/plugins` exact-matched to `oxlint`, typechecked by `tsconfig.tools.json`) for 8 production rules on `src/**/*.ts` (`no-module-mutable-state`, `no-run-effect-outside-entrypoint`, `no-promise-in-service-contract`, `no-service-constructor-imports`, `require-context-key`, `slice-file-placement` blocking both unexpected root files and non-`internal/` subdirectories, `catch-cause-guard`, `no-test-only-flag`) and 2 test rules on `tests/**/*.ts` (`no-bun-test-module-mock`, `test-returns-promise`).

### Tier 2: Authoritative Bun Test (`tests/architecture.test.ts` + `tests/effect-fence.test.ts`)

Covers whole-tree invariants Oxlint cannot reliably express on its own:

- **Policy semantics & override parity:** validates layer names, neighbour names, unique dirs, owned `public`/`retained` paths, and `hostBridges` ownership; imports `buildArchitectureOverrides` directly from `tools/oxlint/architecture-overrides.ts` to prove policy drives Oxlint overrides.
- **Directory, extension & slice completeness:** scans every directory and file under `src/`, failing on non-kebab-case directories, undeclared directories, non-`internal/` subdirectories inside domain slices, non-regular files/symlinks, unexpected file extensions, unowned files, or missing required files (`index.ts`, `service.ts`, `errors.ts`, `schemas.ts`).
- **TypeScript 7 AST graph, Rule of Three & zero cycles:** parses `src/` using `typescript/async` + `typescript/ast` (static imports, re-exports, `import type`, `import(...)`, `require(...)`, `import = require(...)`, rejecting nonliteral dynamic imports, absolute/`file:` imports, symlinks, and unresolved local imports), resolves via `Bun.resolveSync`, and enforces exact layer order, public entrypoints, neighbours, Rule of Three + `retained`, and zero cycles.
- **Non-blank line ceiling & doc path drift:** enforces <= 1,000 non-blank lines and verifies `src/...` code spans and Markdown links in `AGENTS.md`, `README.md`, `docs/**/*.md`, and `.guides/effect/**/*.md` exist on disk.
- **Planted-bug fence (`tests/effect-fence.test.ts`):** creates an isolated `mkdtempSync` workspace under `tests/.effect-fence-tmp/`, augments policy with a second slice (`billing`) and a declared `hostBridge` (`src/webhook-bridge.ts`), runs real `bun x --bun --no-install effect-tsgo oxlint -c oxlint.config.ts --no-ignore=vcs --type-aware --deny-warnings --format json src tests`, verifies `number_of_files` is non-zero, and asserts every planted violation fails with its exact rule ID while valid negative controls pass cleanly.

## Dependency & Pin Policy

- Resolve latest stable versions at scaffold time and verify `@effect/tsgo`'s supported `tsrs` / `oxlint` / `typescript` matrix (`npm view @effect/tsgo readme`).
- Keep `bunfig.toml` (`exact = true`, `minimumReleaseAge = 86400`) aligned with `.github/dependabot.yml` (`cooldown.default-days: 1`) and `.github/arbitre.yaml` (`dependabot-cooldown.days: 1`).
- Keep `@oxlint/plugins` pinned to the exact same version as `oxlint` whenever using `jsPlugins`.
- Never use scoped globs (`@tsrs/*`, `@effect/*`) in `bunfig.toml`'s `minimumReleaseAgeExcludes` — list every platform binary explicitly because Bun does not expand globs there.

## First Verification Checklist

**Greenfield repository (before `bun.lock` exists):**

```sh
git init -b main
mise trust                 # after reviewing mise.toml
mise install
mise exec -- bun install   # generates bun.lock (commit bun.lock)
mise run effect-source     # clones Effect-TS/effect@<installed> into .local/effect
make format                # format rendered templates before first check
make check                 # tsrs (app + tools) + oxlint + oxfmt --check + bun test (incl. architecture + effect-fence)
make typecheck-tsc         # Go-native TypeScript 7 parity (app + tools)
make hooks-install
make hooks                 # prek run --all-files (hygiene, gitleaks, arbitre, check)
bun outdated               # confirm zero unintentional stale pins
```

**Existing checkout & CI (with committed `bun.lock`):**

```sh
mise install
make deps                  # bun install --frozen-lockfile
mise run effect-source
make hooks
make typecheck-tsc
make test
```

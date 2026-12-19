---
name: effect-project-template
description: Create, scaffold, retrofit, or audit a TypeScript + Effect 4 + Bun project based on the Stargate engineering template and production Effect 4 ecosystem conventions. Use when asked to scaffold a new Effect project, start a Bun + Effect 4 service/CLI/daemon/API, adopt Stargate's vertical-slice layout and quality gates, encode Effect folder structures mechanically, or wire up latest Effect 4, effect-af idioms, Bun, mise, Makefile, tsrs, @effect/tsgo, Oxlint (effecttsgo/* + custom effect-af JS plugin + anti-slop), Oxfmt, Prek hooks, architecture tests, planted-bug fence tests, .guides/effect/, and trunk-based GitHub Actions CI. Not for .NET/React projects (use aicd-project-template) or non-Effect TypeScript repos.
metadata:
  version: "1.2.0"
  last-reviewed: "2026-12-19"
  primary-spec: "https://agentskills.io/specification"
---

# Effect Project Template (Stargate + Effect AF)

<!-- toc -->
## Contents

- [Workflow](#workflow)
- [Non-Negotiables](#non-negotiables)
- [Maintenance](#maintenance)
<!-- tocstop -->

Use this skill to scaffold a new Effect 4 (`effect@4.x`) + Bun TypeScript repository or retrofit an existing one with Stargate's vertical-slice engineering layout, mechanically enforced folder structures, and `effect-af` quality gates — without copying Stargate-specific business code (Slack, Teams, IRC, or agent-adapter logic).

> **Archetype scope:** The executable starter files in `assets/` target the **single-package vertical-slice** archetype directly. When scaffolding the **monorepo variant**, follow the workspace layout and adaptation rules in `references/project-contract.md` (workspace `package.json`, per-package `tsconfig.json`, and workspace-aware Oxlint/architecture paths).

## Workflow

1. **Gather project inputs** (infer clean defaults when omitted):
   - Application slug (`__APP_SLUG__`, kebab-case, e.g. `acme-service` — used in service keys `"__APP_SLUG__/<slice>/<Name>"`, `Makefile` help, and CI `mktemp`).
   - npm package name (`__PKG_NAME__`, e.g. `acme-service` or `@acme/service`), optional CLI `bin` name (`__BIN_NAME__`), and GitHub repository (`__OWNER__/__REPO__`).
   - Repository archetype: **single-package vertical-slice app** (default, backed directly by `assets/`) or **monorepo variant** (only when >= 2 deployables or independently consumed contracts exist).
   - Runtime shape: CLI (`effect/cli`), long-running daemon/worker (`Layer.launch`), HTTP/RPC API (`effect/http` / `effect/http-api` / `effect/rpc`), or library (`exports` + public `src/index.ts`, omitting `src/main.ts` / `Layer.launch`).
   - Persistence: none, synchronous `bun:sqlite` behind a scoped Layer, or `effect/sql` / Postgres.
   - Optional modules: `CONTEXT.md` ubiquitous glossary, vendored `dmmulroy/anti-slop` Oxlint rules, `@anomaly/tear` model tests, `@hona/strobe` benchmarks, or `test/types/` compile-time type tests.
2. **Read the three references before writing files:**
   - [`references/project-contract.md`](references/project-contract.md): folder structures (single-package + monorepo blueprint), layer order, Rule of Three, two-tier enforcement, and bootstrap checklist.
   - [`references/effect-architecture.md`](references/effect-architecture.md) (plus `$effect-af` when authoring code): `Context.Service` + `Ref` state, `ConfigProvider`, `Schema.TaggedError`, `.local/effect`, `.guides/effect/`, `bun:test` + `TestClock`, and planted-bug fence contract.
   - [`references/toolchain-and-gates.md`](references/toolchain-and-gates.md): Bun, `mise.toml`, `Makefile`, `package.json`, `bunfig.toml`, `tsrs` + `@effect/tsgo@0.79.0`, `oxlint@1.98.0` + `tools/oxlint/{architecture-overrides,effect-af}.ts`, `oxfmt`, `prek`, `gitleaks`, `arbitre`, Dependabot, and CI.
3. **Resolve latest compatible versions before writing manifests.**
   Query npm, GitHub releases, and `@effect/tsgo`'s supported package matrix (`npm view @effect/tsgo readme`) for latest `bun`, `effect`, `@effect/tsgo`, `tsrs`, `typescript`, `@types/bun`, `oxlint`, `@oxlint/plugins` (must exact-match `oxlint`), `oxfmt`, `prek`, `gitleaks`, `arbitre` (`jdx/arbitre`), and `shellcheck`. Pin the newest compatible versions and note any compatibility hold.
4. **Render starter assets** (replacing `__APP_SLUG__`, `__PKG_NAME__`, and `__OWNER__/__REPO__`, and replacing the starter `widgets` slice with the target domain slice(s)):

   | Asset template | Destination path | Notes |
   | --- | --- | --- |
   | `assets/package.json.template` | `package.json` | Add `"bin"` for CLI apps or `"exports"` for libraries |
   | `assets/mise.toml.template` | `mise.toml` | System tool pins + task definitions |
   | `assets/Makefile.template` | `Makefile` | Thin forwarding wrapper |
   | `assets/bunfig.toml.template` | `bunfig.toml` | `exact = true`, `minimumReleaseAge = 86400` + explicit platform excludes |
   | `assets/tsconfig.json.template` | `tsconfig.json` | Strict TS 7 + `@effect/language-service` (`diagnostics: false`) |
   | `assets/tsconfig.tools.json.template` | `tsconfig.tools.json` | Strict TS 7 config covering `tools/**/*.ts` |
   | `assets/gitignore.template` | `.gitignore` | Ignores `.local/`, `tests/.effect-fence-tmp/`, SQLite sidecars |
   | `assets/gitleaks.toml.template` | `.gitleaks.toml` | Default gitleaks ruleset |
   | `assets/github-dependabot.yml.template` | `.github/dependabot.yml` | Daily updates with 1-day cooldown |
   | `assets/github-arbitre.yaml.template` | `.github/arbitre.yaml` | `strict-exit: true`, required check name, and `dependabot-cooldown.days: 1` |
   | `assets/github-check.yml.template` | `.github/workflows/check.yml` | Quality checks + `red-main` tracking |
   | `assets/oxlint.config.ts.template` | `oxlint.config.ts` | `effecttsgo/*` + verified built-ins + `tools/oxlint/*` |
   | `assets/architecture-overrides.ts.template` | `tools/oxlint/architecture-overrides.ts` | Pure policy-driven Oxlint override builder (shared with arch test) |
   | `assets/effect-af-oxlint-plugin.ts.template` | `tools/oxlint/effect-af.ts` | 10-rule typed `@oxlint/plugins` Effect AF plugin |
   | `assets/oxfmt.config.ts.template` | `oxfmt.config.ts` | Typed Oxfmt config |
   | `assets/prek.toml.template` | `prek.toml` | `pre-commit` + `pre-push` hook definitions |
   | `assets/pre-push-main.sh.template` | `scripts/hooks/pre-push-main.sh` | Run `chmod +x scripts/hooks/pre-push-main.sh` |
   | `assets/effect-source.ts.template` | `scripts/effect-source.ts` | Clones `Effect-TS/effect@<installed>` into `.local/effect` |
   | `assets/architecture-policy.json.template` | `tests/architecture-policy.json` | Single source of truth for layers, slices, neighbours, `retained`, `hostBridges` |
   | `assets/architecture.test.ts.template` | `tests/architecture.test.ts` | TS 7 AST graph, boundaries, Rule of Three, cycles, parity, doc drift |
   | `assets/effect-fence.test.ts.template` | `tests/effect-fence.test.ts` | Isolated planted-bug fence test (`--no-ignore=vcs`) |
   | `assets/AGENTS.md.template` | `AGENTS.md` | Agent commands, folder/Effect rules, and review policy |

5. **Create the required starter application source and test files** matching `tests/architecture-policy.json`:
   - `src/main.ts` (process entrypoint calling `Effect.runPromiseExit` / `Layer.launch` — omit for pure libraries)
   - `src/app/layer.ts` (cross-slice Layer composition root)
   - `src/config/index.ts` (`Config` + `ConfigProvider` validated `AppConfig` service)
   - For each declared domain slice (default `widgets`): `src/<slice>/index.ts`, `src/<slice>/service.ts`, `src/<slice>/errors.ts`, `src/<slice>/schemas.ts`
   - At least one slice unit test `tests/<slice>.test.ts` using fresh Layers and `TestClock`.
   - Vendor Cursor's MIT-licensed review skill into `.agents/skills/thermo-nuclear-code-quality-review/{LICENSE,NOTICE.md,SKILL.md}` from `https://github.com/cursor/plugins/tree/37a77f767cd0a409a746e00bff005f6a9166d218/thermos` (copy `LICENSE` and `SKILL.md`, and write `NOTICE.md` recording the upstream URL, commit SHA, MIT license, and any local edits).
6. **Bootstrap tools, lockfile, Effect source, and guides:**
   - **Greenfield repo (no `bun.lock` yet):**
     ```sh
     git init -b main
     mise trust                  # after reviewing mise.toml
     mise install
     mise exec -- bun install    # resolves and writes bun.lock (commit bun.lock)
     mise run effect-source      # clones Effect-TS/effect@<installed> into .local/effect
     ```
   - **Existing checkout (with committed `bun.lock`):**
     ```sh
     mise install
     make deps                   # bun install --frozen-lockfile
     mise run effect-source
     ```
   - Generate concise repo-local guides under `.guides/effect/` with a branch-chooser `README.md` (and optional `CONTEXT.md`) verified against `node_modules/effect/AGENTS.md` and `node_modules/effect/src`.
7. **Format and verify end-to-end before handing off:**
   ```sh
   make format
   make check          # effect-tsgo tsrs (app + tools), effect-tsgo oxlint, oxfmt --check, bun test
   make typecheck-tsc  # Go-native TypeScript 7 parity (app + tools)
   make hooks-install
   make hooks          # prek run --all-files (hygiene, gitleaks, arbitre, check)
   bun outdated
   ```
   - Run `$effect-af-code-quality-review` on the initial scaffold when bootstrapping real domain code.

## Non-Negotiables

- **Latest Bun & supply-chain hygiene:** Pin latest Bun (`>=1.5.0`) in `mise.toml`, `package.json` (`engines.bun` + `packageManager`), and CI. Run local toolchain scripts via `bun x --bun --no-install` so Node is not required. Use `bunfig.toml` with `exact = true` and `minimumReleaseAge = 86400`, listing fast-moving toolchain packages and their platform optional binaries explicitly because Bun does not expand scoped globs in `minimumReleaseAgeExcludes`.
- **Clear tool/task ownership:** `mise.toml` owns system tool pins (`bun`, `prek`, `gitleaks`, `arbitre`, `shellcheck`) and task commands; `package.json` owns exact JS/TS package pins and scripts; `Makefile` is strictly a thin forwarding wrapper with `.DEFAULT_GOAL := help`.
- **Hooks via Prek + offline workflow linting:** Use `prek.toml` (`pre-commit` + `pre-push`, including full-index `gitleaks`, `arbitre` with `.github/arbitre.yaml`, typecheck/lint/tests, and executable `scripts/hooks/pre-push-main.sh` single-ref ancestry guard). Never add Husky.
- **Fast Effect-aware typechecking & linting:** Run `effect-tsgo tsrs --noEmit` across both `tsconfig.json` and `tsconfig.tools.json` (keeping `effect-tsgo tsc --noEmit` as `typecheck:tsc` parity; set `"diagnostics": false` in `tsconfig.json`'s `@effect/language-service` plugin so Oxlint is the sole Effect diagnostics owner). Run `effect-tsgo oxlint -c oxlint.config.ts --type-aware --deny-warnings src tests scripts tools` with Effect 4 `effecttsgo/*` rules, verified built-in Oxlint rules, policy-generated overrides (`tools/oxlint/architecture-overrides.ts`), and the typed `tools/oxlint/effect-af.ts` plugin. Format with `oxfmt` (`oxfmt.config.ts`). Never add Biome or ESLint.
- **Mechanically encoded folder structure:** Never create top-level mechanism folders (`src/services/`, `src/schemas/`, `src/layers/`, `src/errors/`). Organize by vertical slice (`src/<slice>/{index,service,errors,schemas,internal/}`) with `src/app/` as the sole cross-slice composition root and declared `hostBridges` (`src/main.ts` by default) as the sole `Effect.run*` / `Layer.launch` boundary. Enforce both via policy-driven Oxlint overrides + `tools/oxlint/effect-af.ts` AND `tests/architecture.test.ts` (TS 7 AST graph, layer order, public entrypoints, neighbours, Rule of Three + `retained`, directory/extension checks, zero cycles, size caps, and doc `src/` path drift).
- **Effect 4 AF by default:** Use `Context.Service` + `static readonly layer` / `layerTest` + `Service.of(...)` with `R = never` methods, `Ref` (never mutable closure `Map`/module `let`), `Config` + `ConfigProvider`, `Schema.TaggedError`, `Effect.acquireRelease` + `Scope`, `effect/http`, `Effect.catchCauseIf((cause) => !Cause.hasInterruptsOnly(cause), ...)` at fault barriers, and `Schema` at every boundary.
- **Tests without mocks + planted-bug fence:** Use `bun:test` returning `Effect.runPromise(...)` (never a raw `Effect`), fresh Layers per test, `Layer.mock` for partial fakes, `TestClock` from `effect/testing`, real temp SQLite/FS via `Effect.acquireRelease`, zero `mock.module`, zero production `allow*ForTest` flags, and `tests/effect-fence.test.ts` (running in an isolated `mkdtempSync` workspace with `--no-ignore=vcs`) proving every custom `effect-af/*` rule and key `effecttsgo/*` / built-in / cross-slice invariants reject planted bugs while valid controls pass cleanly.
- **Trunk-based PR workflow:** Never commit directly to `main`; use Conventional Commits, squash-merge PRs, one independent `thermo-nuclear-code-quality-review` attestation per PR head, advisory third-party reviews, and `red-main` tracking on `main`.

## Maintenance

Before making major revisions to this skill, re-check `https://agentskills.io/specification` and verify the live `@effect/tsgo` supported package matrix (`npm view @effect/tsgo readme`), `oxlint` built-in rules (`oxlint --rules`), and latest `effect`, `bun`, `tsrs`, `oxlint`, `@oxlint/plugins`, `oxfmt`, `prek`, and `arbitre` (`jdx/arbitre`) releases.

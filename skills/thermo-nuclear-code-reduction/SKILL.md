---
name: thermo-nuclear-code-reduction
description: Use when asked to make a whole repository or a large area much smaller in any language or stack, to reach a line-count or percentage target, or to aggressively remove overly complex, speculative (YAGNI), or low-value code and tautological tests without losing function. Triggers include "thermo-nuclear code reduction", "halve this codebase", and "cut 20% of the code". Not for tidying recently changed code (`code-simplifier`), pruning only recently changed tests (`test-simplifier`), or review without edits.
---

# Thermo-nuclear code reduction

Make a codebase much smaller while it keeps doing everything it does. Delete whole concepts, not lines. A lower number that hides a lost behaviour is a failure.

Survey first. The right cuts depend on the stack, its installed versions, and the conventions of this project, not on a general list.

## 1. Survey the project

Read before you edit, and write down what you find:

- **Stack:** languages, frameworks, package manager, and the lowest version that the project supports. That version decides which built-in features you can use, not the version on this computer.
- **Conventions:** agent and contributor instructions, linter and formatter settings, and how neighbouring code does the same thing. If a skill for this stack is available, load it.
- **Checks:** the commands for tests, types, lint, and build. Run them. Fix or report a red baseline before you cut.
- **Outside users:** commands, HTTP routes, plugins, names that are loaded at run time, files and database rows that a released version wrote, and the exports that the manifest or the documentation names as public. These stay, also if nothing inside the repository uses them. Every other name is internal, also if the language lets others import it, so it can go. If a published library does not say what is public, ask.
- **Size:** lines by area (product, tests, tooling, generated), the largest files, and the most complex functions. Count formatted code with one comment-aware tool, such as `tokei`, `scc`, or `cloc`. If none is installed, count the non-blank lines of the tracked files. Record the command and the commit.

Then read the row for this stack in [`references/stack-tactics.md`](references/stack-tactics.md) and select the tactics that fit. A convention of the project wins over a tactic. If the convention itself is the cost, list it as a decision.

## 2. Agree what counts

- State the target and the scope: which areas count toward the percentage. Report an excluded area apart, and never use it to hide that the rest missed the target.
- These are not reductions: dense code, longer lines, fewer comments or docstrings, other formatter settings, code moved to another place or file type, generated code, or an undisclosed new dependency.
- Do not merge files with different responsibilities to save import lines, and do not make an internal name public. A reader must find things as easily as before.
- Keep each command, public export, error text, exit code, stored format, and guarantee for security or data. A removal of one of these can be a good idea, but it is the owner's decision. List it with the lines that it saves and who would miss it. Do not do it, and do not count it.

## 3. Find the large cuts

Find out why code exists before you propose to remove it. Look for whole files and layers first. If a pass saves only a few percent, you are trimming lines: go back and look for the concept to delete. Look for:

- **Speculation (YAGNI):** options that every caller sets the same way, settings that nobody sets, a registry with one entry, a strategy that nothing selects, caches and retries without a measured need, code for a future that did not come. Code that only tests use is not used. Delete it with its tests, and do not write it again in a smaller form.
- **Layers with one implementation:** interface, factory, service, and test double around one thing.
- **The same work several times:** each layer reads, parses, or validates the same input. Do it once and pass on the result.
- **Own code that the stack has:** the standard library, the framework, or a dependency that is already installed, at the lowest supported version.
- **Complex code:** flags that change what a function does, deep nesting, stored state that can be derived, error types that no caller tells apart, type machinery for one type. Change the model so that the branches go away. Do not only move them into helpers.
- **Tooling:** settings that repeat a default or a preset, custom lint rules that the linter now has, manifests that nothing publishes, scripts that only call other scripts.
- **Rules as code** that can be one table.
- **Low-value tests:** see step 5.

Prototype the largest and most doubtful cuts before you promise a number, and mark every other number as an estimate. If the target needs the loss of function, say so early, with the honest number and what would have to go.

## 4. Cut in small changes

1. Work in this order: tooling, product, tests. The old tests are the safety net for the product cuts, so keep them as they are while you change the product. The one exception: when you delete an internal layer, delete the tests of that layer with it.
2. Make one change for each idea. Run the checks and count again after each one.
3. Run the old and the new version against the same real inputs. Compare output, refusals, exact error text, exit codes, and file modes. Open files from the old version with the new one, and the other way round. When a built-in feature replaces own code, compare both on thousands of generated inputs with odd ones among them, such as empty, very long, and unusual spaces. If they differ, keep the own code.
4. Drop a cut that saves a few lines in risky code, such as storage, trust, or locks.

## 5. Shrink the tests by evidence

A test is tautological if it cannot fail when the product is wrong. Typical forms:

- It asserts what its own mock returns, or tests only a test double.
- It computes the expected value with the code or the formula under test.
- It repeats a constant, a type, or a setting, or it tests the framework.
- It asserts only that something exists or does not throw, where nothing can go wrong.

Break the behaviour that the title of the test names. If the test still passes, it is tautological. Delete it. If the behaviour matters and nothing else checks it, put one real test in its place, with a known value that does not come from the code, such as a published example or the result of another tool.

Then remove tests that prove the same thing at several levels. Keep the one closest to what a user sees. When you join tests, keep the assertions on exact text and on refusals, because these get lost most easily. Join only cases of one behaviour, because the first failure hides the rest.

For each removed test, name what still proves the behaviour. Check it with planted mistakes, first in security, data, and error handling:

```bash
python3 scripts/plant_mistakes.py mistakes.json --repo <checkout> --test "<test command>"
```

`mistakes.json` is a list of `{"name", "file", "old", "new"}`. Plant each mistake in a checkout of the old version and in the new one. If the code around it changed, write the same mistake for the new code. Keep the ones that survive in the list.

- Only the old suite finds it: put a test back or report the loss.
- Neither suite finds it: report it. If it breaks security or loses data, add one test, also if that costs part of the target.

Your own list is not enough, because you plant what you thought of. Have an independent reviewer plant mistakes that are not on it.

## 6. Stop and report

Stop when the target is reached and verified, or when the cuts that remain need a decision or bring more risk than they save. Report a miss as a miss.

Give the owner:

- lines before and after for each area, from the same command
- what got better, measured, such as install size, start time, and test time
- what is no longer tested, and what you could not verify
- the open decisions, with the lines that each one saves

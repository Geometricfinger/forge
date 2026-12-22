# Forge

Created by **Lane Coulson / [Geometricfinger](https://github.com/Geometricfinger)**.

For usage questions, open a GitHub issue. For security concerns, follow [SECURITY.md](SECURITY.md).

Forge is a local, deterministic, model-free static-analysis workbench for **Python source code**. It reads Python files you explicitly give it (plain files, ZIPs, notebooks and Python code blocks in text files), records structure (definitions, classes, imports, calls) and the call sites of APIs you name in a data-only profile, lets you search that metadata, and packages source-identified leads for human review. Files in other languages are listed but not analysed.

Its product direction is to help a person or supervising agent turn an observed
workflow problem into a useful, tested prototype using existing knowledge and
components. Opportunity Lab retains the problem and alternatives; creation quests
connect those needs to selected code and packaged products. Quest assessment links
recorded test observations back to the promised outcomes. The builder supplies the
interpretation, adapter and authorized execution. See the
[product direction](docs/PRODUCT_DIRECTION.md) and [inventor's playbook](docs/INVENTOR_PLAYBOOK.md).

It never executes the code it inspects and makes no model calls. The analysis commands below work offline after cloning the repository. The only network feature in Forge is optional, operator-started GitHub discovery of public example code; see [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) for exactly what it sends and its limits.

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

![Forge demo: scanning the synthetic demo source, running the bundled demo and searching for call sites](docs/media/forge-demo.gif)

<sub>The demo above runs `examples/demo/run_demo.py` and `corpus-search` on the bundled synthetic source. A replayable recording is in [`docs/media/forge-demo.cast`](docs/media/forge-demo.cast) (`asciinema play docs/media/forge-demo.cast`).</sub>

**Using an AI coding agent?** Point it at [`AGENTS.md`](AGENTS.md). It has tested, step-by-step instructions for running Forge on a Python codebase and reading the results.

## Features

- **Static, read-only analysis.** Hound parses Python source and reports a call only when it can bind it to a declared import. It never imports or runs the code it inspects.
- **Data-only API profiles.** You list the exact APIs you care about in a JSON profile; no plugins or code hooks.
- **Mixed-source corpus intake.** Plain files, ZIP archives, notebooks and saved transcripts, each pinned by size and SHA-256 in a manifest.
- **Local search.** BM25 with reciprocal-rank fusion over definitions, imports and call sites, backed by SQLite FTS5.
- **Creation quests.** Start from an idea, available Python components, or a complete workflow recorded in Opportunity Lab. A builder maps workflow needs to source components, writes an entry point and packages verified whole modules from folders or ZIPs with explicitly selected resources and notices. The receipt carries their original source identities, package paths, observations and proposed outcomes. [Run a quest](docs/INVENTOR_PLAYBOOK.md#start-from-a-complete-observed-workflow).
- **Reviewed source preparation.** `quest-prepare` adds required original indexed package initializers to an explicit recipe, checks selected source bytes and records source preflight and support leads before packaging. Business expectations stay unchanged; dependency and reuse decisions stay visible. [Prepare a recipe](docs/QUEST_PREPARATION.md).
- **Assess product outcomes.** Save expected observations, need mappings and optional case input-file identities in the recipe before building. `quest-assess` verifies the product, recipe, receipt, checker, declared inputs and recorded observation files, then reports passing, failing and incomplete outcomes for each acceptance check and need. The original build receipt stays unchanged. [Assess a quest](docs/QUEST_ASSESSMENT.md).
- **Local web UI.** `forge.py serve` binds to `127.0.0.1` only.
- **Declared transfer review.** `opportunity-review` checks source-bound input/output, unit, frame, timing and effect declarations before recommending experiment components. It does not verify the truth of those declarations.
- **Compare opportunity evidence.** After reviewing revised source material, save both briefs as runs in the same workbench. Use the comparison form in the Opportunity Lab or run `python3 forge.py --home "$WORK" opportunity-compare BEFORE_RUN_ID AFTER_RUN_ID`. Each idea shows the citations that moved, disappeared, changed source, or need review. The comparison also reports added and retired ideas.
- **Behavioral evidence review.** `opportunity-plan` binds an operator-completed test contract to one indexed code lead. `opportunity-review` checks actual artifact bytes and recomputes simple assertions from recorded observations, retaining failed and incomplete cases. It never launches a supplied test or authenticates external execution.
- **Bounded research follow-ups.** `runner/forge_supervise.py` asks new questions and inspects indexed evidence from a completed mission, without another source-intake pass. Replay, cancellation and the original question budget are retained.
- **Review packets.** Results are packaged as source-identified leads with hashes so a person can check every claim.
- **Offline and reproducible.** Analysis makes no network requests or model calls, and Forge has no third-party Python dependencies. Analyzer files are hash-pinned and verified on every workspace.
- **Opt-in public discovery.** `forge.py run` (or **Run** in the UI) can search GitHub for public, permissively licensed example code with bounded, GET-only requests. It never runs unless you start it. See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Project layout

| Path | Component |
|---|---|
| `forge.py`, `forge_core/` | The Workbench: CLI, local web UI (`serve`), mixed-source corpus intake (plain files, ZIPs, notebooks, saved transcripts), BM25 + reciprocal-rank-fusion search, dependency context, Opportunity Lab, reuse review and contract (JSON canonicalization) trial. |
| `hound/` | Hound, the read-only static analyzer. It reports a call only when it can bind it back to a declared import, and refuses ambiguous, conditional or rebound imports. |
| `addon/` | The configurable exact-API probe that runs Hound on one source inside a resource-limited worker. |
| `loop/` | The controlled improvement loop: evaluates data-only profile proposals against a fixed contract and keeps failed work. |
| `runner/` | The research runner: bounded multi-source research missions with checkpoints, producing a compact review packet. |
| `examples/demo/` | Public demo pack. Synthetic data only. |
| `tests/`, `tools/`, `contracts/`, `templates/`, `assets/` | Test suite, maintenance tools, frozen test contracts, profile templates and web UI assets. |

For the complete capability inventory, including separate prototypes and unimplemented requirements, see [docs/CAPABILITIES.md](docs/CAPABILITIES.md).

The layers reflect how Forge grew. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains which component owns what.
For how indented Python fences retain their original bytes while receiving a
bound analysis view, see [docs/SOURCE_VIEWS.md](docs/SOURCE_VIEWS.md).

The analyzer (`loop/`, `addon/`, `hound/`) ships as plain source. Each component has a `SHA256SUMS.txt`, and `contracts/analyzer_lock.json` pins those manifests. When you create a workspace, Forge copies the analyzer into the workspace and verifies every file. After an intentional analyzer change, run `python3 tools/update_analyzer_manifests.py` and review the diff.

## Installation

- Python 3.11 or newer with SQLite FTS5 (standard in most builds). No third-party Python packages.
- A POSIX system (Linux or macOS). Windows is not supported.
- Node.js is optional. It is used only by the full qualification (`verify.py`) as an independent JSON canonicalization reference.

There is nothing to install. Clone the repository and run it with Python:

```sh
git clone https://github.com/Geometricfinger/forge.git forge
cd forge
python3 forge.py --help
```

On macOS you can also double-click `Start_FORGE.command` (or run `./Start_FORGE.sh` on Linux) to open the local web UI.

In the console, **Scan your code folder** accepts a full folder path on the
computer running Forge. Choose a run name and select **Scan / resume folder**.
The scan runs in the background; its results become the selected saved run for
search. Coverage details show incomplete files and up to 50 parsing gaps, with
the total gap count. The complete report remains in the workspace.

Use the same folder and run name to resume unchanged input, or a new name after
editing files. The console uses the same offline parser, pinned manifest and
500-file bound as the CLI. It never uploads or executes the selected source.
Custom profiles and explicit manifests remain available through the CLI.

## Quick start

```sh
# Keep work outside the checkout and resolve symlinked parent directories.
mkdir -p "$HOME/forge-work"
WORK="$(cd "$HOME/forge-work" && pwd -P)"

# Run the bundled demo end to end (scan, search, opportunity case study)
python3 examples/demo/run_demo.py --out "$WORK/demo"

# Or drive the CLI yourself
python3 forge.py --home "$WORK/home" init
python3 forge.py --home "$WORK/home" corpus-run --source-root examples/demo/src \
    --manifest examples/demo/manifest.json --run-id demo --profile examples/demo/profile.json
python3 forge.py --home "$WORK/home" corpus-search --run-id demo --query "pickle load"
# For a known function or method name, request its definition or captured call sites.
python3 forge.py --home "$WORK/home" corpus-symbol --run-id demo --name load_blob
python3 forge.py --home "$WORK/home" serve          # web UI on 127.0.0.1
```

Use a new demo output folder for another run. On macOS, `/tmp` and `/var` are
symlinks; passing them directly to workspace commands returns `SYMLINK_PATH`.
The physical `WORK` path above preserves Forge's symlink checks.

See `examples/demo/README.md` for how to point Forge at your own code. A workspace (`--home`) must be outside the repository. The default is `~/.forge-workbench-0.8.4` (a fixed folder name, not the release version).

### Follow Python references in a Markdown spec

For a saved corpus run and a UTF-8 Markdown file, run:

```sh
python3 forge.py --home "$WORK/home" corpus-doc-links --run-id demo --document "$WORK/spec.md" --pretty
```

Write a dotted name such as `pkg.io.Writer.emit` inside backticks in the spec.
Forge matches the complete source-local definition name and every stated module
path component. Short forms such as `io.Writer.emit` and `Writer.emit()` can
match several definitions. The JSON groups occurrences by their nearest ATX
heading (`#` through `######`) and gives document lines, candidate paths,
source lines, hashes and inspectable definition IDs. Each group's
`linked_definition_ids` lists distinct uniquely linked definitions in mention
order. Co-mention in a section records what's discussed together.

The command checks the saved corpus receipt. Use `corpus-inspect` with a
candidate ID and the original source root to verify the current bytes.
Candidates cover functions and methods in indexed Python files, including ZIP
members. Pass `--include-tests` to include test paths. An incomplete or older
index returns `coverage_unknown` when it cannot establish a unique match or
absence. Multiple matches return `ambiguous` or `lookup_truncated` when
`--limit` caps the displayed candidates. A complete lookup without a match
returns `unresolved`.

The Markdown reader accepts single-line dotted code spans up to 200 characters,
including an optional empty `()`. It skips fenced blocks, indented and quoted
lines, and HTML comment lines. It accepts up to 256,000 input bytes and 256
reference occurrences. Imports, aliases, prose and dynamic dispatch require
separate review.

### Analyse your own folder

Point Forge at a plain folder; no manifest needed:

```sh
python3 forge.py --home ~/forge-home corpus-run --source-root examples/hello_local --run-id first
python3 forge.py --home ~/forge-home --human corpus-search --run-id first --query "subprocess.run" --distinct
python3 forge.py --home ~/forge-home corpus-context --run-id first --definition <definition_id from the search>

# Explicitly inspect a complete definition from the unchanged original sources.
python3 forge.py --home ~/forge-home corpus-inspect --run-id first --definition <definition_id from the search> --source-root /path/to/sources
```

Replace `examples/hello_local` with your own folder. Forge reads `.py .pyi .pyw .ipynb .zip .txt .md .markdown .rst` files (hidden files and symlinks are skipped), records their structure and **never runs them**. A `--run-id` is pinned to the exact folder contents, so use a new id after you edit files.

**Output.** Results are one line of JSON by default (good for scripts). Add `--human` for a readable summary or `--pretty` for indented JSON, anywhere on the command line. When Forge refuses something it prints `"status": "BLOCKED"` with a `reason` code; [docs/ERROR_CODES.md](docs/ERROR_CODES.md) explains every code.

#### Manifests (optional)

A manifest pins each file by size and SHA-256 so a run can be reproduced later. Generate one for a folder:

```sh
python3 forge.py make-manifest examples/hello_local --out ./hello_manifest.json
python3 forge.py --home ~/forge-home corpus-run --source-root examples/hello_local \
    --manifest ./hello_manifest.json --run-id hello --profile templates/corpus_profile.json
```

This is the result, shipped as `examples/hello_local.manifest.json` (the tests check that it still matches the folder):

<!-- manifest-example -->
```json
{
  "files": [
    {
      "file_id": "local_754b6dc3f8728b1991298d83",
      "path": "notes.md",
      "provider": "local",
      "sha256": "fc771ea4b49c3b4475d9988e63b9ae90b6b4d5f4d7816769a6b119b56f57b08a",
      "size": 109,
      "source_url": "local://notes.md"
    },
    {
      "file_id": "local_ff6e7fa63e5f3e90bbf9e6b5",
      "path": "pkg/digest.py",
      "provider": "local",
      "sha256": "6ab4354033c46965742b7914d9fba93665570248cfa1a17d70f1677c487074af",
      "size": 455,
      "source_url": "local://pkg/digest.py"
    }
  ],
  "schema": 1
}
```

Each row needs `file_id` (unique, any id), `path` (relative to `--source-root`), `size`, `sha256` and `source_url`. `provider` is one of:

| provider | `source_url` must be | use for |
|---|---|---|
| `local` | `local://<path>` | files on your disk |
| `github` | `https://github.com/OWNER/REPO/tree/COMMIT` | pinned GitHub envelopes |
| `gdrive` (default) | the Google Drive file view URL for `file_id` | files downloaded from Google Drive |
| `synthetic` | `fixture://<file_id>` | built-in test fixtures |

## Research and reuse review

A completed research mission can be continued through the data-only interface
in [`runner/forge_supervise.py`](runner/forge_supervise.py). See
[runner/README.md](runner/README.md#supervisor-continuation) for request formats.
It starts no model or shell and does not execute the inspected applications.

To compare explicitly supplied capability contracts, run the
[synthetic transfer-review example](examples/transfer_review/README.md). Findings
remain leads until their meaning and behavior are independently checked.

To connect one selected code lead to declared acceptance cases and recorded
observations, run the [behavioral review example](examples/behavior_review/README.md):

```sh
python3 examples/behavior_review/run_demo.py --out "$WORK/behavior-review"
```

The example indexes synthetic source and assesses illustrative passing, failing
and incomplete records against the same contract. It does not execute that
source. The [behavioral evidence guide](docs/BEHAVIORAL_EVIDENCE.md) explains
source identity, positive/negative controls, artifact verification and the
remaining limits of operator-supplied observations.

For a real, fixed component experiment, run the
[reviewed evaluator example](examples/reviewed_evaluator/README.md):

```sh
python3 -B examples/reviewed_evaluator/run_demo.py --out "$WORK/reviewed-trial"
```

It prepares source-bound contracts, executes the two bundled JSON serializers on
28 published RFC 8785 examples each, retains raw outputs and checks their
translation into behavioral evidence. Preparation and later verification do not
rerun the trial. The [reviewed evaluator guide](docs/REVIEWED_EVALUATOR.md) explains
its fixed execution boundary and why intact evidence can still describe a failure.

## Running the tests

```sh
# Fresh external output and a physical temp path also work on macOS.
CHECKS="$(mktemp -d "${TMPDIR:-/tmp}/forge-checks.XXXXXXXX")"
CHECKS="$(cd "$CHECKS" && pwd -P)"
mkdir -p "$CHECKS/tmp"
export TMPDIR="$CHECKS/tmp" PYTHONDONTWRITEBYTECODE=1

python3 run_tests.py --out "$CHECKS/workbench"         # Workbench suite
python3 hound/run_tests.py --out "$CHECKS/hound"       # Hound suite
python3 runner/run_tests.py                          # Research runner and continuation
python3 runner/run_demo.py --out "$CHECKS/research"    # Research runner demo mission
python3 verify.py --out "$CHECKS/qualification"       # Workbench, Hound, add-on, loop, contract and recovery qualification
```

Output folders must be new and outside the repository. `verify.py` includes the
Workbench, Hound, add-on and loop suites; the separate runner commands above
validate the research runner. It does not run them on your behalf.
`run_tests.py` and `verify.py` also normalize their own temporary fixture root;
explicit workspace and output paths must still meet the product's path checks.

The workbench suite has a 300-second watchdog by default. On a slower runner,
pass `--workbench-timeout 900` to `verify.py` to declare a longer suite budget
(60–1800 seconds). The verification report records the selected budget. Every
test must still finish with no failures, errors or skips, and an expired budget
terminates the suite's process group. Other qualification and product limits
keep their existing values.

`workbench-tests/tests.txt` is written as tests finish, including the active test
name, so it remains useful after a timeout. A completed suite also writes
`tests.json`; a partial text log is not a passing result.

### Continuous verification

Every push to `main` and every pull request runs the same checks in GitHub Actions ([`.github/workflows/qualification.yml`](.github/workflows/qualification.yml)) on Python 3.11, 3.13 and 3.14: the pre-publish check over the full git history, the full qualification (`verify.py`), the research-runner tests and both demos. Each run publishes its evidence (the `verify.py` output, test logs, demo output, `provenance.json` and `SHA256SUMS.txt`) as a workflow artifact named `forge-verification-<commit-sha>-py<version>`, bound to the exact commit it checked. Branch protection on `main` requires these checks to pass. CI evidence comes from the project's own pipeline, so it shows the checks ran on that commit; it is not an independent evaluation.

### Verify a downloaded CI artifact

After downloading a workflow artifact ZIP, verify its exact file set, both checksum
records and the intended commit without extracting or executing anything:

```sh
python3 tools/verify_ci_evidence.py /path/to/evidence.zip --commit <40-character-commit-sha>
```

Supply `--artifact-sha256 <64-character-digest>` to also compare GitHub's artifact
digest. The command rejects missing hidden files, unlisted payloads, stale hashes,
unsafe archive members and inconsistent qualification status. Evidence from a
failed job can be internally intact: `reported_qualification_passed` stays false.
Matching receipts are not independent proof of execution or release approval.
The upload contains only the workflow's public synthetic fixtures, not user corpora.

## Limits

- Results are static observations and lexical leads, not runtime guarantees, quality scores or permission to reuse code. A missing match does not prove a capability is absent.
- Resource limits on parsing are consistency controls, not a hostile-code sandbox. Only scan code you are allowed to read.
- Forge's secret-pattern checks (discovery search text, sensitive file names, `tools/prepublish_check.py`) are accidental-disclosure linting, not a credential-separation or DLP boundary. See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).
- The Opportunity Lab produces rule-based hypotheses from reviewed inputs. It does not validate a market, clear prior art, or give legal advice.

## Before publishing a fork

`tools/prepublish_check.py` scans every file (and, optionally, git history) for common secret formats, absolute home-directory paths and a denylist of terms you supply in a file outside the repository. It is a lint for accidental disclosure, not a guarantee that nothing sensitive remains:

```sh
FORGE_DENYLIST=/path/outside/repo/denylist.txt python3 tools/prepublish_check.py --history
```

## Feedback

Tried Forge or just exploring? [Share feedback or ask a usage question](https://github.com/Geometricfinger/forge/issues/new?template=feedback.md). Tell us what helped, what was confusing, or what you would like to do next. For a reproducible bug or a specific feature request, choose the corresponding [issue template](https://github.com/Geometricfinger/forge/issues/new/choose).

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. In short: keep changes small, add or update tests, run `verify.py` locally, and do not add third-party runtime dependencies.

## Security

Please do not report security problems in public issues. See [SECURITY.md](SECURITY.md) for how to report them privately.

## Versions

The current release is **0.8.4** (`python3 forge.py --version`). Hound, the add-on, the loop and the runner carry their own component versions; see [docs/VERSIONS.md](docs/VERSIONS.md).

## License

Apache License 2.0. See `LICENSE` and `NOTICE`. Copyright 2026 Forge contributors.

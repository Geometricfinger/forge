#!/usr/bin/env python3
"""Regenerate docs/ERROR_CODES.md from the Blocked('CODE') sites in the source.

Usage: python3 tools/gen_error_codes.py [--check]
--check exits 1 if docs/ERROR_CODES.md is missing a code (used by the tests).
"""
import re,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PAT=re.compile(r"Blocked\('([A-Z][A-Z0-9_]*)'")
BEHAVIOR_PAT=re.compile(r"_fail\('([A-Z][A-Z0-9_]*)'")
SKIP={'third_party','dependencies','history','evidence','review','__pycache__'}

# Hand-written meanings for the codes a newcomer is most likely to hit.
KNOWN={
 'CORPUS_METADATA_BUDGET':'The accepted source records reached the aggregate metadata budget. The report is incomplete; split the manifest and use new run IDs. Completed checkpoints are preserved.',
 'CORPUS_REPORT_SIZE_LIMIT':'The complete report would exceed its publication/read ceiling. Preserve checkpoints and select a smaller manifest in a new run.',
 'TOOL_MEMORY_LIMIT':'The fixed tool I/O collector could not allocate memory. Its owned process group was stopped; preserve this run and use smaller inputs or more available memory.',
 'MEMORY_BUDGET_EXHAUSTED':'The command could not allocate memory. Preserve any existing checkpoints and rerun a smaller selection in a fresh run; no completion is claimed.',
 'CORPUS_CHECKPOINT_INVENTORY':'The retained parser inventory is malformed. Preserve this run and rebuild into a new run ID from the pinned original files.',
 'CORPUS_CHECKPOINT_COMPRESSION':'An internal gzip checkpoint is corrupt, truncated, has extra members or trailing bytes. Preserve the original evidence and rebuild from the pinned sources in a fresh run.',
 'CORPUS_CHECKPOINT_FORMAT':'An internal checkpoint path does not use the explicit .json or .json.gz format. Preserve the run and rebuild in a fresh run ID.',
 'CORPUS_CHECKPOINT_FORMAT_CONFLICT':'Both raw and compressed representations exist for one checkpoint. Neither is selected; preserve both files and rebuild from the pinned sources in a fresh run.',
 'CORPUS_CHECKPOINT_SIZE':'The stored or decoded checkpoint would exceed 20,000,000 bytes. Preserve completed evidence and select smaller source containers in a fresh run.',
 'CORPUS_CHECKPOINT_GAPS':'The retained parser gap collection is malformed. Preserve this run and rebuild into a new run ID.',
 'CORPUS_CHECKPOINT_INTAKE_MISMATCH':'Retained intake status contradicts the parser inventory. Preserve the original checkpoint and rebuild into a new run ID.',
 'CORPUS_CHECKPOINT_INVENTORY_MISMATCH':'Retained parser inventory and source segments disagree. Preserve the original checkpoint and rebuild into a new run ID.',
 'BRIDGE_CLASS_DOCUMENTATION':'Reinspect the source with the current engine to retain bounded class-description terms and source positions.',
 'BRIDGE_CLASS_DOCUMENTATION_BINDING':'Retained class-description terms or attribution differ from the checksum-verified corpus. Preserve the original evidence and create a fresh inspection.',
 'DOC_LINK_DOCUMENT_ENCODING':'Save the Markdown document as UTF-8.',
 'DOC_LINK_DOCUMENT_SIZE':'Supply a document of at most 256,000 bytes.',
 'DOC_LINK_REFERENCE_LIMIT':'Split the document into sections containing at most 256 dotted reference occurrences per input.',
 'OPPORTUNITY_COMPARE_AMBIGUOUS_ID':'Two records share an identifier in one run. Give the needs distinct IDs and rerun the reviewed brief before comparing it.',
 'QUEST_EVALUATION_PLAN':'Define distinct cases with an acceptance-list index, selected promised need IDs and a bounded expected JSON value.',
 'QUEST_EVALUATION_INPUTS':'Declare one to 16 distinct input artifact paths per case with exact byte counts and SHA-256 digests. Keep shared declarations consistent and unique inputs within the artifact byte budget.',
 'QUEST_ASSESS_RECEIPT':'Use the original schema-1 quest build receipt, retaining its packaging status and source identities.',
 'QUEST_ASSESS_SOURCE_FILES':'Keep the build receipt source-file inventory consistent with the original recipe, module mappings, raw member hashes and selected definitions.',
 'QUEST_ASSESS_RECIPE_BINDING':'The supplied recipe bytes or duplicated purpose, plan and need declarations differ from the build receipt.',
 'QUEST_ASSESS_ARTIFACT':'A declared input or recorded observation artifact is missing, exceeds its budget, or differs from its declared path, byte count or digest.',
 'QUEST_ASSESS_SEPARATE_OUTPUT':'Choose a new assessment directory outside the input artifact root and separate from every input file.',
 'CORPUS_SCAN_REQUEST':'Send only source_root and run_id to the local console folder-scan endpoint.',
 'CORPUS_SCAN_SOURCE_PATH':'Enter an absolute folder path on the computer running Forge.',
 'QUEST_ASSESS_PRODUCT_BINDING':'Supply the exact product archive recorded by the original build receipt.',
 'QUEST_ASSESS_CHECKER_BINDING':'Supply the original checker when the build bound one; its exact bytes must match. Do not add an unbound checker.',
 'QUEST_ASSESS_RESULTS':'Use distinct known case IDs with OBSERVED, NOT_RUN or ERROR states and the appropriate artifact reference. Claimed pass flags are not accepted.',
 'QUEST_ASSESS_RESULT_BINDING':'The results refer to a different receipt, product, evaluation plan or checker. Preserve the original evidence and use matching records.',
 'QUEST_OPPORTUNITY_CORPUS':'Use a corpus recorded in the saved opportunity. Its indexed bytes must still match.',
 'QUEST_OPPORTUNITY_BINDING':'The saved opportunity differs from recomputation with its original annotations and corpus records.',
 'QUEST_OPPORTUNITY_WORKFLOW':'Choose a workflow ID from the saved opportunity bundle.',
 'QUEST_OPPORTUNITY_RECIPE':'Keep the original opportunity and workflow reference in the recipe for this quest.',
 'QUEST_NEED_RESPONSES':'Describe at least one distinct workflow need and the observable outcome your prototype should provide.',
 'QUEST_NEED_COMPONENTS':'Map each proposed outcome to selected definition IDs that are source leads for that same workflow need.',
 'QUEST_OPPORTUNITY_ARGUMENTS':'Supply opportunity-run and workflow together as the quest starting mode.',
 'QUEST_INPUT_SIZE':'Narrow the observation bundle or workflow so the retained quest fits the input byte limit.',
 'QUEST_ACCEPTANCE':'List one to 32 observable acceptance checks in the recipe.',
 'QUEST_BINDING':'Use the original quest.json from this corpus run and workspace.',
 'QUEST_COMPONENT_SELECTION':'Choose one or more distinct definition IDs from this run. Use at most 32 selections including support paths.',
 'QUEST_ENTRY_SYNTAX':'Supply an entry point that the current Python interpreter can compile.',
 'QUEST_PREFLIGHT_BINDING':'The fixed packaging-check worker returned inconsistent file identity or result fields. Preflight remains incomplete; preserve the report and repeat or review the affected module separately.',
 'QUEST_EXISTING_CORPUS_REQUIRED':'Index your source with corpus-run and use its workspace for the quest.',
 'QUEST_IMPORT_PATH_COLLISION':'Choose a package layout with an unambiguous Python import path for each selected module.',
 'QUEST_PRODUCT_SIZE':'Keep the combined module, resource, notice and entry-point payload within the product byte limit.',
 'QUEST_MODULE_FILES':'Map distinct indexed whole-module source IDs to distinct valid Python import paths; select at most 32 modules.',
 'QUEST_MODULE_MAPPING_REQUIRED':'Give each selected archived module, or module with a non-importable original path, an explicit source_id and destination in module_files.',
 'QUEST_ASSETS':'Declare at most 64 distinct resources or notices with a corpus file_id, exact member chain, destination path, byte count, digest and role.',
 'QUEST_ASSET_EXECUTABLE':'Select Python source through indexed module_files; opaque resources and notices cannot use Python/native importable source or destination suffixes.',
 'QUEST_PRODUCT_PATH_COLLISION':'Choose destinations without duplicate case-folded paths or a file occupying another file\'s directory.',
 'QUEST_UNINDEXED_SOURCE':'Use a file_id from the retained corpus. Add ordinary resource or notice files to an explicit corpus manifest before beginning the quest.',
 'QUEST_SOURCE_REFERENCE':'Use a bounded member chain with normalized paths and exact lowercase SHA-256 digests.',
 'QUEST_SOURCE_PATH':'Choose normalized nonsensitive paths outside excluded dependency or generated folders.',
 'QUEST_SOURCE_ARCHIVE':'Supply the original readable ZIP container and supported nested ZIP members.',
 'QUEST_SOURCE_MEMBER':'Select one unambiguous regular ZIP member; encrypted, directory, symlink and unsupported-compression entries are refused.',
 'QUEST_SOURCE_LIMIT':'The selected ZIP member or archive exceeds the fixed intake size, nesting, entry-count or expansion limits.',
 'QUEST_SOURCE_BINDING':'The original member bytes or normalized analysis identity differ from the declared source reference.',
 'QUEST_RECIPE':'Fill the schema-1 recipe template with the audience, purpose, acceptance checks and components.',
 'QUEST_SELECT_PACKAGE_INITIALIZER':'Explicitly select the original indexed package initializer through support_modules or module_files, mapped to the corresponding destination package.',
 'QUEST_SEPARATE_SOURCE_ROOT':'Keep the source directory, workspace and product directory separate.',
 'QUEST_SUPPORT_MODULES':'Use distinct indexed Python module paths for support_modules.',
 'QUEST_UNINDEXED_MODULE':'Index the missing support module and begin a new quest with that corpus.',
 'QUEST_UNKNOWN_DEFINITION':'Select definition IDs from this exact corpus run.',
 'QUEST_WHOLE_MODULE_REQUIRED':'Choose a whole indexed .py module from an ordinary file or ZIP member; document fences, notebook cells and stubs are not build modules.',
 'INVALID_SYMBOL_NAME':'Use a literal Python function or method name, for example process_item or Worker.process_item.',
 'REVIEWED_TRIAL_SEPARATE_OUTPUT':'Keep the checkout, workspace, prepared packet and result packet separate in both containment directions. Keep outputs away from original indexed source roots. Reject an unsafe layout before initialization or execution.',
 'REVIEWED_TRIAL_OUTPUT_EXISTS':'Use a new prepared/result directory. Existing evidence is never overwritten and a completed run is never silently retried.',
 'REVIEWED_TRIAL_EXISTING_HOME_REQUIRED':'Run with the existing `--home` used during preparation; execution does not initialize a replacement workspace.',
 'REVIEWED_TRIAL_PREPARED_RUNTIME_CHANGED':'Required source bytes or the actual runtime changed after preparation. Review the change and create a new prepared packet in a fresh matching workspace.',
 'REVIEWED_TRIAL_RAW_FLAG_DISAGREEMENT':'A producer pass flag disagrees with its raw output or declared domain error. The fixed adapter does not trust that flag.',
 'REVIEWED_TRIAL_RAW_TOTAL_DISAGREEMENT':'The raw report total disagrees with the complete per-case comparison. Preserve the report and inspect the mismatching records.',
 'REVIEWED_TRIAL_TRANSLATION_BINDING':'Saved behavioral evidence or review differs from the observations recomputed from the fixed raw report.',
 'BEHAVIOR_ARGUMENTS':'Use `--behavior-contract` with `--artifact-root`. `--behavior-evidence` is optional after the contract is complete.',
 'BEHAVIOR_REQUIRES_EXISTING_CORPUS':'Use the existing `--home` containing the indexed source. Behavioral commands do not create a replacement corpus.',
 'BEHAVIOR_CORPUS_SELECTION':'The selected `--corpus` must also be supplied through `--corpus-run`.',
 'BEHAVIOR_CORPUS_BINDING':'The selected corpus binding is malformed or disagrees with its report/current workspace. Restore the original run or create a new corpus run.',
 'BEHAVIOR_EXTERNAL_OUTPUT_REQUIRED':'Choose a new report file outside the Forge checkout and separate from every input file.',
 'BEHAVIOR_SEPARATE_OUTPUT':'Keep reports outside original indexed source roots, artifact inputs and the workspace engine/corpora directories. Keep the artifact root separate from the workspace.',
 'BEHAVIOR_TARGET_NOT_SELECTED':'The selected mechanism must have a declared direct/support role and remain an experiment candidate in the current transfer review.',
 'BEHAVIOR_CODE_LEAD':'Choose one current, unambiguous source lead from the selected mechanism and corpus.',
 'BEHAVIOR_TARGET_BINDING':'The current opportunity, declaration review or selected code lead differs from the contract. Review the change and create a new plan.',
 'BEHAVIOR_SUBJECT_ARTIFACT_BINDING':'The designated subject artifact must contain the exact bytes of the indexed source; hashing a changed candidate does not make it the same lead.',
 'BEHAVIOR_PROTOCOL_ARTIFACT_BINDING':'The specification, harness and fixture-manifest hashes must each identify a nonempty declared input artifact.',
 'BEHAVIOR_REPORT_ARTIFACT_BINDING':'The external report hash must identify a nonempty output artifact in evidence.artifacts, separate from the pre-run contract artifacts.',
 'BEHAVIOR_CONTRACT_BINDING':'The recorded evidence belongs to a different canonical contract. Preserve the acceptance conditions and supply the matching evidence.',
 'BEHAVIOR_CONTROL_CATEGORIES':'A completed contract needs at least one positive case and one negative case.',
 'BEHAVIOR_RESULT_CASE_IDENTITY':'An evidence case is duplicated or is not present in the contract. Missing cases remain incomplete.',
 'BEHAVIOR_RESULT_OUTCOME':'Use a string outcome: OBSERVED, ERROR, SKIPPED or NOT_RUN. Do not supply a trusted pass flag.',
 'BEHAVIOR_UNEXECUTED_OBSERVATIONS':'ERROR, SKIPPED and NOT_RUN rows must have empty observations; explain the outcome in detail.',
 'BEHAVIOR_ASSERTION_OP':'Use only equal or finite_range. Expressions, callbacks and external test commands are not accepted.',
 'BEHAVIOR_TRANSFER_':'Raised with the underlying transfer-review error suffix when the supplied opportunity or declaration registry is invalid.',
 'NO_AVAILABLE_REQUEST_CHECK_STATUS':'`packet` has nothing to hand out right now. Either a packet is already out (accept its response or wait ~5 min for the lease to expire), the GitHub provider is cooling down / on hold / out of request budget, or every task is DONE or BLOCKED (e.g. after `run`). The JSON now carries a `detail.explanation` saying which. Check `forge.py status --mission ID`.',
 'INVALID_JSON':'The file is not valid UTF-8 JSON. Commands that take JSON (`--bundle`, `--contract`, `--filters`, `review-note --file`, ...) need a JSON object. `opportunity-draft --file` also accepts plain-text notes; a file whose first character is `{` is parsed as JSON.',
 'REUSE_RECORD_FIELDS':'The `review-new` contract has missing or extra fields. A requirement contract needs exactly `schema` (1), `title`, `objective`, `requirements`. `contracts/reuse_trial.json` is a frozen test fixture, not a contract; use the default `templates/reuse_contract.json` (or omit `--contract`).',
 'REUSE_SCHEMA':'Contract `schema` must be the integer 1.',
 'REQUIREMENT_COUNT':'A contract needs 1 to 20 `requirements`.',
 'REQUIREMENT_KIND':'Requirement `kind` must be `observed_api`, `review` or `behavior_test`.',
 'REQUIREMENT_ID':'Requirement `id` must be unique, lowercase, start with a letter, and use only a-z 0-9 _ -.',
 'REQUIRED_CRITERION_MISSING':'At least one requirement must have `"required": true`.',
 'EXACT_API_TARGETS_REQUIRED':'An `observed_api` requirement needs `apis`: 1-10 unique dotted names such as `hashlib.sha256`.',
 'NO_SOURCE_CANDIDATES':'The mission has no collected source candidates yet. Run `forge.py run MISSION` (or `packet`/`accept`) first so there is something to review.',
 'SEPARATE_WORKSPACE_REQUIRED':'`--home` is inside the Forge package (or the package is inside it). Use a home outside the repository, e.g. `--home ~/forge-home`.',
 'OUTPUT_CONFLICT':'The output path already exists. Forge never overwrites; pick a new path.',
 'SOURCE_ROOT':'`--source-root` (or the `make-manifest` folder) is not an existing directory.',
 'SOURCE_ESCAPE':'A manifest `path` points outside `--source-root`.',
 'SOURCE_VERSION_MISMATCH':'A file in `--source-root` does not match the `size`/`sha256` recorded in the manifest. Re-create the manifest (`forge.py make-manifest DIR --out FILE`) or restore the file.',
 'CORPUS_MANIFEST':'Manifest must be `{"schema": 1, "files": [...]}`.',
 'CORPUS_COUNT':'A manifest (or a plain folder) may list 1 to 500 files.',
 'CORPUS_SOURCE_FIELDS':'Each manifest row needs `file_id`, `path`, `size`, `sha256`, `source_url` (plus optional `provider`).',
 'CORPUS_SOURCE_SHA':'Row `sha256` must be 64 lowercase hex characters.',
 'CORPUS_PROVIDER':'Row `provider` must be `local`, `gdrive`, `github` or `synthetic` (default `gdrive`).',
 'CORPUS_SOURCE_URL':'Row `source_url` does not match its provider: `local` -> `local://<path>`, `synthetic` -> `fixture://<file_id>`, `gdrive` -> `https://drive.google.com/file/d/<file_id>/view`.',
 'DUPLICATE_CORPUS_SOURCE':'Two manifest rows share a `file_id` or `path`.',
 'CORPUS_RUN_ID':'`--run-id` must be 1-80 characters of A-Z a-z 0-9 _ -.',
 'CORPUS_SEPARATE_OUTPUT':'The corpus output must be outside the Forge package and outside `--source-root`. Use a `--home` outside both.',
 'CORPUS_BINDING_CHANGED_NEW_RUN_REQUIRED':'This `--run-id` was already used with a different manifest, folder contents, profile or code. Use a new `--run-id`.',
 'LOCAL_FOLDER_EMPTY':'The plain folder has no supported files (.py .pyi .pyw .ipynb .zip .txt .md .markdown .rst; hidden files are skipped).',
 'REPOSITORY_PATH':'A path is absolute, contains `..`, `\\\\` or `:`, or is not normalised.',
 'WORKSPACE_NOT_INITIALIZED':'The `--home` folder is not a Forge home. Run `forge.py --home DIR init` first.',
 'WORKBENCH_CODE_CHANGED_NEW_HOME_REQUIRED':'The Forge code changed since this home was created. Use a new `--home`.',
 'MISSION_NOT_FOUND':'No mission with that id in this `--home`. See `forge.py status`.',
 'MISSION_CANCELLED':'The mission was cancelled; create a new one.',
 'STALE_CLAIM':'The packet token no longer matches (it expired or was re-issued). Run `packet` again.',
 'REQUEST_BINDING':'The response packet does not belong to a task of this mission.',
 'RESPONSE_ENVELOPE':'`accept --response` must be a JSON object with exactly `status`, `body`, `headers`, `provenance`.',
 'TEMPLATE_NOT_FOUND':'Unknown mission template; use understanding, reliability or evaluation.',
 'DUPLICATE_JSON_KEY':'The JSON has the same key twice in one object.',
 'NONFINITE_JSON':'The JSON contains NaN or Infinity.',
 'OPPORTUNITY_ID':'An id must start with a letter or digit and use only A-Z a-z 0-9 _ - (max 80).',
 'SOURCE_TEXT_BOUNDS':'Notes/source text is empty, contains NUL bytes, or is over 24,000 characters.',
 'SOURCE_URI':'Source `uri` must be https, fixture, conversation or file-ref, with a host and no credentials.',
 'PUBLIC_SOURCE_URI':'A source marked `public: true` must have an https `uri`.',
 'FUTURE_SOURCE':'`observed_on` is in the future.',
 'OPPORTUNITY_SOURCE_KIND':'Source `kind` must be one of firsthand, product_listing, product_docs, issue, research, source_review, synthetic, and `public` a boolean.',
 'SOURCE_CAPTURE_METHOD':'`capture_method` must be attributed_summary, verbatim_excerpt or synthetic_fixture.',
 'INTEGER_BOUNDS':'A number is outside its allowed range (e.g. `--max-containers` 0-500).',
 'TEXT_BOUNDS':'A text field is empty, too long or contains control characters.',
 'NEW_EXTERNAL_RECEIPT_REQUIRED':'`interop-fingerprint --out` must be a new file outside the Forge package and not the input.',
 'NETWORK_UNAVAILABLE':'GitHub could not be reached. `run` needs network access (optionally set FORGE_GITHUB_TOKEN).',
 'AUTH_REQUIRED':'The local console request lacked the session token from the console URL.',
 'FROZEN_REUSE_TRIAL_CHANGED':'`contracts/reuse_trial.json` was edited; it is hash-pinned test data.',
 'TOOL_EXIT_':'Raised as `TOOL_EXIT_<n>`: a bounded helper subprocess exited with status n.',
 'FIXED_TRIAL_CONTRACT_REQUIRED':'The built-in reuse trial only runs against its own fixed contract.',
}
WORDS=[('CHANGED','A pinned input changed after it was recorded (hash/identity no longer matches). Start a new run/home, or restore the original file.'),
 ('MISMATCH','Recorded hash, size or identity does not match what was read.'),
 ('BINDING','A stored record is bound to different inputs/code than the current ones (integrity check).'),
 ('CHECKPOINT','A resumable checkpoint is invalid or belongs to another run; use a new run id.'),
 ('RECOVERY','Crash-recovery journal is inconsistent; use a new run id or home.'),
 ('DUPLICATE','The input repeats an item that must be unique.'),
 ('LIMIT','A safety size/count limit was exceeded.'),('BOUNDS','A value is outside its allowed size or range.'),
 ('COUNT','Wrong number of items for this field.'),('FIELDS','A JSON object has missing or unexpected fields.'),
 ('SCHEMA','Wrong or missing `schema` version.'),('REQUIRED','A required input or precondition is missing.'),
 ('AUTHORITY','The record claims an authority Forge never grants (e.g. release approval, execution).'),
 ('GITHUB_CORPUS','A GitHub-envelope corpus row or ZIP member failed validation.'),
 ('PACKET','A review/export packet failed integrity or shape validation.'),('RECEIPT','A receipt does not match its packet.'),
 ('SEARCH','Invalid search query, filter or index.'),('QUERY','Invalid query text or terms.'),
 ('TOOL','A bounded helper subprocess failed, timed out or exceeded output limits.'),
 ('TRIAL','The fixed contract/reuse trial inputs or outputs did not validate.'),
 ('EVIDENCE','An evidence citation is invalid, stale or points at the wrong target.'),
 ('OPPORTUNITY','An opportunity bundle, run or packet failed validation.'),('SOURCE','A source record or file failed validation.'),
 ('JSON','Malformed or oversized JSON.'),('MISSION','Mission record invalid or changed.'),
 ('CORPUS','Corpus run input or stored state failed validation.'),('REUSE','Reuse case input or state failed validation.')]
def guess(code):
    for w,t in WORDS:
        if w in code:return t
    return 'Input or stored state failed a validation check (see the raising module).'

def collect():
    found=defaultdict(set)
    for p in sorted(ROOT.rglob('*.py')):
        rel=p.relative_to(ROOT)
        if set(rel.parts)&SKIP or any(x.startswith('.') for x in rel.parts):continue
        body=p.read_text(encoding='utf-8',errors='replace')
        for c in PAT.findall(body):found[c].add(rel.as_posix())
        # This module uses one fixed prefix helper; collect its literal codes
        # as well as direct Blocked sites, without importing application code.
        prefixes={'forge_core/behavior_review.py':'BEHAVIOR_',
                  'forge_core/reviewed_evaluator.py':'REVIEWED_TRIAL_'}
        if rel.as_posix() in prefixes:
            for c in BEHAVIOR_PAT.findall(body):found[prefixes[rel.as_posix()]+c].add(rel.as_posix())
        # The CLI emits its last-resort allocation refusal directly, without
        # allocating and raising a second exception during memory pressure.
        if rel.as_posix()=='forge.py' and '"reason": "MEMORY_BUDGET_EXHAUSTED"' in body:
            found['MEMORY_BUDGET_EXHAUSTED'].add(rel.as_posix())
        # The checkpoint validator passes complete literal codes through its
        # fixed assertion helper. Collect only that module and code namespace.
        if rel.as_posix()=='forge_core/corpus_checkpoint.py':
            for c in re.findall(r"'(CORPUS_CHECKPOINT_[A-Z0-9_]+)'",body):found[c].add(rel.as_posix())
    return found

def render(found):
    cli={c:f for c,f in found.items() if any(x=='forge.py' or x.startswith('forge_core/') for x in f)}
    rest={c:f for c,f in found.items() if c not in cli}
    L=['# Forge error codes','',
       'When Forge refuses to do something it prints `{"status": "BLOCKED", "reason": "CODE", ...}` and exits with status 2.',
       'Add `--human` to any command for a readable version. Refusals are deliberate safety checks: Forge never',
       'overwrites outputs, never executes analysed code, and pins every input by hash.','',
       'If `reason` is a Python exception name instead of a code:','',
       '| reason | meaning |','|---|---|',
       '| `FileNotFoundError` | An input file or folder does not exist; the JSON `file` field names it. |',
       '| `PermissionError` | Forge cannot read/write that path. |','| `IsADirectoryError` / `NotADirectoryError` | A file was given where a folder is needed, or the reverse. |',
       '| `KeyError` / `ValueError` | Input JSON is missing an expected key or has a wrong value type. |','',
       '## Workbench (`forge.py`, `forge_core/`)','','| code | meaning | raised in |','|---|---|---|']
    for c in sorted(cli):
        L.append(f'| <a id="{c.lower()}"></a>`{c}` | {KNOWN.get(c) or guess(c)} | {", ".join(sorted(cli[c]))} |')
    L+=['','## Other components (Hound, loop, research runner, tools, tests)','','| code | meaning | raised in |','|---|---|---|']
    for c in sorted(rest):
        L.append(f'| <a id="{c.lower()}"></a>`{c}` | {KNOWN.get(c) or guess(c)} | {", ".join(sorted(rest[c]))} |')
    L+=['','Generated by `python3 tools/gen_error_codes.py`; hand-written meanings live in that script.','']
    return '\n'.join(L)

if __name__=='__main__':
    out=ROOT/'docs/ERROR_CODES.md';found=collect()
    if '--check' in sys.argv:
        have=out.read_text(encoding='utf-8') if out.exists() else ''
        missing=[c for c in found if f'`{c}`' not in have]
        print('missing: '+', '.join(sorted(missing)) if missing else 'ok');sys.exit(1 if missing else 0)
    out.write_text(render(found),encoding='utf-8');print(f'{len(found)} codes -> {out.relative_to(ROOT)}')

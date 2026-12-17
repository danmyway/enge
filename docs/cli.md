# enge CLI Reference

Send requests to and get results back from Testing Farm conveniently.

## Global Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.

## Subcommands

- `test` — Dispatch a job to the Testing Farm API endpoint.
- `report` — Report results for requested tasks.
- `compare` — Compare results.json caches across runs, with a consolidated column.
- `rerun` — Parse given tasks and rerun specified jobs.
- `run` — Dispatch, then rerun failures until every result settles.
- `reportportal` — Manage ReportPortal launches.
- `cancel` — Cancel Testing Farm tasks.

## test

Send requests to Testing Farm conveniently.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-s, --source SOURCE` — Source compose to be upgraded. Can be provided in a format of <major>.<minor> (e.g. 8.10), explicit compose name (e.g. RHEL-8.10.0-Nightly), symbolic RHUI compose (e.g. RHEL-8-rhui, RHEL-8-sap-hana-rhui, RHEL-8-sap-netweaver-rhui), CentOS Stream format (e.g. CentOS-Stream-9, stream-9, cs-9, stream9, cs9), or a cloud-image source alias/name for Alma Linux, Rocky Linux or Oracle Linux (e.g. alma97, rocky97, oracle9, 'AlmaLinux OS 9.7.20251118 x86_64', 'Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2'). Aliases are configured in [sources.images]; Oracle Linux also requires --pool (or a set/[tests] pool). If --target is not specified, the path is resolved to <major + 1>.<minor - 6> (e.g. 8.10 -> 9.4), unless overridden by [composes.target_map] in config. Required unless --set is provided.
- `-t, --target TARGET` — Target compose for upgrade. Can be provided in a format of <major>.<minor> (e.g. 9.4) or explicit compose name (e.g. RHEL-9.4.0-Nightly). When --source is CentOS Stream, providing only the major version (e.g. 10) is allowed. If not specified, resolved from [composes.target_map] in config (keyed by source <major>.<minor>), falling back to <source_major + 1>.<source_minor - 6> on a miss.
- `--copr COPR` — COPR build reference: alias:version (e.g., lp:pr123, lpr:main) or numeric BuildID. Aliases: lp=leapp, lpr=leapp-repository. If neither --copr nor --brew is specified, compose artifacts are used. Both may be combined to install builds from both sources in one request.
- `--brew BREW` — Test a brew build RC. Accepts either version reference (0.1.2-3) or TaskID. Both are validated via Brew API. Task IDs are resolved to their NVR, and the NVR is used in the Testing Farm payload. If neither of copr/brew is specified, the compose build is tested. Both may be combined to install builds from both sources in one request.
- `-T, --tier TIER` — Test tier(s) to be executed. Multiple tiers can be provided. Can be combined with --plan to override config plans with specific plans.
- `-S, --set SET` — Test set to be executed. Multiple sets can be provided. Can be combined with --plan to override set plans with specific plans.
- `--set-regex REGEX` — Regular expression to select test sets by name. Matches against names under [tests.set.<name>] (Python regex). Can be specified multiple times; expands to concrete set names before validation.
- `-p, --plan PLAN` — Plans to be executed. Multiple plans can be provided. Can be used standalone (without --tier/--set). When combined with --tier or --set, overrides any plans from config/set. Requires source and architectures via CLI or [tests] config when used standalone.
- `--test TEST` — Specify test name to be executed. Only used in conjunction with --plan or --tier.
- `--test-filter, --testfilter TESTFILTER` — Filter tests using FMF filter syntax. This allows fine-grained filtering of which tests to run.
- `--plan-filter, --planfilter PLANFILTER` — Filter plans using FMF filter syntax. This overrides any automatically generated plan filters from --tier.
- `--only-rhsm-mock-cdn` — Add tag:rhsm to the combined plan filter. This filters tests to only those tagged with 'rhsm'.
- `--no-rhsm` — Add tag:-rhsm and tag:-rhsm_stage to the combined plan filter. This excludes tests tagged with 'rhsm' or 'rhsm_stage' from execution.
- `--only-rhsm-stage-cdn` — Add tag:rhsm_stage to the combined plan filter, set product_phase=rc in TMT context, and set RHSM_MODE=stage in environment variables. This is used for testing RHSM stage environment.
- `--event EVENT` — Event name for ReportPortal launch gating and attributes. Can also be configured in test set configuration.
- `--git-url GIT_URL` — URL to the tests metadata repository. If not specified, uses the default one from the config file.
- `--git-ref GIT_REF` — Git ref (branch, tag, or commit) to checkout the test suite from. If not specified, uses the default one from the config file.
- `--architectures, --arch ARCHITECTURES` — Target architecture. Can be specified multiple times: --arch x86_64 --arch aarch64. If not specified, uses the default from the config file.
- `--pool POOL` — Specify a provisioning pool from Testing Farm.
- `--parallel-limit N` — Maximum number of plans to run in parallel. Overrides configuration files and hardcoded default (20).
- `--environment VAR=VAL` — Additional environment variables to be set in the request. Can be provided multiple times: --environment VAR1=VAL1 --environment VAR2=VAL2
- `--context KEY=VAL` — Additional TMT context key-value pairs. Merges into the generated context; warnings are shown on overrides (config, set, or duplicate CLI). Can be provided multiple times: --context key1=val1 --context key2=val2
- `--rp-launch RP_LAUNCH` — Override ReportPortal launch name from configuration. Sets TMT_PLUGIN_REPORT_REPORTPORTAL_LAUNCH environment variable.
- `--rp-description RP_DESCRIPTION` — Override ReportPortal description from configuration. Sets TMT_PLUGIN_REPORT_REPORTPORTAL_DESCRIPTION environment variable.
- `--wait` — Wait for successful API response after submitting request.
- `-n, --dry-run, --dryrun` — Print the payload that would be sent to Testing Farm without sending it.
- `--set-tag TAG` — Tag the run's manifest with a custom tag (select it later with --tag). Can be used multiple times.
- `-o, --format {terminal,gitlab,json}` — Output format. 'terminal' (default): colored output. 'gitlab' (default when -o is used without value): markdown code blocks and tables. 'json': machine-readable JSON to stdout (suppresses other output). (default: `terminal`)
- `--list-sets` — List available test sets from config and exit.
- `--list-sets-detail` — List available test sets with full configuration detail and exit.

### Deprecated

- `--auto-tag` — Deprecated: context is now always recorded in manifests. This flag is a no-op and will be removed in a future release.

### Examples

```
examples:
  enge test -s 9.7 -T tier0                           # compose build
  enge test --copr lp:pr123 -s 9.7 -T tier0           # COPR PR build
  enge test --brew leapp-0.1-2.el9 -T tier0            # brew build
  enge test --copr lp:pr123 --brew lpr-0.1-2.el9 -T tier0  # COPR + brew
  enge test -S pre-release-smoke                       # pre-configured test set
  enge test -S pre-release-smoke -n                    # preview payload
```

## report

Parse task IDs, Testing Farm artifact URLs, or Testing Farm API request URLs
from multiple sources.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--show-tests` — Display detailed test view. By default, only plan view is shown.
- `-s, --short` — Display shortened test and plan names. This is now the default; the flag is accepted for backward compatibility.
- `-l, --long` — Display full, verbatim test and plan names (the previous default).
- `-w, --wait` — Wait for the job to complete. Print the table afterwards
- `--download` — Download logs for requested run(s).
- `--skip-pass` — Skip PASSED results in table and log downloads.
- `--refresh` — Repair cached results for the selected run(s): recover tasks recorded with no results and fill metadata missing from caches written by older enge versions.
- `--show-ids` — Display only a list of UUIDs queried from the requested inputs.
- `-o, --format {terminal,gitlab,json}` — Output format. 'terminal' (default): colored output. 'gitlab' (default when -o is used without value): markdown code blocks and tables. 'json': machine-readable JSON to stdout (suppresses other output). (default: `terminal`)
- `--since DATE` — Only consider runs created on or after DATE, in UTC (YYYY-MM-DD = from 00:00:00 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = that long before now).
- `--until DATE` — Only consider runs created on or before DATE, in UTC (YYYY-MM-DD = through 23:59:59 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = exactly that long before now).
- `--list` — List all runs in the manifest store as a table. Combinable with --set/--tier/--arch/--tag/--since/--until to narrow results.
- `--run RUN_ID` — Select a run by manifest ID (repeatable; multiple runs are unioned, and other selectors further filter within them). Use 'enge report --list' to browse available runs.
- `--set SET` — Filter runs by test set name (repeatable, OR within).
- `--tier TIER` — Filter runs by tier (repeatable, OR within).
- `--arch ARCH` — Filter runs by architecture (repeatable, OR within).
- `--tag TAG` — Filter runs by tag (repeatable, OR within).

### Deprecated

- `--compare` — Deprecated: delegates to 'enge compare' with a WARNING. Will be removed in a future release; use 'enge compare' directly.

### Examples

```
examples:
  enge report                                          # report latest run
  enge report -i <uuid>                                # report specific task
  enge report --list                                   # browse all runs
  enge report --list --set smoke --since 3d            # filter runs
  enge report --run <run_id>                           # report specific run
  enge report --tag regression --show-tests            # detailed test view
  enge report -f tasks.txt -w                          # wait for completion
  enge compare --tag v1 --tag v2                       # compare runs (see 'enge compare --help')
```

## compare

Read cached results.json data (see 'enge report') and build a comparison
table across runs, one column per execution plus an always-present
consolidated column.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `--run RUN_ID` — Select a run by manifest ID (repeatable; multiple runs are unioned, and other selectors further filter within them). A single matched run is enough on its own.
- `--set SET` — Filter runs by test set name (repeatable, OR within). Display-only provenance -- never a comparison coordinate.
- `--tier TIER` — Filter runs by tier (repeatable, OR within).
- `--arch ARCH` — Filter runs by architecture (repeatable, OR within).
- `--tag TAG` — Filter runs by tag (repeatable, OR within).
- `--since DATE` — Only consider runs created on or after DATE, in UTC (YYYY-MM-DD = from 00:00:00 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = that long before now).
- `--until DATE` — Only consider runs created on or before DATE, in UTC (YYYY-MM-DD = through 23:59:59 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = exactly that long before now).
- `-s, --short` — Display shortened test and plan names. This is now the default; the flag is accepted for backward compatibility.
- `-l, --long` — Display full, verbatim test and plan names (the previous default).
- `--show-tests` — Display detailed test view. By default, only plan view is shown.
- `--splitarch` — One table per (tier, arch) instead of folding arch into columns. Combinable with --splitpath.
- `--splitpath` — One table per (tier, upgrade-path) instead of folding the upgrade-path into columns. Combinable with --splitarch.
- `--lineage` — Collapse each run's reruns into one column per root task: every cell lists the per-generation verdicts plus a terminal marker. Runs are selected with --run only (a rerun's run resolves to its roots).
- `--retry-count N` — With --lineage: evaluate the [X] (exhausted) marker against N reruns per key. Without it, [X] is never shown.
- `-o, --format {terminal,gitlab,json}` — Output format. 'terminal' (default): colored output. 'gitlab' (default when -o is used without value): markdown code blocks and tables. 'json': machine-readable JSON to stdout (suppresses other output). (default: `terminal`)

### Examples

```
examples:
  enge compare --tag regression                        # all tagged runs, one table per tier
  enge compare --set smoke --tier tier0 --show-tests   # detailed test view
  enge compare --run <run_id> --tier tier1             # single run is enough on its own
  enge compare --splitarch --tier tier1                # one table per (tier, arch)
  enge compare --splitpath --tier tier1                # one table per (tier, upgrade-path)
  enge compare --lineage --run <run_id> --retry-count 2  # one column per rerun lineage
```

## rerun

Rerun failed or errored tasks from previous runs.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--set-tag TAG` — Tag the run's manifest with a custom tag (select it later with --tag). Can be used multiple times.
- `-n, --dry-run, --dryrun` — Print the payload that would be sent to Testing Farm without sending it.
- `-o, --format {terminal,gitlab,json}` — Output format. 'terminal' (default): colored output. 'gitlab' (default when -o is used without value): markdown code blocks and tables. 'json': machine-readable JSON to stdout (suppresses other output). (default: `terminal`)
- `--error` — Rerun only jobs that reported ERROR state.
- `--fail` — Rerun only jobs that reported FAILED state.
- `--run RUN_ID` — Select a run by manifest ID for rerun (repeatable; multiple runs are unioned, and other selectors further filter within them).
- `--set SET` — Filter runs by test set name (repeatable, OR within).
- `--tier TIER` — Filter runs by tier (repeatable, OR within).
- `--arch ARCH` — Filter runs by architecture (repeatable, OR within).
- `--tag TAG` — Filter runs by tag (repeatable, OR within).
- `--since DATE` — Only consider runs created on or after DATE, in UTC (YYYY-MM-DD = from 00:00:00 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = that long before now).
- `--until DATE` — Only consider runs created on or before DATE, in UTC (YYYY-MM-DD = through 23:59:59 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = exactly that long before now).

### Deprecated

- `--auto-tag` — Deprecated: context is now always recorded in manifests. This flag is a no-op and will be removed in a future release.

## run

Dispatch like 'enge test', wait for the results, rerun what failed
(at most --retry-count times per failing test or plan), and repeat
until nothing is left to rerun. Prints one lineage table at the end
(see 'enge compare --lineage'); progress goes to stderr.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-s, --source SOURCE` — Source compose to be upgraded. Can be provided in a format of <major>.<minor> (e.g. 8.10), explicit compose name (e.g. RHEL-8.10.0-Nightly), symbolic RHUI compose (e.g. RHEL-8-rhui, RHEL-8-sap-hana-rhui, RHEL-8-sap-netweaver-rhui), CentOS Stream format (e.g. CentOS-Stream-9, stream-9, cs-9, stream9, cs9), or a cloud-image source alias/name for Alma Linux, Rocky Linux or Oracle Linux (e.g. alma97, rocky97, oracle9, 'AlmaLinux OS 9.7.20251118 x86_64', 'Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2'). Aliases are configured in [sources.images]; Oracle Linux also requires --pool (or a set/[tests] pool). If --target is not specified, the path is resolved to <major + 1>.<minor - 6> (e.g. 8.10 -> 9.4), unless overridden by [composes.target_map] in config. Required unless --set is provided.
- `-t, --target TARGET` — Target compose for upgrade. Can be provided in a format of <major>.<minor> (e.g. 9.4) or explicit compose name (e.g. RHEL-9.4.0-Nightly). When --source is CentOS Stream, providing only the major version (e.g. 10) is allowed. If not specified, resolved from [composes.target_map] in config (keyed by source <major>.<minor>), falling back to <source_major + 1>.<source_minor - 6> on a miss.
- `--copr COPR` — COPR build reference: alias:version (e.g., lp:pr123, lpr:main) or numeric BuildID. Aliases: lp=leapp, lpr=leapp-repository. If neither --copr nor --brew is specified, compose artifacts are used. Both may be combined to install builds from both sources in one request.
- `--brew BREW` — Test a brew build RC. Accepts either version reference (0.1.2-3) or TaskID. Both are validated via Brew API. Task IDs are resolved to their NVR, and the NVR is used in the Testing Farm payload. If neither of copr/brew is specified, the compose build is tested. Both may be combined to install builds from both sources in one request.
- `-T, --tier TIER` — Test tier(s) to be executed. Multiple tiers can be provided. Can be combined with --plan to override config plans with specific plans.
- `-S, --set SET` — Test set to be executed. Multiple sets can be provided. Can be combined with --plan to override set plans with specific plans.
- `--set-regex REGEX` — Regular expression to select test sets by name. Matches against names under [tests.set.<name>] (Python regex). Can be specified multiple times; expands to concrete set names before validation.
- `-p, --plan PLAN` — Plans to be executed. Multiple plans can be provided. Can be used standalone (without --tier/--set). When combined with --tier or --set, overrides any plans from config/set. Requires source and architectures via CLI or [tests] config when used standalone.
- `--test TEST` — Specify test name to be executed. Only used in conjunction with --plan or --tier.
- `--test-filter, --testfilter TESTFILTER` — Filter tests using FMF filter syntax. This allows fine-grained filtering of which tests to run.
- `--plan-filter, --planfilter PLANFILTER` — Filter plans using FMF filter syntax. This overrides any automatically generated plan filters from --tier.
- `--only-rhsm-mock-cdn` — Add tag:rhsm to the combined plan filter. This filters tests to only those tagged with 'rhsm'.
- `--no-rhsm` — Add tag:-rhsm and tag:-rhsm_stage to the combined plan filter. This excludes tests tagged with 'rhsm' or 'rhsm_stage' from execution.
- `--only-rhsm-stage-cdn` — Add tag:rhsm_stage to the combined plan filter, set product_phase=rc in TMT context, and set RHSM_MODE=stage in environment variables. This is used for testing RHSM stage environment.
- `--event EVENT` — Event name for ReportPortal launch gating and attributes. Can also be configured in test set configuration.
- `--git-url GIT_URL` — URL to the tests metadata repository. If not specified, uses the default one from the config file.
- `--git-ref GIT_REF` — Git ref (branch, tag, or commit) to checkout the test suite from. If not specified, uses the default one from the config file.
- `--architectures, --arch ARCHITECTURES` — Target architecture. Can be specified multiple times: --arch x86_64 --arch aarch64. If not specified, uses the default from the config file.
- `--pool POOL` — Specify a provisioning pool from Testing Farm.
- `--parallel-limit N` — Maximum number of plans to run in parallel. Overrides configuration files and hardcoded default (20).
- `--environment VAR=VAL` — Additional environment variables to be set in the request. Can be provided multiple times: --environment VAR1=VAL1 --environment VAR2=VAL2
- `--context KEY=VAL` — Additional TMT context key-value pairs. Merges into the generated context; warnings are shown on overrides (config, set, or duplicate CLI). Can be provided multiple times: --context key1=val1 --context key2=val2
- `--rp-launch RP_LAUNCH` — Override ReportPortal launch name from configuration. Sets TMT_PLUGIN_REPORT_REPORTPORTAL_LAUNCH environment variable.
- `--rp-description RP_DESCRIPTION` — Override ReportPortal description from configuration. Sets TMT_PLUGIN_REPORT_REPORTPORTAL_DESCRIPTION environment variable.
- `--set-tag TAG` — Tag the run's manifest with a custom tag (select it later with --tag). Can be used multiple times.
- `-o, --format {terminal,gitlab}` — Output format of the final table. 'terminal' (default): colored output. 'gitlab' (default when -o is used without value): markdown code blocks. (default: `terminal`)
- `--retry-count N` — Rerun each failing test (or failing plan without test results) at most N times (default: 2).
- `--timeout HOURS` — Stop waiting for a generation after HOURS (default: 24). Nothing is canceled; continue later with --resume.
- `--resume ROOT_RUN_ID` — Continue the loop whose first run is ROOT_RUN_ID instead of dispatching: harvest its unfinished runs, then keep rerunning under that loop's own --retry-count and --timeout unless given again.

### Deprecated

- `--auto-tag` — Deprecated: context is now always recorded in manifests. This flag is a no-op and will be removed in a future release.

### Examples

```
examples:
  enge run -s 9.7 -T tier0                            # rerun failures twice
  enge run -S pre-release-smoke --retry-count 1       # one rerun per key
  enge run --resume <root_run_id>                     # continue a stopped loop
```

## reportportal

Create and manage ReportPortal launches through the ReportPortal API.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--since DATE` — Only consider items from on or after DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `--until DATE` — Only consider items from on or before DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `-n, --dry-run, --dryrun` — Show what would be sent to ReportPortal without actually sending it.

### Subcommands

- `finish` — Finish ReportPortal launches by resolving task state.
- `enrich` — Enrich launches with Testing Farm artifact logs.
- `delete-logs` — Delete all log entries from ReportPortal launches.
- `delete-stale` — Delete stale launches (stopped/interrupted with no test items).
- `check` — Test ReportPortal connection and show sample data.

#### finish

##### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `--enrich` — Enrich launches with artifact logs before finishing.
- `--all` — Operate on all IN_PROGRESS launches (no task input needed).
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--since DATE` — Only consider items from on or after DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `--until DATE` — Only consider items from on or before DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `-n, --dry-run, --dryrun` — Show what would be sent to ReportPortal without actually sending it.

#### enrich

##### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `--all` — Enrich all launches (any status, no task input needed).
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--since DATE` — Only consider items from on or after DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `--until DATE` — Only consider items from on or before DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `-n, --dry-run, --dryrun` — Show what would be sent to ReportPortal without actually sending it.

#### delete-logs

##### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `--all` — Delete logs from all IN_PROGRESS launches.
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `-n, --dry-run, --dryrun` — Show which logs would be deleted without actually deleting them.

#### delete-stale

##### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `--since DATE` — Only consider items from on or after DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `--until DATE` — Only consider items from on or before DATE (YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y).
- `-n, --dry-run, --dryrun` — Show which launches would be deleted without actually deleting them.

#### check

##### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.

## cancel

Cancel running or queued Testing Farm tasks by sending DELETE requests.

### Options

- `-h, --help` — show this help message and exit
- `-c, --config CONFIG` — Custom path to the config file.
- `-v, --verbose` — Increase output verbosity. -v for verbose, -vv for full debug.
- `-f, --file FILE` — Filepath containing request IDs, artifact URLs, or request URLs to parse. Can be provided multiple times: -f file1 -f ~/file2
- `-i, --input ID_OR_URL` — Request ID, artifact URL, or request URL to parse from command line. Can be provided multiple times: -i id1 -i id2
- `--run RUN_ID` — Select a run by manifest ID to cancel (repeatable; multiple runs are unioned, and other selectors further filter within them).
- `--set SET` — Filter runs by test set name (repeatable, OR within).
- `--tier TIER` — Filter runs by tier (repeatable, OR within).
- `--arch ARCH` — Filter runs by architecture (repeatable, OR within).
- `--tag TAG` — Filter runs by tag (repeatable, OR within).
- `--since DATE` — Only consider runs created on or after DATE, in UTC (YYYY-MM-DD = from 00:00:00 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = that long before now).
- `--until DATE` — Only consider runs created on or before DATE, in UTC (YYYY-MM-DD = through 23:59:59 UTC that day; relative: 6h, 3d, 2w, 1m, 1y = exactly that long before now).
- `-n, --dry-run, --dryrun` — Show which tasks would be cancelled without actually cancelling them.

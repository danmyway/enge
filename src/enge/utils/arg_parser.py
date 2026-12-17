#!/usr/bin/env python3
"""
Command-line argument parser for enge.

This module defines all CLI arguments and subcommands for the enge tool,
ensuring clear, consistent, and conflict-free argument definitions.
"""

import argparse

try:
    import argcomplete
except ImportError:
    argcomplete = None
from typing import Optional


def _copr_ref_type(value):
    """Lazy converter for --copr to avoid importing heavy deps at import time."""
    from .tf_artifact import CoprRef

    return CoprRef(value)


def _brew_ref_type(value):
    """Lazy converter for --brew to avoid importing heavy deps at import time."""
    from .tf_artifact import BrewRef

    return BrewRef(value)


def _add_input_source_args(
    parser: argparse.ArgumentParser, suppress: bool = False
) -> None:
    """
    Add common input source arguments (-f/--file, -i/--input)
    to a parser. Used by report, rerun, reportportal, and cancel subcommands.

    Set *suppress* on a parser nested under one that declares the same
    dests (the ``reportportal`` leaves): the real default then lives only on
    the outer parser, so an inner default cannot overwrite a value given
    before the subcommand.
    """
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument(
        "-f",
        "--file",
        action="append",
        default=default,
        metavar="FILE",
        help="Filepath containing request IDs, artifact URLs, or request URLs to parse. "
        "Can be provided multiple times: -f file1 -f ~/file2",
    )

    parser.add_argument(
        "-i",
        "--input",
        action="append",
        default=default,
        metavar="ID_OR_URL",
        help="Request ID, artifact URL, or request URL to parse from command line. "
        "Can be provided multiple times: -i id1 -i id2",
    )


def _add_dryrun_arg(
    parser: argparse.ArgumentParser,
    help_text: Optional[str] = None,
    suppress: bool = False,
) -> None:
    """
    Add --dryrun argument to a parser.

    Args:
        parser: The parser to add the argument to
        help_text: Custom help text. If None, uses a default message.
        suppress: Declare the argument with ``default=argparse.SUPPRESS``
            (see ``_add_input_source_args``).
    """
    default_help = (
        "Print the payload that would be sent to Testing Farm without sending it."
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        "--dryrun",
        action="store_true",
        default=argparse.SUPPRESS if suppress else False,
        dest="dryrun",
        help=help_text or default_help,
    )


def _add_date_filter_args(
    parser: argparse.ArgumentParser,
    manifest_utc: bool = False,
    suppress: bool = False,
) -> None:
    """Add ``--since`` and ``--until`` date filter arguments to a parser.

    Set *manifest_utc* for the subcommands that select manifests by their
    UTC ``created_at`` (report, compare, rerun, cancel); the
    ``reportportal`` parsers filter in local time and keep the generic
    wording. Set *suppress* as for ``_add_input_source_args``.
    """
    default = argparse.SUPPRESS if suppress else None
    if manifest_utc:
        since_help = (
            "Only consider runs created on or after DATE, in UTC "
            "(YYYY-MM-DD = from 00:00:00 UTC that day; relative: "
            "6h, 3d, 2w, 1m, 1y = that long before now)."
        )
        until_help = (
            "Only consider runs created on or before DATE, in UTC "
            "(YYYY-MM-DD = through 23:59:59 UTC that day; relative: "
            "6h, 3d, 2w, 1m, 1y = exactly that long before now)."
        )
    else:
        since_help = (
            "Only consider items from on or after DATE "
            "(YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y)."
        )
        until_help = (
            "Only consider items from on or before DATE "
            "(YYYY-MM-DD or relative: 6h, 3d, 2w, 1m, 1y)."
        )
    parser.add_argument("--since", metavar="DATE", default=default, help=since_help)
    parser.add_argument("--until", metavar="DATE", default=default, help=until_help)


def _add_format_arg(parser: argparse.ArgumentParser, choices=None) -> None:
    """Add -o/--format output format argument to a parser."""
    parser.add_argument(
        "-o",
        "--format",
        dest="output_format",
        choices=choices or ["terminal", "gitlab", "json"],
        nargs="?",
        default="terminal",
        const="gitlab",
        help="Output format. 'terminal' (default): colored output. "
        "'gitlab' (default when -o is used without value): markdown code blocks and tables. "
        "'json': machine-readable JSON to stdout (suppresses other output).",
    )


def _add_tagging_args(parser: argparse.ArgumentParser) -> None:
    """
    Add common tagging arguments (--set-tag, --auto-tag) to a parser.
    Used by test and rerun subcommands.
    """
    parser.add_argument(
        "--set-tag",
        action="append",
        metavar="TAG",
        help="Tag the run's manifest with a custom tag (select it later with "
        "--tag). Can be used multiple times.",
    )

    parser.add_argument(
        "--auto-tag",
        action="store_true",
        help="Deprecated: context is now always recorded in manifests. "
        "This flag is a no-op and will be removed in a future release.",
    )


def _global_args_parent(suppress: bool = False) -> argparse.ArgumentParser:
    """Build the parent parser holding the global ``-c``, ``-v`` and ``-d``.

    With *suppress* every default is ``argparse.SUPPRESS``, so the arguments
    parse exactly as before but leave the namespace untouched unless the user
    passed them. Use the real-default parent on the root parser only.
    """
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument(
        "-c",
        "--config",
        default=argparse.SUPPRESS if suppress else None,
        help="Custom path to the config file.",
    )
    parent.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=argparse.SUPPRESS if suppress else 0,
        help="Increase output verbosity. -v for verbose, -vv for full debug.",
    )
    parent.add_argument(
        "-d",
        "--debug",
        action="store_true",
        default=argparse.SUPPRESS if suppress else False,
        help=argparse.SUPPRESS,
    )
    return parent


def _add_dispatch_args(parser: argparse.ArgumentParser) -> None:
    """Add the arguments of `enge test` that say what to dispatch.

    Everything from ``-s/--source`` to ``--rp-description``, in that order.
    Execution, output and discovery flags (``--wait``, ``-n``, tagging,
    ``-o``, ``--list-sets``) stay with each subcommand.
    """
    parser.add_argument(
        "-s",
        "--source",
        required=False,  # Will be validated later based on whether --set is provided
        help="Source compose to be upgraded. "
        "Can be provided in a format of <major>.<minor> (e.g. 8.10), explicit compose name (e.g. RHEL-8.10.0-Nightly), "
        "symbolic RHUI compose (e.g. RHEL-8-rhui, RHEL-8-sap-hana-rhui, "
        "RHEL-8-sap-netweaver-rhui), "
        "CentOS Stream format (e.g. CentOS-Stream-9, stream-9, cs-9, stream9, cs9), "
        "or a cloud-image source alias/name for Alma Linux, Rocky Linux or Oracle Linux "
        "(e.g. alma97, rocky97, oracle9, 'AlmaLinux OS 9.7.20251118 x86_64', "
        "'Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2'). Aliases are configured in [sources.images]; "
        "Oracle Linux also requires --pool (or a set/[tests] pool). "
        "If --target is not specified, the path is resolved to <major + 1>.<minor - 6> (e.g. 8.10 -> 9.4), "
        "unless overridden by [composes.target_map] in config. "
        "Required unless --set is provided.",
    )

    parser.add_argument(
        "-t",
        "--target",
        help="Target compose for upgrade. "
        "Can be provided in a format of <major>.<minor> (e.g. 9.4) or explicit compose name (e.g. RHEL-9.4.0-Nightly). "
        "When --source is CentOS Stream, providing only the major version (e.g. 10) is allowed. "
        "If not specified, resolved from [composes.target_map] in config (keyed by source "
        "<major>.<minor>), falling back to <source_major + 1>.<source_minor - 6> on a miss.",
    )

    # Artifact sources
    parser.add_argument(
        "--copr",
        type=_copr_ref_type,
        action="append",
        nargs="?",
        default=None,
        const=None,
        help="COPR build reference: alias:version (e.g., lp:pr123, lpr:main) or numeric BuildID. "
        "Aliases: lp=leapp, lpr=leapp-repository. "
        "If neither --copr nor --brew is specified, compose artifacts are used. "
        "Both may be combined to install builds from both sources in one request.",
    )

    parser.add_argument(
        "--brew",
        type=_brew_ref_type,
        action="append",
        nargs="?",
        default=None,
        const=None,
        help="Test a brew build RC. "
        "Accepts either version reference (0.1.2-3) or TaskID. Both are validated via Brew API. "
        "Task IDs are resolved to their NVR, and the NVR is used in the Testing Farm payload. "
        "If neither of copr/brew is specified, the compose build is tested. "
        "Both may be combined to install builds from both sources in one request.",
    )

    # Test planning and filtering
    parser.add_argument(
        "-T",
        "--tier",
        action="append",
        help="Test tier(s) to be executed. Multiple tiers can be provided. "
        "Can be combined with --plan to override config plans with specific plans.",
    )

    parser.add_argument(
        "-S",
        "--set",
        action="append",
        help="Test set to be executed. Multiple sets can be provided. "
        "Can be combined with --plan to override set plans with specific plans.",
    )

    parser.add_argument(
        "--set-regex",
        action="append",
        metavar="REGEX",
        help=(
            "Regular expression to select test sets by name. "
            "Matches against names under [tests.set.<name>] (Python regex). "
            "Can be specified multiple times; expands to concrete set names before validation."
        ),
    )

    parser.add_argument(
        "-p",
        "--plan",
        action="append",
        help=(
            "Plans to be executed. Multiple plans can be provided. "
            "Can be used standalone (without --tier/--set). "
            "When combined with --tier or --set, overrides any plans from config/set. "
            "Requires source and architectures via CLI or [tests] config when used standalone."
        ),
    )

    parser.add_argument(
        "--test",
        help="Specify test name to be executed. "
        "Only used in conjunction with --plan or --tier.",
    )

    parser.add_argument(
        "--test-filter",
        "--testfilter",
        dest="testfilter",
        help="Filter tests using FMF filter syntax. "
        "This allows fine-grained filtering of which tests to run.",
    )

    parser.add_argument(
        "--plan-filter",
        "--planfilter",
        dest="planfilter",
        help="Filter plans using FMF filter syntax. "
        "This overrides any automatically generated plan filters from --tier.",
    )

    parser.add_argument(
        "--only-rhsm-mock-cdn",
        action="store_true",
        help="Add tag:rhsm to the combined plan filter. "
        "This filters tests to only those tagged with 'rhsm'.",
    )

    parser.add_argument(
        "--no-rhsm",
        action="store_true",
        help="Add tag:-rhsm and tag:-rhsm_stage to the combined plan filter. "
        "This excludes tests tagged with 'rhsm' or 'rhsm_stage' from execution.",
    )

    parser.add_argument(
        "--only-rhsm-stage-cdn",
        action="store_true",
        help="Add tag:rhsm_stage to the combined plan filter, "
        "set product_phase=rc in TMT context, and set RHSM_MODE=stage in environment variables. "
        "This is used for testing RHSM stage environment.",
    )

    parser.add_argument(
        "--event",
        help="Event name for ReportPortal launch gating and attributes. "
        "Can also be configured in test set configuration.",
    )

    parser.add_argument(
        "--git-url",
        help="URL to the tests metadata repository. "
        "If not specified, uses the default one from the config file.",
    )

    parser.add_argument(
        "--git-ref",
        help="Git ref (branch, tag, or commit) to checkout the test suite from. "
        "If not specified, uses the default one from the config file.",
    )

    parser.add_argument(
        "--architectures",
        "--arch",
        action="append",
        help="Target architecture. Can be specified multiple times: --arch x86_64 --arch aarch64. "
        "If not specified, uses the default from the config file.",
    )

    parser.add_argument(
        "--pool",
        help="Specify a provisioning pool from Testing Farm.",
    )

    parser.add_argument(
        "--parallel-limit",
        type=int,
        metavar="N",
        help="Maximum number of plans to run in parallel. Overrides configuration files and hardcoded default (20).",
    )

    parser.add_argument(
        "--environment",
        action="append",
        metavar="VAR=VAL",
        help="Additional environment variables to be set in the request. "
        "Can be provided multiple times: --environment VAR1=VAL1 --environment VAR2=VAL2",
    )

    parser.add_argument(
        "--context",
        action="append",
        metavar="KEY=VAL",
        help=(
            "Additional TMT context key-value pairs. "
            "Merges into the generated context; warnings are shown on overrides (config, set, or duplicate CLI). "
            "Can be provided multiple times: --context key1=val1 --context key2=val2"
        ),
    )

    # ReportPortal integration
    parser.add_argument(
        "--rp-launch",
        help="Override ReportPortal launch name from configuration. "
        "Sets TMT_PLUGIN_REPORT_REPORTPORTAL_LAUNCH environment variable.",
    )

    parser.add_argument(
        "--rp-description",
        help="Override ReportPortal description from configuration. "
        "Sets TMT_PLUGIN_REPORT_REPORTPORTAL_DESCRIPTION environment variable.",
    )


def _add_run_parser(subparsers, common_sub: argparse.ArgumentParser) -> None:
    """The `enge run` subparser: `enge test`'s dispatch and tagging flags,
    plus the loop's own. The loop's flags default to SUPPRESS; their real
    defaults live in `enge.run`."""
    run = subparsers.add_parser(
        "run",
        help="Dispatch, then rerun failures until every result settles.",
        description=(
            "Dispatch like 'enge test', wait for the results, rerun what failed\n"
            "(at most --retry-count times per failing test or plan), and repeat\n"
            "until nothing is left to rerun. Prints one lineage table at the end\n"
            "(see 'enge compare --lineage'); progress goes to stderr."
        ),
        parents=[common_sub],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  enge run -s 9.7 -T tier0                            # rerun failures twice\n"
            "  enge run -S pre-release-smoke --retry-count 1       # one rerun per key\n"
            "  enge run --resume <root_run_id>                     # continue a stopped loop\n"
        ),
    )

    _add_dispatch_args(run)
    _add_tagging_args(run)

    run.add_argument(
        "-o",
        "--format",
        dest="output_format",
        choices=["terminal", "gitlab"],
        nargs="?",
        default="terminal",
        const="gitlab",
        help="Output format of the final table. 'terminal' (default): colored "
        "output. 'gitlab' (default when -o is used without value): markdown "
        "code blocks.",
    )

    run.add_argument(
        "--retry-count",
        type=int,
        metavar="N",
        default=argparse.SUPPRESS,
        help="Rerun each failing test (or failing plan without test results) "
        "at most N times (default: 2).",
    )

    run.add_argument(
        "--timeout",
        type=float,
        metavar="HOURS",
        default=argparse.SUPPRESS,
        help="Stop waiting for a generation after HOURS (default: 24). Nothing "
        "is canceled; continue later with --resume.",
    )

    run.add_argument(
        "--resume",
        metavar="ROOT_RUN_ID",
        default=argparse.SUPPRESS,
        help="Continue the loop whose first run is ROOT_RUN_ID instead of "
        "dispatching: harvest its unfinished runs, then keep rerunning under "
        "that loop's own --retry-count and --timeout unless given again.",
    )


def build_parser() -> argparse.ArgumentParser:
    """
    Build the enge command-line argument parser tree.

    Returns:
        argparse.ArgumentParser: The fully constructed parser, including
        all subcommands and subparsers.
    """
    # Global arguments. argparse copies every key of a subparser's namespace
    # onto its parent's, so a subparser that redeclares these with real
    # defaults would overwrite a value given before the subcommand. The root
    # parser owns the real defaults; every subparser gets the SUPPRESS copy.
    common = _global_args_parent()
    common_sub = _global_args_parent(suppress=True)

    parser = argparse.ArgumentParser(
        description="Send requests to and get results back from Testing Farm conveniently.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        parents=[common],
    )

    subparsers = parser.add_subparsers(dest="action", help="Available commands")

    # ==================== TEST SUBCOMMAND ====================
    test = subparsers.add_parser(
        "test",
        help="Dispatch a job to the Testing Farm API endpoint.",
        description="Send requests to Testing Farm conveniently.",
        parents=[common_sub],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  enge test -s 9.7 -T tier0                           # compose build\n"
            "  enge test --copr lp:pr123 -s 9.7 -T tier0           # COPR PR build\n"
            "  enge test --brew leapp-0.1-2.el9 -T tier0            # brew build\n"
            "  enge test --copr lp:pr123 --brew lpr-0.1-2.el9 -T tier0  # COPR + brew\n"
            "  enge test -S pre-release-smoke                       # pre-configured test set\n"
            "  enge test -S pre-release-smoke -n                    # preview payload\n"
        ),
    )

    _add_dispatch_args(test)

    # Execution control
    test.add_argument(
        "--wait",
        action="store_true",
        help="Wait for successful API response after submitting request.",
    )

    _add_dryrun_arg(test)
    _add_tagging_args(test)
    _add_format_arg(test)

    # Discovery
    test.add_argument(
        "--list-sets",
        action="store_true",
        help="List available test sets from config and exit.",
    )

    test.add_argument(
        "--list-sets-detail",
        action="store_true",
        help="List available test sets with full configuration detail and exit.",
    )

    # ==================== REPORT SUBCOMMAND ====================
    report = subparsers.add_parser(
        "report",
        help="Report results for requested tasks.",
        description="Parse task IDs, Testing Farm artifact URLs, or Testing Farm API request URLs\n"
        "from multiple sources.",
        parents=[common_sub],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  enge report                                          # report latest run\n"
            "  enge report -i <uuid>                                # report specific task\n"
            "  enge report --list                                   # browse all runs\n"
            "  enge report --list --set smoke --since 3d            # filter runs\n"
            "  enge report --run <run_id>                           # report specific run\n"
            "  enge report --tag regression --show-tests            # detailed test view\n"
            "  enge report -f tasks.txt -w                          # wait for completion\n"
            "  enge compare --tag v1 --tag v2                       # compare runs (see 'enge compare --help')\n"
        ),
    )

    # Input sources
    _add_input_source_args(report)

    # Output control
    report.add_argument(
        "--show-tests",
        action="store_true",
        help="Display detailed test view. By default, only plan view is shown.",
    )

    report_short_group = report.add_mutually_exclusive_group()
    report_short_group.add_argument(
        "-s",
        "--short",
        action="store_true",
        help="Display shortened test and plan names. This is now the "
        "default; the flag is accepted for backward compatibility.",
    )
    report_short_group.add_argument(
        "-l",
        "--long",
        action="store_true",
        help="Display full, verbatim test and plan names (the previous default).",
    )

    report.add_argument(
        "-w",
        "--wait",
        action="store_true",
        help="Wait for the job to complete. Print the table afterwards",
    )

    report.add_argument(
        "--download", action="store_true", help="Download logs for requested run(s)."
    )

    report.add_argument(
        "--skip-pass",
        action="store_true",
        help="Skip PASSED results in table and log downloads.",
    )

    report.add_argument(
        "--compare",
        action="store_true",
        help="Deprecated: delegates to 'enge compare' with a WARNING. "
        "Will be removed in a future release; use 'enge compare' directly.",
    )

    report.add_argument(
        "--refresh",
        action="store_true",
        help="Repair cached results for the selected run(s): recover tasks "
        "recorded with no results and fill metadata missing from caches "
        "written by older enge versions.",
    )

    report.add_argument(
        "--show-ids",
        action="store_true",
        help="Display only a list of UUIDs queried from the requested inputs.",
    )

    report.add_argument(
        "--jira",
        action="store_true",
        help=argparse.SUPPRESS,
    )

    _add_format_arg(report, choices=["terminal", "gitlab", "json"])

    _add_date_filter_args(report, manifest_utc=True)

    report.add_argument(
        "--list",
        action="store_true",
        help="List all runs in the manifest store as a table. "
        "Combinable with --set/--tier/--arch/--tag/--since/--until to narrow results.",
    )

    report.add_argument(
        "--run",
        metavar="RUN_ID",
        action="append",
        help="Select a run by manifest ID (repeatable; multiple runs are "
        "unioned, and other selectors further filter within them). "
        "Use 'enge report --list' to browse available runs.",
    )

    report.add_argument(
        "--set",
        dest="filter_set",
        metavar="SET",
        action="append",
        help="Filter runs by test set name (repeatable, OR within).",
    )

    report.add_argument(
        "--tier",
        dest="filter_tier",
        metavar="TIER",
        action="append",
        help="Filter runs by tier (repeatable, OR within).",
    )

    report.add_argument(
        "--arch",
        dest="filter_arch",
        metavar="ARCH",
        action="append",
        help="Filter runs by architecture (repeatable, OR within).",
    )

    report.add_argument(
        "--tag",
        dest="filter_tag",
        metavar="TAG",
        action="append",
        help="Filter runs by tag (repeatable, OR within).",
    )

    # ==================== COMPARE SUBCOMMAND ====================
    compare = subparsers.add_parser(
        "compare",
        help="Compare results.json caches across runs, with a consolidated column.",
        description="Read cached results.json data (see 'enge report') and build a comparison\n"
        "table across runs, one column per execution plus an always-present\n"
        "consolidated column.",
        parents=[common_sub],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  enge compare --tag regression                        # all tagged runs, one table per tier\n"
            "  enge compare --set smoke --tier tier0 --show-tests   # detailed test view\n"
            "  enge compare --run <run_id> --tier tier1             # single run is enough on its own\n"
            "  enge compare --splitarch --tier tier1                # one table per (tier, arch)\n"
            "  enge compare --splitpath --tier tier1                # one table per (tier, upgrade-path)\n"
            "  enge compare --lineage --run <run_id> --retry-count 2  # one column per rerun lineage\n"
        ),
    )

    compare.add_argument(
        "--run",
        metavar="RUN_ID",
        action="append",
        help="Select a run by manifest ID (repeatable; multiple runs are "
        "unioned, and other selectors further filter within them). "
        "A single matched run is enough on its own.",
    )

    compare.add_argument(
        "--set",
        dest="filter_set",
        metavar="SET",
        action="append",
        help="Filter runs by test set name (repeatable, OR within). "
        "Display-only provenance -- never a comparison coordinate.",
    )

    compare.add_argument(
        "--tier",
        dest="filter_tier",
        metavar="TIER",
        action="append",
        help="Filter runs by tier (repeatable, OR within).",
    )

    compare.add_argument(
        "--arch",
        dest="filter_arch",
        metavar="ARCH",
        action="append",
        help="Filter runs by architecture (repeatable, OR within).",
    )

    compare.add_argument(
        "--tag",
        dest="filter_tag",
        metavar="TAG",
        action="append",
        help="Filter runs by tag (repeatable, OR within).",
    )

    _add_date_filter_args(compare, manifest_utc=True)

    compare_short_group = compare.add_mutually_exclusive_group()
    compare_short_group.add_argument(
        "-s",
        "--short",
        action="store_true",
        help="Display shortened test and plan names. This is now the "
        "default; the flag is accepted for backward compatibility.",
    )
    compare_short_group.add_argument(
        "-l",
        "--long",
        action="store_true",
        help="Display full, verbatim test and plan names (the previous default).",
    )

    compare.add_argument(
        "--show-tests",
        action="store_true",
        help="Display detailed test view. By default, only plan view is shown.",
    )

    compare.add_argument(
        "--splitarch",
        action="store_true",
        help="One table per (tier, arch) instead of folding arch into columns. "
        "Combinable with --splitpath.",
    )

    compare.add_argument(
        "--splitpath",
        action="store_true",
        help="One table per (tier, upgrade-path) instead of folding the "
        "upgrade-path into columns. Combinable with --splitarch.",
    )

    compare.add_argument(
        "--lineage",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Collapse each run's reruns into one column per root task: every "
        "cell lists the per-generation verdicts plus a terminal marker. Runs "
        "are selected with --run only (a rerun's run resolves to its roots).",
    )

    compare.add_argument(
        "--retry-count",
        type=int,
        metavar="N",
        default=argparse.SUPPRESS,
        help="With --lineage: evaluate the [X] (exhausted) marker against N "
        "reruns per key. Without it, [X] is never shown.",
    )

    compare.add_argument(
        "--jira",
        action="store_true",
        help=argparse.SUPPRESS,
    )

    _add_format_arg(compare, choices=["terminal", "gitlab", "json"])

    # ==================== RERUN SUBCOMMAND ====================
    rerun = subparsers.add_parser(
        "rerun",
        help="Parse given tasks and rerun specified jobs.",
        description="Rerun failed or errored tasks from previous runs.",
        parents=[common_sub],
    )

    # Input sources
    _add_input_source_args(rerun)

    # Rerun control
    _add_tagging_args(rerun)
    _add_dryrun_arg(rerun)
    _add_format_arg(rerun)

    rerun.add_argument(
        "--error",
        action="store_true",
        help="Rerun only jobs that reported ERROR state.",
    )

    rerun.add_argument(
        "--fail",
        action="store_true",
        help="Rerun only jobs that reported FAILED state.",
    )

    rerun.add_argument(
        "--run",
        metavar="RUN_ID",
        action="append",
        help="Select a run by manifest ID for rerun (repeatable; multiple "
        "runs are unioned, and other selectors further filter within them).",
    )

    rerun.add_argument(
        "--set",
        dest="filter_set",
        metavar="SET",
        action="append",
        help="Filter runs by test set name (repeatable, OR within).",
    )

    rerun.add_argument(
        "--tier",
        dest="filter_tier",
        metavar="TIER",
        action="append",
        help="Filter runs by tier (repeatable, OR within).",
    )

    rerun.add_argument(
        "--arch",
        dest="filter_arch",
        metavar="ARCH",
        action="append",
        help="Filter runs by architecture (repeatable, OR within).",
    )

    rerun.add_argument(
        "--tag",
        dest="filter_tag",
        metavar="TAG",
        action="append",
        help="Filter runs by tag (repeatable, OR within).",
    )

    _add_date_filter_args(rerun, manifest_utc=True)

    # ==================== RUN SUBCOMMAND ====================
    _add_run_parser(subparsers, common_sub)

    # ==================== REPORTPORTAL SUBCOMMAND ====================
    reportportal = subparsers.add_parser(
        "reportportal",
        help="Manage ReportPortal launches.",
        description="Create and manage ReportPortal launches through the ReportPortal API.",
        parents=[common_sub],
    )

    rp_subparsers = reportportal.add_subparsers(dest="rp_subcommand")

    # --- finish ---
    rp_finish = rp_subparsers.add_parser(
        "finish",
        help="Finish ReportPortal launches by resolving task state.",
        parents=[common_sub],
    )
    rp_finish.add_argument(
        "--enrich",
        action="store_true",
        dest="enrich",
        help="Enrich launches with artifact logs before finishing.",
    )
    rp_finish.add_argument(
        "--all",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="all_launches",
        help="Operate on all IN_PROGRESS launches (no task input needed).",
    )
    _add_input_source_args(rp_finish, suppress=True)
    _add_date_filter_args(rp_finish, suppress=True)
    _add_dryrun_arg(
        rp_finish,
        help_text="Show what would be sent to ReportPortal without actually sending it.",
        suppress=True,
    )

    # --- enrich ---
    rp_enrich = rp_subparsers.add_parser(
        "enrich",
        help="Enrich launches with Testing Farm artifact logs.",
        parents=[common_sub],
    )
    rp_enrich.add_argument(
        "--all",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="all_launches",
        help="Enrich all launches (any status, no task input needed).",
    )
    _add_input_source_args(rp_enrich, suppress=True)
    _add_date_filter_args(rp_enrich, suppress=True)
    _add_dryrun_arg(
        rp_enrich,
        help_text="Show what would be sent to ReportPortal without actually sending it.",
        suppress=True,
    )

    # --- delete-logs ---
    rp_delete_logs = rp_subparsers.add_parser(
        "delete-logs",
        help="Delete all log entries from ReportPortal launches.",
        parents=[common_sub],
    )
    rp_delete_logs.add_argument(
        "--all",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="all_launches",
        help="Delete logs from all IN_PROGRESS launches.",
    )
    _add_input_source_args(rp_delete_logs, suppress=True)
    _add_dryrun_arg(
        rp_delete_logs,
        help_text="Show which logs would be deleted without actually deleting them.",
        suppress=True,
    )

    # --- delete-stale ---
    rp_delete_stale = rp_subparsers.add_parser(
        "delete-stale",
        help="Delete stale launches (stopped/interrupted with no test items).",
        parents=[common_sub],
    )
    _add_date_filter_args(rp_delete_stale, suppress=True)
    _add_dryrun_arg(
        rp_delete_stale,
        help_text="Show which launches would be deleted without actually deleting them.",
        suppress=True,
    )

    # --- check ---
    rp_subparsers.add_parser(
        "check",
        help="Test ReportPortal connection and show sample data.",
        parents=[common_sub],
    )

    # --- Deprecated flag-verb aliases (hidden from help) ---
    rp_compat = reportportal.add_mutually_exclusive_group()
    rp_compat.add_argument("--finish", action="store_true", help=argparse.SUPPRESS)
    rp_compat.add_argument("--test", action="store_true", help=argparse.SUPPRESS)
    rp_compat.add_argument(
        "--delete-logs",
        action="store_true",
        dest="delete_logs",
        help=argparse.SUPPRESS,
    )
    rp_compat.add_argument(
        "--delete-stale",
        action="store_true",
        dest="delete_stale",
        help=argparse.SUPPRESS,
    )
    reportportal.add_argument(
        "--enrich-logs",
        action="store_true",
        dest="enrich_logs",
        help=argparse.SUPPRESS,
    )
    reportportal.add_argument(
        "--all-launches",
        action="store_true",
        dest="all_launches",
        help=argparse.SUPPRESS,
    )
    _add_input_source_args(reportportal)
    _add_date_filter_args(reportportal)
    _add_dryrun_arg(
        reportportal,
        help_text="Show what would be sent to ReportPortal without actually sending it.",
    )

    # ==================== CANCEL SUBCOMMAND ====================
    cancel = subparsers.add_parser(
        "cancel",
        help="Cancel Testing Farm tasks.",
        description="Cancel running or queued Testing Farm tasks by sending DELETE requests.",
        parents=[common_sub],
    )

    # Input sources
    _add_input_source_args(cancel)

    cancel.add_argument(
        "--run",
        metavar="RUN_ID",
        action="append",
        help="Select a run by manifest ID to cancel (repeatable; multiple "
        "runs are unioned, and other selectors further filter within them).",
    )

    cancel.add_argument(
        "--set",
        dest="filter_set",
        metavar="SET",
        action="append",
        help="Filter runs by test set name (repeatable, OR within).",
    )

    cancel.add_argument(
        "--tier",
        dest="filter_tier",
        metavar="TIER",
        action="append",
        help="Filter runs by tier (repeatable, OR within).",
    )

    cancel.add_argument(
        "--arch",
        dest="filter_arch",
        metavar="ARCH",
        action="append",
        help="Filter runs by architecture (repeatable, OR within).",
    )

    cancel.add_argument(
        "--tag",
        dest="filter_tag",
        metavar="TAG",
        action="append",
        help="Filter runs by tag (repeatable, OR within).",
    )

    _add_date_filter_args(cancel, manifest_utc=True)

    # Cancel control
    _add_dryrun_arg(
        cancel,
        help_text="Show which tasks would be cancelled without actually cancelling them.",
    )

    return parser


def get_arguments(args: Optional[list] = None) -> argparse.Namespace:
    """
    Define and parse command-line arguments for enge.

    Args:
        args: Optional list of arguments to parse (for testing).
              If None, parses from sys.argv.

    Returns:
        argparse.Namespace: Parsed command-line arguments
    """
    parser = build_parser()
    if argcomplete:
        argcomplete.autocomplete(parser)
    return parser.parse_args(args)

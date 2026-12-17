# Table of contents
1. [Introduction](#enge)
2. [Prerequisites](#prerequisites)
   1. [API configuration](#api-configuration)
      1. [Testing Farm API key](#testing-farm-api-key)
   2. [Cloud Resources Tag](#cloud-resources-tag)
3. [Setting up](#setting-up)
   1. [Installation](#installation)
      1. [Enable the copr repository](#enable-the-copr-repository)
      2. [Install](#install)
      3. [Set up the configuration file](#set-up-the-configuration-file)
         1. [Configuration locations and precedence](#configuration-locations-and-precedence)
         2. [Default configuration and version check](#default-configuration-and-version-check)
         3. [System-wide configuration (RPM installs)](#system-wide-configuration-rpm-installs)
   2. [Usage](#usage)
      1. [Common Options](#common-options)
      2. [Sub-Commands](#sub-commands)
         1. [Test](#test)
            1. [RHSM-Specific Filtering](#rhsm-specific-filtering)
            2. [Compose resolution and target derivation](#compose-resolution-and-target-derivation)
         2. [Test Sets](#test-sets)
         3. [TMT Context Integration](#tmt-context-integration)
         4. [ReportPortal Integration](#reportportal-integration)
            1. [ReportPortal Launch Management](#reportportal-launch-management)
         5. [Report](#report)
         6. [Compare](#compare)
         7. [Run](#run)
         8. [Rerun](#rerun)
         9. [Cancel](#cancel)
         10. [Manifest Store and Run History](#manifest-store-and-run-history)
   3. [Troubleshooting configuration and validation](#troubleshooting-configuration-and-validation)

ENGE
=
### ENGE is a New Generation of the [tesar](https://github.com/danmyway/tesar) Tool
#### Send requests to the Testing Farm API through the command line interface
This tool mimics the ability of the Packit project to dispatch a test request to the Testing Farm endpoint.
The features are custom tailored around for the user's comfort.
The additional value is not only in the ability to quickly dispatch a test request job without the knowledge of any specific build IDs, but also in the possibility to quickly get and read results from the command line interface.

# Prerequisites

### API Configuration

#### Testing Farm API Key

To be able to send requests to Testing Farm API, you need to obtain the API key.
Please, kindly refer to [testing farm onboarding](https://docs.testing-farm.io/general/0.1/onboarding.html)
to request the API key.<br>
Add the obtained api_key to the config file as instructed below, or export it as an environment variable:

```bash
export TESTING_FARM_API_TOKEN="your-api-key"
```

> **Priority**: config value > environment variable. If `api_key` is set in `enge.toml`, the environment variable is ignored.

### Cloud Resources Tag

Each team using the Testing Farm to run test efforts has a BusinessUnit tag assigned.<br>
Those are important to use for correct reporting efforts of a cloud spend for each team.<br>
Ask peers in your team for the tag value.

# Setting up

### Installation

#### Enable the copr repository

```
sudo dnf copr enable danmyway/enge
```

If you are brave enough, though not advised, you can try out the development repository.

```
sudo dnf copr enable danmyway/enge-devel
```

#### Install

```
dnf install enge
```
>__NOTE__:<br>Additionally the tool should be installable from the repository root with `pip install .`

#### Set up the configuration file
The template for the config file is available in the root of the repository. The default locations for the config file are `~/.config/enge_user_config.toml`, `~/enge_user_config.toml`, or `/etc/enge/enge_user_config.toml`. A custom path to a config file can be specified through the commandline option `-c`.<br>
In case of any question, please reach out to the project maintainer(s).

##### Configuration locations and precedence
Configuration is assembled from three layers, lowest to highest precedence:

```
  bundled defaults        (always loaded from the package)
       ↑
  system / external       /etc/enge/enge_default_config.toml
                          /etc/enge/enge_user_config.toml
       ↑
  user                    ~/.config/enge_user_config.toml
                          ~/enge_user_config.toml
                          (or -c/--config <path>)
```

Each layer is **merged per-key** over the layer below; nested TOML tables merge recursively. Keys omitted from a higher layer inherit from the lower layer. Empty-string `""` values inherit from the layer below with a WARNING naming the file and key.

- **`-c/--config <path>`** replaces the **user** layer only — bundled and system layers remain active underneath.
- **User locations** are searched in order; the first existing file is used:
  - `~/.config/enge_user_config.toml`
  - `~/enge_user_config.toml`

##### Default configuration and version check
enge ships with a bundled default configuration used as the base for all settings. System-level configs under `/etc/enge/` are merged over bundled defaults per-key.

>__NOTE__: Pre-configured default configuration file will be distributed in the leapp-tests repository.

If you maintain the default configuration in a different location (for example,
checked out from a private repository), point enge to it by adding
`default_config_path = '/path/to/enge_default_config.toml'` either at the root of
your `enge.toml` or inside the `[common]` section. When set, this path replaces
the system layer (bundled defaults still apply underneath).

If both are present, enge compares their `version` fields (semantic-like `X.Y.Z`, e.g. `2025.08.27`), and **logs a warning** when the system default under `/etc/enge/enge_default_config.toml` appears older than the bundled example, suggesting an update.

Key default paths from the bundled defaults (can be overridden in your `enge.toml`):

- **Manifest store**: `~/.local/share/enge/runs/` (XDG_DATA_HOME respected)
- **Latest pointer**: `~/.local/state/enge/latest`
- **Logs directory**: `/var/tmp/enge/logs/`
- **Results store**: `~/.local/share/enge/results/` (XDG_DATA_HOME respected; `enge report` gap-fills `<run_id>.json` + verbatim xunit here for manifest-backed invocations — see `CLAUDE.md` "Results.json format")

##### System-wide configuration (RPM installs)
When installed via RPM, the following files are provided under `/etc/enge/`:

- `enge_default_config.toml` — system default configuration merged per-key over bundled defaults
- `enge_user_config.toml` — an empty user configuration file (marked as `noreplace` so upgrades do not overwrite local changes)

### Usage

#### Sub-Commands
Enge provides several commands for comprehensive test workflow management:<br>
`test` feeds the request payload with provided config options or arguments and dispatches a test job to the Testing Farm.<br>
`report` outputs the test results back to the command line.<br>
`compare` compares cached `results.json` data across multiple runs, with an always-present consolidated column.<br>
`rerun` re-dispatches failed or errored test jobs.<br>
`run` dispatches like `test`, waits, reruns what failed until nothing is left to rerun, then prints one lineage table and exits with a code that grades the result.<br>
`cancel` cancels running or queued Testing Farm tasks. Reads the same input as the report module — default is the latest manifest; use `--run <id>`, `--file`, or `--input` to select specific runs.

#### Common Options

**Output format (`-o` / `--format`)**

Controls how results are rendered. Available modes:
- `terminal` (default) — colored rich output with panels and tables
- `json` — machine-readable JSON on stdout; logs go to stderr
- `gitlab` — plain text wrapped in triple-backtick fences for GitLab MR comments

The hidden `--jira` flag produces `{noformat}` fences for Jira tickets.

**Verbosity (`-v` / `--verbose`)**

- Default — INFO-level messages
- `-v` — VERBOSE-level (extra detail without full debug noise)
- `-vv` or `--debug` — DEBUG-level (all internal tracing)

**Dry run (`-n` / `--dry-run`)**

Shows what would be sent without making API calls. Sensitive fields in payloads are redacted. The legacy spelling `--dryrun` is accepted as an alias.

**Short flags**

| Long form | Short |
|-----------|-------|
| `--source` | `-s` |
| `--target` | `-t` |
| `--tier` | `-T` |
| `--plan` | `-p` |
| `--set` | `-S` |
| `--dry-run` | `-n` |

**Test set discovery (`--list-sets` / `--list-sets-detail`)**

Quick-look at configured test sets without running anything:
```bash
enge test --list-sets            # brief table: name, path, arch, tiers
enge test --list-sets-detail     # full table: all set fields
```

**Shell completion**

Tab completion is available when `argcomplete` is installed:
```bash
pip install argcomplete
eval "$(register-python-argcomplete enge)"
```

##### Test

The goal of enge is to make requesting test jobs as easy as possible.<br>
A default artifact to install (if not specified otherwise) is the one available in the compose.<br>
The `--brew` and `--copr` options denote which type of a build artifact is to be requested for testing. Both may be combined to install builds from both sources in one request.<br>

**COPR Builds:**
- **Reference Format**: `alias:reference` (e.g., `lp:pr123`) or direct Build ID (integer, e.g., `12345`)
- **Package Aliases**:
  - `lp` → leapp
  - `lpr` → leapp-repository
- **Automatic Package Resolution**: All packages from the build are fetched from COPR API and included as full NVRAs (name-version-release.arch)
- **Chroot Derivation**: Automatically derived from source version (e.g., source 8.10 → epel-8-x86_64)
- **Multi-Package Builds**: When a COPR build produces multiple packages (e.g., leapp-repository builds produce leapp-upgrade-el8toel9, leapp-upgrade-el8toel9-deps, etc.), all non-source packages are automatically included in the Testing Farm payload

**Brew Builds:**
- Provide either the NVR (e.g., leapp-0.16.0-1.el9) or the TaskID
- Both are validated via the Brew API
- Task IDs are automatically resolved to their corresponding NVR
- The NVR is always used in the Testing Farm payload for consistency<br>
Multiple `--plan` options can be specified and will be dispatched in separate jobs.
`--tier` options allow you to run predefined test tiers from your configuration.
`--set` options allow you to use pre-configured test sets (see Test Sets section below).
`--set-regex` allows selecting multiple test sets by Python regular expression (expanded to concrete set names before validation).
**Plan Override Behavior:** When using `--plan` with `--tier` or `--set`, the CLI plans override any `plans` defined in configuration or test sets.
When using `--plan-filter` or `--test-filter` to specify a singular test, it is disallowed to request multiple `--plan` options in one command (legacy spellings `--planfilter`/`--testfilter` are accepted).<br>
Use `--wait` if waiting for a successful response from the endpoint is required.
If for any reason you would need to verify the validity of the raw payload, use `--dry-run` to get it pretty-printed to the command line.

Use `--set-tag` to attach custom tags to the dispatch manifest (can be used multiple times). Tags are stored in the manifest's `tags` array and queryable via `enge report --list --tag <tag>`.
The `--source` argument is required unless using `--set` (which defines source in the configuration).

```
# Test copr build by Build ID
enge test --copr 12345 --source 8.10 --plan /plans/tier0

# Test leapp PR#123 with plan named basic_sanity_check
enge test --copr lp:pr123 --source 9.7 --plan /plans/tier0/basic_sanity_checks

# Test leapp-repository PR#456 on RHEL 8 to 9
enge test --copr lpr:pr456 --source 8.10 --plan /plans/tier0

# Run every test plan for brew build 0.12-3 on all composes
enge test --brew 0.12-3 --plan /plans

# Specify more individual test plans
enge test --brew 0.12-3 --plan /plans/tier0/basic_sanity_checks --plan /plans/tier1/whatever_else

# Test with both COPR and brew builds in one request
enge test --copr lp:pr123 --brew lpr-0.1-2.el9 --source 9.7 --tier tier0

# Test using predefined tiers with leapp PR
enge test --copr lp:pr123 --source 9.7 --tier tier0 --tier tier1

# Test using a predefined test set
enge test --set pre-release-smoke

# Select multiple sets by regex (names under [tests.set.<name>])
enge test --set-regex '^pre-release-.*'

# Combine exact and regex selection (deduplicated, order preserved)
enge test --set pre-release-smoke --set-regex 'regression-[0-9]+'

# Test with custom tags (stored in manifest)
enge test --copr lp:pr123 --source 9.7 --tier tier0 --set-tag regression --set-tag pr123

# Use Task ID - automatically resolved to NVR in payload
enge test --brew 12345678 --tier tier0

# Combine tier with specific plans (CLI plans override config `plans`)
enge test --tier tier0 --plan /plans/custom-plan --source 9.7

# Override test set `plans` with CLI plans
enge test --set pre-release-smoke --plan /plans/override-plan

# Test multiple brew packages (each gets NVR in TMT context)
enge test --brew leapp-0.16.0-1.el9 --brew leapp-repository-0.1-32.el9 --tier tier0

# Provide additional TMT context values (CLI overrides config)
enge test --source 9.7 --plan /plans/tier0 --context event=nightly --context custom_key=custom_value

# Multiple architectures in non-set mode create one request per architecture
enge test --source 9.7 --plan /plans/tier0 --arch s390x --arch x86_64

# Test both leapp and leapp-repository PRs
enge test --copr lp:pr123 --copr lpr:321 --source 9.7 --tier tier0
# (All packages from the build are automatically included)

# Filter to only RHSM-tagged tests
enge test --source 9.7 --tier tier0 --only-rhsm-mock-cdn

# Exclude RHSM-tagged tests
enge test --source 9.7 --tier tier0 --no-rhsm

# Filter to RHSM tests with stage environment configuration
enge test --source 9.7 --tier tier0 --only-rhsm-stage-cdn

# Test with CentOS Stream as source (various alias formats supported)
enge test --source CentOS-Stream-9 --plan /plans/tier0
enge test --source stream-9 --plan /plans/tier0
enge test --source cs-9 --plan /plans/tier0
enge test --source stream9 --plan /plans/tier0

# Test with Alma Linux / Rocky Linux / Oracle Linux as source (cloud images)
# (configure aliases under [sources.images] in enge.toml)
enge test --source alma97 --plan /plans/tier0 --arch x86_64
enge test --source rocky97 --plan /plans/tier0 --arch aarch64
enge test --source oracle9 --pool azure-oamg --plan /plans/tier0 --arch x86_64

# Or pass direct image names
enge test --source "AlmaLinux OS 9.7.20251118 x86_64" --plan /plans/tier0
enge test --source "Rocky-9-EC2-Base-9.7-20251123.2.aarch64" --plan /plans/tier0
enge test --source "Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2" --pool azure-oamg --plan /plans/tier0
```

###### RHSM-Specific Filtering

Enge provides specialized options for testing Red Hat Subscription Manager (RHSM) functionality:

**`--only-rhsm-mock-cdn`**
- Adds `tag:rhsm` to the combined plan filter
- Filters test execution to only tests tagged with 'rhsm' in test metadata
- Can be combined with tiers, test sets, or standalone

**`--no-rhsm`**
- Adds `tag:-rhsm` and `tag:-rhsm_stage` to the combined plan filter
- Excludes tests tagged with 'rhsm' or 'rhsm_stage' from execution
- Useful for running all tests except RHSM-specific ones
- Can be combined with tiers, test sets, or standalone

**`--only-rhsm-stage-cdn`**
- Adds `tag:rhsm_stage` to the combined plan filter (stage plans carry `rhsm_stage`, not `rhsm`)
- Additionally configures the stage environment:
  - Sets `RHSM_MODE=stage` in environment variables
  - Sets `product_phase=rc` in TMT context
- Used specifically for testing RHSM against the stage CDN environment

**Examples:**
```bash
# Run tier0 tests that are RHSM-tagged only
enge test --source 9.7 --tier tier0 --only-rhsm-mock-cdn

# Run tier0 tests excluding RHSM-tagged tests
enge test --source 9.7 --tier tier0 --no-rhsm

# Run RHSM tests with stage environment configuration
enge test --source 9.7 --tier tier0 --only-rhsm-stage-cdn

# Combine with test sets
enge test --set pre-release-smoke --only-rhsm-mock-cdn

# Exclude RHSM tests from a test set
enge test --set pre-release-smoke --no-rhsm

# Use with specific plans
enge test --source 9.7 --plan /plans/subscription --only-rhsm-stage-cdn
```

**Filter Behavior:**
- Without RHSM flags: `tag:8to9 & enabled:true`
- With `--only-rhsm-mock-cdn`: `tag:8to9 & tag:rhsm & enabled:true`
- With `--no-rhsm`: `tag:8to9 & tag:-rhsm & tag:-rhsm_stage & enabled:true`
- With `--only-rhsm-stage-cdn`: `tag:8to9 & tag:rhsm_stage & enabled:true` (plus environment variables)
- With tier: `tag:8to9 & tag:tier[0] & tag:rhsm & enabled:true`
- With tier and `--no-rhsm`: `tag:8to9 & tag:tier[0] & tag:-rhsm & tag:-rhsm_stage & enabled:true`

###### Compose resolution and target derivation

- You can specify composes as a simple version `MAJOR.MINOR` (e.g., `9.7`), a full compose name (e.g., `RHEL-9.7.0-Nightly`), or CentOS Stream format.
- **CentOS Stream sources** are supported with the following aliases (all case-insensitive):
  - `CentOS-Stream-9`, `centos-stream-9` (full format)
  - `stream-9`, `cs-9` (short format with hyphen)
  - `stream9`, `cs9` (short format without hyphen)
  - When CentOS Stream is used as source, the compose name in the request body is set to `CentOS-Stream-<major>`, `SOURCE_RELEASE`/`TARGET_RELEASE` environment variables use the major version only, and the TMT context `distro`/`target_distro` default to `centos-<major>` and `rhel-<major>` respectively (with `target_distro` switching to `centos-<major>` when `TARGET_OS=centos` is provided via `--environment`).
- **Alma Linux / Rocky Linux sources** are supported as cloud-image sources (AWS AMIs):
  - **Alias mode**: define aliases in `[sources.images]` in `enge.toml`, e.g. `alma97 = 'AlmaLinux OS 9.7.20251118'`, `rocky97 = 'Rocky-9-EC2-Base-9.7-20251123.2'`, then use `--source alma97` / `--source rocky97`.
  - **Direct mode**: pass full AMI source names directly (with or without architecture suffix), e.g. `AlmaLinux OS 9.7.20251118 x86_64`, `Rocky-9-EC2-Base-9.7-20251123.2.aarch64`.
  - For Alma/Rocky AMI sources, only `x86_64` and `aarch64` architectures are supported.
- **Oracle Linux sources** are supported as Azure image URNs, configured in the same `[sources.images]` table:
  - **Alias mode**: define an alias in `[sources.images]`, e.g. `oracle9 = 'Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2'`, then use `--source oracle9`. **Direct mode**: pass the URN itself, e.g. `--source "Oracle:Oracle-Linux:ol98-lvm-gen2:9.8.2"`.
  - The URN already encodes its architecture, so enge sends it to Testing Farm unchanged — no architecture suffix is appended (unlike Alma/Rocky AMI names).
  - Only `x86_64` is supported; requesting `aarch64` is rejected.
  - A Testing Farm **provisioning pool is required** — set it with `--pool`, a test set's `pool` key, or `[tests].pool` (currently `azure-oamg`). enge supplies no default: without a pool, `enge test` exits `2` before sending anything.
- The former `[sources.ami]` table still works but is deprecated: enge reads it underneath `[sources.images]` (an alias defined in both resolves to the `[sources.images]` value) and logs one deprecation WARNING per run while it holds any alias.
- **RHUI sources** (`RHEL-<major>-rhui`, `RHEL-<major>-sap-hana-rhui`, `RHEL-<major>-sap-netweaver-rhui`, and other `RHEL-<major>-<middle>-rhui` variants) are passed through as-is without compose pinning. When an RHUI source is detected, `skip_guest_setup` is automatically set in the Testing Farm request pipeline settings.
- When CentOS Stream is the source, the `--target` argument may be provided as a major version only (e.g., `10`); it is automatically interpreted internally as `<major>.0` for compose pinning.
- When a simple version is provided, enge attempts to pin it to an actual compose name by consulting `testing_farm.composes_prod_url` from the configuration. It tries the following formats in order:
  - `RHEL-MAJOR.MINOR.0-Nightly` (RHEL 8/9 style)
  - `RHEL-MAJOR.MINOR-Nightly` (RHEL 10 style)
  If the `composes_prod_url` is not configured or resolution fails, enge falls back to `RHEL-MAJOR.MINOR.0-Nightly`.
- If `--target` is not provided, enge first looks up the source's `<major>.<minor>` in `[composes.target_map]` (config data, resolved exactly like an explicit `--target`); on a miss it falls back to the rule `target_major = source_major + 1`, `target_minor = max(0, source_minor - 6)`, forming the target compose name as `RHEL-target_major.target_minor.0-Nightly`. The map exists because the formula is only accurate at a compose's release time — a final z-stream source (e.g. `.10`) keeps the same default target on paper even after later minors ship, so `[composes.target_map]` lets that pinned-current value be corrected as data instead of code.

##### Test Sets

Test sets are pre-configured test scenarios that can be defined in your configuration file under `[tests.set]`. They allow you to define reusable test configurations with specific source/target composes, tiers, architectures, artifacts, and environment variables.

**Configuration Example:**
```toml
[tests.set.pre-release-smoke]
source = "9.7"
target = "10.1"  # Optional, will be auto-derived if not specified
tiers = ["tier0", "tier1"]
plans = ["/plans/custom-smoke", "/plans/integration"]  # Optional: specific plans (overridden by CLI --plan)
architectures = ["x86_64", "aarch64"]
git_ref = "main"
parallel_limit = 20

# For COPR builds - use alias:reference format
[tests.set.pre-release-smoke.copr_api]
# No package specification needed - all packages from build are included automatically
# Reference format: "alias:ref" where alias is lp (leapp) or lpr (leapp-repository)
build_references = ["lp:pr123"]

# For Brew builds
[tests.set.pre-release-smoke.brew_api]
package = "leapp"
build_reference = "leapp-0.1.2-3.el9"

[tests.set.pre-release-smoke.environment]
TARGET_RELEASE_URL = "https://some.url/to-the-target"
EXPERIMENTAL = "true"
```

**FMF Filters:**

Test sets can define `plan_filter` and `test_filter` to bake FMF filter expressions into the set, avoiding repeated CLI `--plan-filter`/`--test-filter` usage:

```toml
[tests.set.custom-scope]
source = "9.7"
tiers = ["tier0"]
architectures = ["x86_64"]
git_ref = "main"
plan_filter = "tag:custom & enabled:true"  # overrides tier-generated plan filter
test_filter = "tag:fast"                   # passed to Testing Farm as test filter
```

Priority: `CLI --plan-filter` > set `plan_filter` > tier-generated filter.
Priority: `CLI --test-filter` > set `test_filter`.

Naming specific `plans` does **not** suppress the tier-generated filter: a
set (or preset) with a non-empty `tiers` still sends the tier's tag filter
alongside the named plan, so a plan that doesn't carry a matching
`tier[0-9]` tag — e.g. a verification plan — resolves to zero tests even
though it was named explicitly. To select plans by name without a tier
filter, make the set untiered (`tiers = []`, below) or set `plan_filter`
directly to override the tier-generated one.

**Untiered Sets:**

`tiers = []` makes a test set untiered. Its requests carry no tier: enge adds no tier tag to the plan filter and no `tier` to the TMT context, and `tier` is `null` in the manifest and in `results.json`, so `enge compare` puts these runs in their own `tier: untiered` table. Without a tier, plan selection rests on the set, so an untiered set must name plans (in the set, its preset, `[tests]`, or `--plan`) or a plan filter (in the set, its preset, or `--plan-filter`); otherwise `enge test` exits `99` before sending anything. No plan entry of an untiered set may be empty or blank either, because an empty entry sends no plan name and so selects every plan; that also exits `99`. With plans and no plan filter, the generated filter is the upgrade-path tag plus `enabled:true`. `-T/--tier` on the command line still wins over `tiers = []`.

```toml
[tests.set.verification]
source = "9.7"
tiers = []                               # untiered
plans = ['/plans/verification($|/)']     # required unless plan_filter is set
architectures = ["x86_64"]
```

Leaving `tiers` out is not the same: such a set falls back to `[tests].tiers`. A preset with `tiers = []` makes every set that extends it and leaves `tiers` out untiered.

When a test set defines multiple tiers and architectures, a separate payload is generated for every combination of tier and architecture. If the test set also includes specific plans, each (tier, architecture, plan) combination generates a separate request. An untiered set counts as a single tier here.

**Usage:**
- Use `--set <set-name>` to run a predefined test set
- Multiple sets can be specified: `--set set1 --set set2`
- Use `--set-regex <regex>` to select sets by name using Python regular expressions; can be specified multiple times
- CLI arguments override test set configurations when provided
- Test sets can define plans, artifacts, environment variables, and test selection criteria
- When using `--plan` with `--set`, CLI plans completely override any plans defined in the test set
- The `--source` argument is not required when using `--set` (it's defined in the set configuration)

`--set-regex` behavior:
- Matches against names defined under `[tests.set.<name>]` in configuration
- Each regex expands to all matching set names; expansions are logged for visibility
- Combined with `--set`, results are merged, order-preserved, and de-duplicated
- Invalid patterns or patterns that match nothing cause a clear error listing available sets

Examples:
```bash
# Run all regression sets like regression-1, regression-2, ...
enge test --set-regex 'regression-[0-9]+$'

# Combine with exact set
enge test --set smoke --set-regex 'regression-.*'
```

**Presets:**

Presets define reusable key bundles that test sets can inherit via `extends`.
A preset lives at `[tests.preset.<name>]` in any config layer (bundled,
system, or user).  A set that carries `extends = "<name>"` inherits every
key from the preset that the set itself does not define.  Set keys wholly
replace the preset's — nested tables are NOT deep-merged.

```toml
# Preset: common RHSM-bundle settings
[tests.preset.rhsm_base]
environment = { RHSM_SETUP = "1", CDN_TYPE = "stage" }
git_ref = "rhsm-branch"
tiers = ["tier0"]

# Set: inherits the preset, overrides source/target
[tests.set.rhsm-9to10]
extends = "rhsm_base"
source = "9.6"
target = "10.1"
architectures = ["x86_64"]
```

Rules:
- One level only — a preset must not carry `extends` (exit 99 if it does).
- Unknown `extends` target is a configuration error (exit 99).
- `""` in a set key inherits the preset value (with a warning).
- Configs with zero presets and zero `extends` resolve identically to before.

**Priority Order:**
- CLI arguments > Test Set > Preset > Main configuration > Bundled defaults
- For context: Derived base > [tests].context > [tests.set.<name>].context > CLI --context
- For architectures: CLI `--architectures/--arch` overrides set or tests defaults (warning logged)

##### TMT Context Integration

Enge automatically populates TMT context variables that are available to test scripts and TMT plugins (including ReportPortal integration). The context includes:

**Standard Context Fields:**
- `distro`: Source release (e.g., "rhel-9.7" for RHEL, "centos-9" for CentOS Stream)
- `target_distro`: Target release (e.g., "rhel-10.1" for RHEL sources, "rhel-10" for CentOS Stream sources, or "centos-10" when `TARGET_OS=centos`)
- `source_compose`: Source compose name (e.g., "RHEL-9.7.0-Nightly" for RHEL, "CentOS-Stream-9" for CentOS Stream). Spaces in compose names (e.g. Alma Linux AMI names) are replaced with dashes in TMT context so values work when passed to tmt.
- `upgrade_path`: Generated upgrade path (e.g., "9to10")
- `arch`: Target architecture (e.g., "x86_64")

**Conditional Context Fields:**
- `event`: Event name (from `--event` CLI arg or test set `event` field) or test set name fallback (only when using `--set`)
- `tier`: Test tier (when using `--tier` or test sets with tiers)
- `uniq_id`: Shortened ReportPortal launch UUID (when a ReportPortal launch is created for the request), format: "d51eba30-1956"
- `target_compose`: Target compose name (when `TARGET_COMPOSE_URL` environment variable is provided), format: "RHEL-10.0-19700101.0"

**Build Artifact Context:**
When using `--brew`, package version information is automatically added in the format `package_name: version-release`:
- `leapp`: "0.16.0-1.el9"
- `leapp-repository`: "0.1-32.el9"

When using `--copr`, all packages built in the COPR build are automatically included in the Testing Farm payload as full NVRAs (name-version-release.arch), ensuring all related packages are tested together.

**Configurable Context Defaults:**
You can define default context in config:
```toml
[tests.context]
product = "rhel"
team = "qe"

[tests.set.myset.context]
event = "override-newevent"
```
Merge order and overrides (warnings are logged on overrides):
1) Derived base (distro, target_distro, upgrade_path, etc.)
2) `[tests].context`
3) `[tests.set.<name>].context` (when using sets)
4) CLI `--context key=value`

**Example TMT Context (RHEL source):**
```json
{
  "distro": "rhel-9.7",
  "target_distro": "rhel-10.1",
  "source_compose": "RHEL-9.7.0-19700101.0",
  "upgrade_path": "9to10",
  "arch": "x86_64",
  "event": "pre-release-smoke",
  "tier": "tier0",
  "uniq_id": "d51eba30-1956",
  "target_compose": "RHEL-10.0-19700101.0",
  "leapp": "0.16.0-1.el9",
  "leapp-repository": "0.16.0-2.el9"
}
```

**Example TMT Context (CentOS Stream source):**
```json
{
  "distro": "centos-9",
  "target_distro": "rhel-10",
  "source_compose": "CentOS-Stream-9",
  "upgrade_path": "9to10",
  "arch": "x86_64",
  "event": "pre-release-smoke",
  "tier": "tier0"
}
```

**Example TMT Context (Alma Linux source):**
```json
{
  "distro": "alma-9.7",
  "target_distro": "rhel-10.1",
  "source_compose": "AlmaLinux-OS-9.7.20251118",
  "upgrade_path": "9to10",
  "arch": "x86_64",
  "event": "pre-release-smoke",
  "tier": "tier0"
}
```

##### ReportPortal Integration

Enge provides native ReportPortal integration that creates launches and manages test result uploads automatically. There is no dedicated CLI flag to opt in — RP launch creation is triggered automatically when the effective `event` (from `--event` or a test set's `event` field) is one of the RP-compatible events and `[reportportal]` (`url`, `token`, `project`) is configured. When triggered, enge creates ReportPortal launches directly via API and configures TMT to upload results to the appropriate launches.

**Per-Request Launch Strategy:**

When RP launch creation is triggered, enge creates one ReportPortal launch per individual test request. This provides maximum granularity and isolation for test results:

- **Launch 1**: `9to10~tier0~x86_64` → Contains tier0 results for x86_64
- **Launch 2**: `9to10~tier1~x86_64` → Contains tier1 results for x86_64
- **Launch 3**: `9to10~tier0~s390x` → Contains tier0 results for s390x
- **Launch 4**: `9to10~tier1~s390x` → Contains tier1 results for s390x

**Launch Naming Convention:**

Launch names follow the format: `{upgrade_path}~{tier}~{arch}`

- **Upgrade path**: The baseline-path token from the TMT context (e.g., `9to10`, `8to9`)
- **Tier**: Test tier (e.g., tier0, tier1)
- **Architecture**: Target architecture (e.g., x86_64, s390x, aarch64)
- **Stable names**: Event, date, and set name are excluded from the name so that the same upgrade path/tier/arch combination shares one RP history lane across release rotation. Event is carried by the `event` launch attribute; set is carried by the `set` attribute; time filtering uses RP-native `startTime`
- **Reruns**: Rerun launches use the same name as the original dispatch for identical coordinates — rerun identity is carried by the `rerun` tag and `parent_run_id` attribute

**Configuration:**

ReportPortal integration requires configuration in your `enge.toml`:

```toml
[reportportal]
url = "https://your-reportportal.company.com"
token = "your-reportportal-api-token"
project = "your-project-name"

# Optional: Default launch configuration
launch = "Custom Default Launch Name"
description = "Default launch description"
```

The API token can also be provided via environment variable:

```bash
export REPORTPORTAL_API_TOKEN="your-reportportal-api-token"
```

> **Priority**: config value > environment variable. If `token` is set in `enge.toml`, the environment variable is ignored.

**Test Set Event Configuration:**

Test sets can define event names for launch gating and attributes:

```toml
[tests.set.pre-release-smoke]
source = "9.7"
target = "10.1"
event = "release-candidate"  # Gates RP launch creation; carried as launch attribute
tiers = ["tier0", "tier1"]
architectures = ["x86_64", "s390x"]

[tests.set.pre-release-smoke.reportportal]
description = "Pre-release smoke testing with RC builds"
```

**Usage Examples:**

```bash
# Creates launches per request when [reportportal] is configured and the
# test set's event is RP-compatible: 9to10~tier0~x86_64, 9to10~tier1~x86_64, etc.
enge test --set smoke-tests

# --event sets the event used for launch gating; it is stored as an attribute (not in the name)
enge test --set smoke-tests --event "release-candidate"

# Works with legacy approach too
enge test --source 9.7 --tier tier0 --event "nightly-build"

# Rerun launches share the original dispatch name for the same coordinates
enge rerun --run <run_id>
```

**How It Works:**

1. **Launch Creation Phase**: During request processing, enge creates one ReportPortal launch for each individual test request
2. **UUID Distribution**: Each Testing Farm request receives `TMT_PLUGIN_REPORT_REPORTPORTAL_UPLOAD_TO_LAUNCH` with its unique launch UUID
3. **TMT Context Enhancement**: Each request gets a `uniq_id` field in TMT context with a shortened version of the launch UUID (first 12 characters)
4. **Result Upload**: TMT automatically uploads test results to the specific launch for that request
5. **Maximum Isolation**: Each test scenario gets its own launch, providing complete isolation and detailed tracking

**Structured Launch Attributes:**

Every launch created by enge carries structured attributes mirroring the manifest context vocabulary. These attributes enable server-side filtering and cross-referencing between RP launches and enge manifests:

- `run_id` — manifest ULID identifying the dispatch/rerun invocation
- `set` — test set name (when using `--set`)
- `tier` — test tier (e.g., `tier0`)
- `arch` — target architecture (e.g., `x86_64`)
- `event` — event name (from `--event` or test set config)
- `source` — source compose name (e.g., `RHEL-9.7.0-Nightly`)
- `target` — target compose name (e.g., `RHEL-10.1.0-Nightly`; omitted on rerun launches)
- `tool` — always `enge`
- `parent_run_id` — parent manifest ULID (rerun-created launches only)

Attributes are deduplicated by key against pre-existing TMT context attributes. Unavailable values are omitted (never empty). `run_id` is omitted on dry-run (no manifest exists).

**Testing Farm Payload Integration:**

When RP launch creation is triggered, enge automatically configures the Testing Farm payload with ReportPortal environment variables:

```json
{
  "environments": [
    {
      "arch": "x86_64",
      "tmt": {
        "environment": {
          "TMT_PLUGIN_REPORT_REPORTPORTAL_URL": "https://your-reportportal.com",
          "TMT_PLUGIN_REPORT_REPORTPORTAL_TOKEN": "your-token",
          "TMT_PLUGIN_REPORT_REPORTPORTAL_PROJECT": "your-project",
          "TMT_PLUGIN_REPORT_REPORTPORTAL_UPLOAD_TO_LAUNCH": "4cc4dbff-bcf3-49a2-8369-8b1f7c14d6df" # Assigned automatically based on the respective launch created before the request dispatch
        }
      }
    }
  ]
}
```

**Variable Filtering:**

When RP launch creation is triggered, enge automatically excludes conflicting variables to prevent TMT from creating its own launches:
- ✅ **Included**: `TMT_PLUGIN_REPORT_REPORTPORTAL_URL`, `TMT_PLUGIN_REPORT_REPORTPORTAL_TOKEN`, `TMT_PLUGIN_REPORT_REPORTPORTAL_PROJECT`, `TMT_PLUGIN_REPORT_REPORTPORTAL_UPLOAD_TO_LAUNCH`
- ❌ **Excluded**: `TMT_PLUGIN_REPORT_REPORTPORTAL_LAUNCH`, `TMT_PLUGIN_REPORT_REPORTPORTAL_LAUNCH_DESCRIPTION`

**Benefits:**

- **Maximum Granularity**: Each test request gets its own launch for complete isolation
- **Detailed Tracking**: Easy to identify specific tier/architecture combinations
- **Automated Management**: No manual launch creation or UUID management required
- **Consistent Naming**: Standardized launch names including tier information
- **Flexible Configuration**: Event names can be customized per test set or via CLI
- **TMT Integration**: Shortened UUID available in TMT context as `uniq_id` for test scripts
- **Test Set Focus**: Optimized for the modern test sets approach (legacy approach not supported)

###### ReportPortal Launch Management

The `enge reportportal` subcommand provides tools for managing ReportPortal launches after dispatch — finishing launches, enriching them with artifact logs, and deleting logs. Operations are organized as subcommands with explicit verbs instead of flag combinations.

**Subcommands:**

- `enge reportportal finish` — Finish IN_PROGRESS launches
- `enge reportportal enrich` — Enrich launches with artifact logs
- `enge reportportal delete-logs` — Delete logs from launches
- `enge reportportal delete-stale` — Delete empty launches
- `enge reportportal check` — Test ReportPortal connectivity

**Finishing Launches:**

Finish an IN_PROGRESS launch by resolving the Testing Farm task status and setting the appropriate end time and status on the RP launch.

```bash
# Finish launches resolved from the latest archived tasks
enge reportportal finish

# Finish launches for specific Testing Farm task(s)
enge reportportal finish -i <tf-task-uuid>

# Finish all IN_PROGRESS launches in the project (no TF input needed)
enge reportportal finish --all

# Preview what would be finished
enge reportportal finish --all --dry-run

# Enrich then finish in one step
enge reportportal finish --enrich -i <tf-task-uuid>
```

When using `--all`, the status and end time are derived from the RP test items within each launch (not from the current time). The Testing Farm artifacts URL is extracted from test-item descriptions and added to the launch description.

**Enriching Launches with Logs:**

Download artifact logs from the Testing Farm artifact endpoint and upload them to the corresponding RP launch. Only logs belonging to failed test items are attached — passed and skipped items are excluded to keep the RP interface focused on failures. Suite-level (unmapped) logs are included when at least one item in the launch has failed. Logs are downloaded in memory and uploaded in batches — nothing is written to disk.

```bash
# Enrich launches from specific TF task(s)
enge reportportal enrich -i <tf-task-uuid>

# Enrich all launches regardless of status (carpet bomb)
enge reportportal enrich --all

# Preview enrichment
enge reportportal enrich --all --dry-run
```

With `--all`, the artifacts URL is extracted from RP test-item descriptions (set by the TMT plugin), then `results.xml` is fetched to discover artifact files. No Testing Farm task input is needed.

**Deduplication:**

Enge prevents duplicate log uploads through two layers:

1. **Launch attribute** (`logs_attached=true`): After successful enrichment, this attribute is stamped on the launch. Subsequent runs skip launches with this attribute entirely — no API calls needed.
2. **Message-header matching**: Each uploaded log starts with a `### \`artifact-name\`` header. Before uploading, enge fetches existing logs from the launch's test items and filters out artifacts whose headers already exist.

This means you can safely run `enge reportportal enrich --all` repeatedly without creating duplicates.

**Deleting Logs:**

Remove all log entries from a launch.

```bash
# Delete logs from launches resolved from TF task(s)
enge reportportal delete-logs -i <tf-task-uuid>

# Delete logs from all IN_PROGRESS launches
enge reportportal delete-logs --all

# Preview deletion
enge reportportal delete-logs --all --dry-run
```

**Deleting Stale Launches:**

Delete launches that are stopped or interrupted and have no test items — empty launches left behind by failed or aborted dispatches.

```bash
# Delete all stale launches
enge reportportal delete-stale

# Preview which launches would be deleted
enge reportportal delete-stale --dry-run

# Only stale launches started before a given date
enge reportportal delete-stale --until 2025-12-31

# Combine both bounds
enge reportportal delete-stale --since 2025-01-01 --until 2025-06-30
```

**Date Filters (`--since` / `--until`):**

Narrow any launch-listing operation by date. Accepts absolute dates (`YYYY-MM-DD`) or relative aliases (`6h`, `3d`, `2w`, `1m`, `1y` — meaning "that many units ago from now"). With `--all` and `delete-stale` they narrow the launches themselves, by local start time. On task-based operations they instead select manifest runs in UTC, exactly as on `report`.

```bash
# Finish only launches started after a date
enge reportportal finish --all --since 2025-07-01

# Delete stale launches from the last 3 days
enge reportportal delete-stale --since 3d

# Delete stale launches older than 2 weeks
enge reportportal delete-stale --until 2w

# Enrich launches within a relative window
enge reportportal enrich --all --since 1m

# Mix absolute and relative
enge reportportal enrich --all --since 2025-01-01 --until 3m
```

The same `--since` / `--until` flags are also available on the `report` subcommand — see [Report](#report).

**Testing Connection:**

Verify your ReportPortal configuration and connectivity.

```bash
enge reportportal check
```

**Input Sources:**

All task-based operations (`finish`, `enrich`, `delete-logs` without `--all`) accept the same input sources as the report module:
- `-i/--input <uuid>` — Testing Farm task UUID(s)
- `-f/--file <path>` — file containing task UUIDs
- Default: reads the latest manifest from the manifest store

**Subcommand Reference:**

| Subcommand | Scope | Behavior |
|---|---|---|
| `finish --all` | IN_PROGRESS | Derives status & end time from test items, sets artifacts URL as description |
| `finish --enrich` | Task-based | Enriches artifact logs then finishes the launch in one command |
| `enrich --all` | All statuses | Enriches every launch; skips already-enriched (`logs_attached`) |
| `delete-logs --all` | IN_PROGRESS | Deletes all logs from each launch |
| `delete-stale` | STOPPED / INTERRUPTED | Deletes empty launches (no test items); standalone, no `--all` needed |

**Note:** The old flag-verb spellings (`--finish`, `--enrich-logs`, `--delete-logs`, `--delete-stale`, `--test`, `--all-launches`) still work for backward compatibility but emit a deprecation warning. They will be removed in a future release.

##### Report
With the report command you are able to get the results of the requested jobs straight to the command line.<br>
It works by parsing the xunit field in the request response.<br>
Results can be reported back in two levels - the default plan overview and `--show-tests` for a detailed tests overview.<br>
You can chain the report command with test command and use the `-w/--wait` argument to get the results back whenever the requests state is complete (or error in which case the job results cannot be and won't be reported due to the non-existent xunit field).<br>
`enge test` writes a JSON manifest to `~/.local/share/enge/runs/` for each dispatch invocation. The latest pointer at `~/.local/state/enge/latest` tracks the newest run.
Default invocation `enge report` reads tasks from the latest manifest. Use `enge report --list` to browse all runs, then `enge report --run <run_id>` to report a specific one.<br>
You can specify a different path to a file with `-f/--file` or pass task IDs with `-i/--input`. Both can be used multiple times, the task IDs will get aggregated and reported in a single table.<br>
Use structured filters `--set`, `--tier`, `--arch`, `--tag` to match against manifest metadata.<br>
Manifest-backed invocations (default latest run, `--run`, the structured filters above, or `--since`/`--until`) also gap-fill a local results cache under `~/.local/share/enge/results/<run_id>.json`, plus a byte-verbatim copy of each task's xunit under `~/.local/share/enge/results/<run_id>/<task_id>.xml` — see `CLAUDE.md` "Results.json format" for the schema and write policy. This is a caching side effect only: it never changes what `enge report` prints or its exit code, and raw-input invocations (`-f/--file`, `-i/--input`) never write to the cache since they have no manifest run to key on.<br>
Use `--refresh` to repair a run's cached results. A task harvested before Testing Farm published its xunit is cached with no results at all, and once the run is complete no ordinary re-report can replace it; caches written by older enge versions are also missing metadata the current version records. `--refresh` recovers both in place, and without it `enge report` and `enge compare` each warn when a selected run needs it. A run is only repaired when every one of its tasks is available and finished in that invocation. Only a task recorded with no results at all (`ERROR` with no plans) can have its result replaced; a cancelled task, any recorded plan results, and any metadata already present are kept as they are, and the run's overall verdict is recomputed from the repaired tasks. `--refresh` needs a run to repair, so it is an error (exit code 2) with `-f/--file`, `-i/--input`, `--list` or `--compare`.<br>
The tool is able to parse and report for multiple variants of values as long as they are separated by a new-line (in the files) or a `-i/--input` argument (on the commandline). Raw request_ids, artifact URLs (Testing Farm result page URLs) or request URLs are allowed. When none of the values given with `-i/--input` or `-f/--file` contains a task ID, `enge report` exits with code 2 and names the flag(s), instead of exiting 0.
Use `--show-ids` to display only a list of UUIDs queried from the requested inputs, which is useful for extracting task IDs for further processing or scripting.<br>
In case you want to get the log files stored locally, use `--download`. Log files for pytest runs will be stored in `/var/tmp/enge/logs/{request_id}_log/`. In case there are multiple plans in one pipeline, the logs should get divided in their respective plan directories.

```
# Get results for the latest run (reads manifest store)
enge report

# Browse all runs in the manifest store
enge report --list

# Report a specific run by ID
enge report --run <run_id>

# Repair a run's cached results (recover tasks Testing Farm has since published)
enge report --run <run_id> --refresh

# Report from custom file on the test level
enge report --show-tests --file ~/my_jobs_file

# Pass requests' references to the commandline
enge report --input d60ee5ab-194f-442d-9e37-933be1daf2ce --input https://api.endpoint/requests/9f42645f-bcaa-4c73-87e2-6e1efef16635

# Shorten the displayed test and plan names
enge report --show-tests --input 9f42645f-bcaa-4c73-87e2-6e1efef16635 --short

# Display only UUIDs from the requested inputs
enge report --show-ids --file ~/my_jobs_file
```

**Date Filters (`--since` / `--until`):**

`--since` and `--until` filter manifests by `created_at` timestamp. Accepts absolute dates (`YYYY-MM-DD`) or relative aliases (`6h`, `3d`, `2w`, `1m`, `1y`). Combinable with structured filters (`--set`, `--tier`, `--arch`, `--tag`). Files provided via `-f` or `-i` are not filtered.

`created_at` is recorded in UTC, and manifest selection evaluates both bounds in UTC regardless of your machine's timezone. An absolute date means the UTC calendar day (`--since` from `00:00:00` UTC, `--until` through `23:59:59` UTC), while a relative alias counts back from the current instant — including `--until`, so `--until 6h` means exactly six hours ago, not the end of that day. That applies to `--list`, to any invocation carrying another manifest selector (`--run`, `--set`, `--tier`, `--arch`, `--tag`), and to a bare `--since`/`--until` such as the last example below: a date window on its own is an ordinary manifest selection, evaluated in UTC like any other, and a window matching no runs is an error (exit code 2). The `reportportal` subcommands' `--all`/`delete-stale` launch filters remain local-time.

```bash
# Report runs from the last week for a specific set
enge report --set base-8to9 --since 1w

# List runs within a date range
enge report --list --since 2026-01-01 --until 2026-06-30

# Report runs from the last 12 hours
enge report --since 12h
```

##### Compare

`enge compare` reads the local `results.json` caches written by `enge report` (see `CLAUDE.md` "Results.json format") and builds one unified comparison view across matching runs — it never re-parses xunit or calls Testing Farm. Selectors are the same manifest filters as `enge report` (`--run`, `--set`, `--tier`, `--arch`, `--tag`); `--set` is display-only provenance and never a comparison coordinate.

Every table has one column per matching execution (chronological) plus an always-present `Consolidated` column: within each (arch, distro, upgrade-path) coordinate any PASSED wins (the distro family comes from the source compose, so Alma and Rocky on the same release path are separate coordinates), otherwise the latest real (non-SKIPPED/CANCELED) result wins; across coordinates present in a row, the worst outcome wins (`ERROR` > `FAILED` > `PASSED`). A fail→pass rerun history for a single coordinate still consolidates to PASSED, but a PASS on one architecture no longer masks a failure on another.

Tier is always a hard partition (one table never spans two tiers). By default, architecture and upgrade path fold into columns within each tier's table:
- `--splitarch`: one table per `(tier, arch)` instead, columns per upgrade path.
- `--splitpath`: one table per `(tier, upgrade-path)` instead, columns per architecture.
- Both together: one table per `(tier, arch, upgrade-path)`.

`--show-tests` switches rows from plans (default) to individual tests. A selector matching zero comparable columns is a usage error (exit code 99) naming the missing run and the fix (`enge report --run <run_id>`) to generate its cache; a single matched run is sufficient on its own.

```
# Compare every regression-tagged run, one table per tier
enge compare --tag regression

# Detailed test-level view for one tier
enge compare --set smoke --tier tier0 --show-tests

# One table per (tier, arch) instead of folding arch into columns
enge compare --splitarch --tier tier1
```

`enge report --compare` is a **deprecated alias** for `enge compare` (one release only): it emits a WARNING and delegates, but — unlike a normal `enge report` invocation — does not gap-fill the results cache while delegating. `--unify` has been removed outright (it only existed to support the legacy comparison table, which this alias replaces).

##### Run

`enge run` is the supervised loop over `test`, `report` and `rerun`: it dispatches exactly like `enge test` (same dispatch and tagging flags), waits for the tasks, caches their results, reruns what failed, and repeats until nothing is left to rerun. It then prints one `enge compare --lineage` table for the whole loop, which is the only thing it writes to stdout; progress goes to stderr. The full contract is `docs/run-loop.md`.

- `--retry-count N` (default 2): rerun each failing test (or failing plan without test results) at most N times. A task that finished without xunit gets one extra rerun that does not count, and a second one in a row ends it. CANCELED and SKIPPED results are never rerun.
- `--timeout HOURS` (default 24): stop waiting for a generation after this long. Nothing is canceled. The loop renders what landed, says how to resume, and its exit code includes 4. The same happens when Testing Farm stops answering for a task (3 failed polls, 60 s apart) or a result can't be fetched or cached.
- `--resume ROOT_RUN_ID`: continue a stopped loop from its first run, under that loop's own `--retry-count` and `--timeout` unless you give them again. It harvests whatever finished meanwhile and keeps rerunning.
- `-o gitlab`: render the final table as markdown code blocks.

In CI, keep `--timeout` below the job's own timeout: a job killed by its runner is not interrupted cleanly, while the root run id and the resume command are printed to stderr at the start.

```
# Supervise a set: dispatch, rerun failures at most once each, one table at the end
enge run -S pre-release-smoke --retry-count 1

# Continue a loop that stopped (timeout, Ctrl-C, unreachable tasks)
enge run --resume <root_run_id>

# CI: markdown output, a generation timeout shorter than the job's
enge run -S pre-release-smoke --timeout 4 -o gitlab
```

##### Rerun
Rerun tasks which report as FAILED or ERROR.<br>
Only works for whole plans.<br>
Reads the same input as the report module — default is the latest manifest; use `--run <id>`, `--file`, or `--input` to select specific runs.<br>
Use `--error` or `--fail` if you want to further specify which type of non-zero result you want to re-run, default is both results. If the whole task reports state error, the original plan filtering will be used, otherwise each of the failing/erroring plans will be passed to the plan name field connected by a pipe `|`, meaning all qualified plans from a single original request will be sent as one request for a re-run.<br>
Use `--dry-run` to only display the qualified plans, don't actually send any payload to the Testing Farm.<br>
Use `--set-tag` to attach custom tags to the rerun manifest.

Rerun manifests carry `parent_run_id` linking to the original run, and inherit the parent's tags plus `"rerun"`. This happens for any selection that resolves to exactly one run — a lone `--run`, a `--set`/`--tier`/`--arch`/`--tag` filter (with or without `--since`/`--until`), a bare `--since`/`--until` date window, or the default no-selector rerun — while a selection matching two or more runs records no parent and inherits nothing. See the [Manifest Store and Run History](#manifest-store-and-run-history) section for details.

```
# Rerun from the latest run
enge rerun

# Rerun a specific run by manifest ID
enge rerun --run <run_id>

# Rerun from a file or direct UUID
enge rerun -f my_jobs_file
enge rerun -i 8f4e2e3e-beb4-4d3a-9b0a-68a2f428dd1b

# Rerun only failures (exclude errors)
enge rerun --run <run_id> --fail

# Rerun with custom tags
enge rerun --run <run_id> --set-tag rc-revalidation

```

##### Cancel
Cancel running or queued Testing Farm tasks.
Reads the same input as report and rerun — default is the latest manifest; use `--run <id>`, `--file`, or `--input` to select specific runs.
A bare `--since`/`--until` date window cancels every task of every local run inside it, so preview it with `--dry-run` first.
Use `--dry-run` to preview which tasks would be cancelled without sending DELETE requests.

```
# Cancel tasks from the latest run
enge cancel

# Cancel a specific run by manifest ID
enge cancel --run <run_id>

# Cancel from a file or direct UUID
enge cancel -f my_jobs_file
enge cancel -i 8f4e2e3e-beb4-4d3a-9b0a-68a2f428dd1b

# Preview what would be cancelled
enge cancel --run <run_id> --dry-run
```

##### Manifest Store and Run History

Each `enge test` or `enge rerun` invocation writes a JSON manifest to `~/.local/share/enge/runs/`. Manifests record structured per-request metadata (task ID, set, tier, architecture, plan, composes, artifacts URL) and are identified by a time-sortable ULID. A latest pointer at `~/.local/state/enge/latest` tracks the newest run.

> **MIGRATION NOTE**: The old `/tmp/enge_latest_jobs` file and `~/.enge/jobs_archive/` filename-tagged files are no longer written. External scripts that read these files must migrate to `enge report --list`/`--run` or read the manifest JSON directly. enge no longer reads them either.

**Browsing and filtering runs:**

```bash
# List all runs (table shows oldest first, newest at the bottom; json/gitlab output is newest-first)
enge report --list

# Filter by set, tier, architecture, or tag (repeatable, OR within a filter)
enge report --list --set base-8to9
enge report --list --set base-8to9 --set base-9to10
enge report --list --tier tier0 --arch x86_64
enge report --list --tag nightly --tag gating --since 3d

# Report a specific run by ID (copy from --list output)
enge report --run <run_id>

# Rerun from a specific run
enge rerun --run <run_id>
```

**Tagging (`--set-tag`):**
- Available in `test` and `rerun` commands
- Tags are stored in the manifest's `tags` array
- Can be used multiple times: `--set-tag tag1 --set-tag tag2`
- Query with `--tag` in report/rerun: `enge report --list --tag regression`

**`--auto-tag` (deprecated):**
Context (set name, architecture, tier) is now always recorded in the manifest. `--auto-tag` is a no-op and will be removed in a future release.

**Rerun lineage:**
Rerun manifests carry `parent_run_id` linking to the original run, replacing the old `.rerun` filename suffix. Whenever the rerun's selection resolves to exactly one run, that run becomes the parent and the child inherits its tags, its per-request `set`/`tier`/`target_compose`, and (for a single-set parent) its `context`; a selection matching two or more runs has no parent and inherits none of these.

**Migrated manifests:**
Manifests with `origin="migrated"`, written by the removed `enge migrate-archive` subcommand, are still read like any other. There is no longer a way to convert `~/.enge/jobs_archive/` files, which enge ignores.

**Manifest store locations (XDG-compliant, config-overridable):**
- Manifests: `~/.local/share/enge/runs/<run_id>.json`
- Latest pointer: `~/.local/state/enge/latest`
- Logs: `~/.local/state/enge/logs/`
- Results (schema defined; not yet written by any subcommand): `~/.local/share/enge/results/<run_id>.json`, xunit colocated at `~/.local/share/enge/results/<run_id>.xml`

**Examples:**
```bash
# Test with custom tags
enge test --copr lp:pr123 --source 9.7 --tier tier0 --set-tag regression --set-tag pr123

# Browse and pick
enge report --list --tag regression
enge report --run 01J5KXYZ...

# Filter by structured fields
enge report --list --set pre-release-smoke --tier tier0 --since 1w
```

### Troubleshooting configuration and validation

**Empty string and None are treated as unset.** If your `enge.toml` sets a key
to `''` (empty string) or `null`, enge inherits the default from
`enge_default_config.toml` for that key.  A warning is logged so you know
the override was ignored.  Validators only fire when *no layer* provides a
non-empty value.

enge uses a single `ExitCode` enum (`utils/globals.py`). The universal floor applies to every subcommand:

| Code | Meaning |
|------|---------|
| 0    | Success |
| 1    | Unhandled exception |
| 99   | Configuration error (bad/missing config, invalid endpoint URL) |
| 130  | Interrupted (Ctrl-C) |

`enge report`, `enge compare` and `enge run` additionally return result-grading codes, since they are the only commands that grade multi-plan result sets:

| Code | Meaning |
|------|---------|
| 2    | Ran; at least one test FAILED (no errors) |
| 3    | Ran; at least one ERROR was hit |
| 4    | Ran; at least one request had no results (missing/expired) or could not be fetched or graded (Testing Farm unreachable, a 404 for that task, a task's result file failing to download on a server error or timeout — HTTP 5xx, 408, 429, a read timeout; a missing (404) or refused (other 4xx) result file stays an ERROR, 3), or (compare only) a CANCELED task |

When a report run mixes these, the most severe wins: **3 > 2 > 4 > 0** (error-dominates — missing results are rerun candidates and must not mask a real error). `enge test` and `enge rerun` also use code 2 for partial dispatch failure (some requests submitted, some failed), and `enge report` uses it for `--refresh` on an invocation with no run to repair, and for `-i/--input` or `-f/--file` input holding no parseable task ID. `enge compare` always returns 0: it is a comparison/reporting view, not a grading command, so table content (including FAILED/ERROR rows) never changes its exit code. Code 99 still applies if the invocation itself can't be serviced (see below).

`enge run` grades the final state of every test and plan with the same precedence (**3 > 2 > 4 > 0**): its last result ERROR (or no xunit twice in a row) is 3, FAILED is 2, CANCELED or no result is 4, PASSED or SKIPPED is 0. Tasks it stopped waiting for (timed out, unreachable, or left without a cached result) also count as 4. It exits 1 when nothing was dispatched, and 3 when no generation-0 task produced xunit.

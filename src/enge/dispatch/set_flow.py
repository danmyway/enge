import logging
from dataclasses import dataclass
from types import SimpleNamespace
from typing import List, Dict, Any, Optional

from enge.utils.source_target_parser import (
    generate_upgrade_path_alias,
    generate_detailed_upgrade_path_alias,
    parse_architectures,
    generate_tier_plan_filter,
    generate_environment_variables,
    parse_environment_variables,
    merge_set_environment_variables,
    merge_tmt_context,
    format_cloud_image_compose_name,
    apply_centos_context_overrides,
    generate_tmt_context,
    is_rhui_compose_name,
    parse_target_compose_from_url,
    parse_tmt_context,
)
from enge.utils.globals import (
    VERBOSE,
    TMT_PLUGIN_REPORT_REPORTPORTAL_PREFIX,
    RP_COMPATIBLE_EVENT,
)
from enge.utils.errors import ArtifactResolutionError, SubmissionError
from enge.utils.manifest import split_test_filter
from enge.dispatch.tf_send_request import SubmitTest
from enge.dispatch.artifacts import ArtifactResolver
from enge.utils.reportportal_helper import create_launch as rp_create_launch


LOGGER = logging.getLogger(__name__)


@dataclass
class RequestSpec:
    set_name: Optional[str]
    tier: Optional[str]
    plan: Optional[str]
    arch: str
    source_spec: Dict[str, Any]
    target_spec: Dict[str, Any]
    upgrade_path: str
    effective_values: Dict[str, Any]
    upgrade_path_detailed: Optional[str] = None


def expand_set_requests(ctx) -> List[RequestSpec]:
    """Build list of RequestSpec from --set configuration."""
    specs: List[RequestSpec] = []
    for test_set in getattr(ctx, "individual_test_sets", []) or []:
        set_name = test_set["name"]
        effective_values = test_set["effective_values"]

        # Use cached source/target specs from opt_manager initialization
        source_spec = test_set.get("source_spec")
        target_spec = test_set.get("target_spec")
        if not source_spec or not target_spec:
            LOGGER.error(f"No parsed source/target for test set '{set_name}'")
            continue
        upgrade_path = generate_upgrade_path_alias(source_spec, target_spec)
        detailed_upgrade_path = generate_detailed_upgrade_path_alias(
            source_spec, target_spec
        )

        # Architectures
        arch_input = effective_values.get("architectures")
        if not arch_input:
            LOGGER.error(f"No architectures specified for test set '{set_name}'")
            continue
        try:
            architectures = parse_architectures(arch_input)
        except ValueError as e:
            LOGGER.error(f"Invalid architectures for set '{set_name}': {e}")
            continue

        # Tiers and plans. An empty tier list is an untiered set (tiers = []):
        # one pass with tier None, so no tier plan filter or tier context.
        set_tiers = effective_values.get("tiers", [])
        if not set_tiers:
            LOGGER.log(
                VERBOSE,
                f"Test set '{set_name}' is untiered (tiers = []); "
                "no tier plan filter is applied",
            )
        all_specific_plans = effective_values.get("plans", [])

        for tier in set_tiers or [None]:
            for arch in architectures:
                if all_specific_plans:
                    for plan in all_specific_plans:
                        specs.append(
                            RequestSpec(
                                set_name=set_name,
                                tier=tier,
                                plan=plan,
                                arch=arch,
                                source_spec=source_spec,
                                target_spec=target_spec,
                                upgrade_path=upgrade_path,
                                upgrade_path_detailed=detailed_upgrade_path,
                                effective_values=effective_values,
                            )
                        )
                else:
                    specs.append(
                        RequestSpec(
                            set_name=set_name,
                            tier=tier,
                            plan=None,
                            arch=arch,
                            source_spec=source_spec,
                            target_spec=target_spec,
                            upgrade_path=upgrade_path,
                            upgrade_path_detailed=detailed_upgrade_path,
                            effective_values=effective_values,
                        )
                    )

    return specs


_FAMILY_LABEL = {"copr": "COPR", "brew": "Brew"}


def warn_on_reference_inheritance(ctx, scheduled_sets=None) -> None:
    """Log the build-reference WARNINGs, once per invocation (Q-ART-4/6/7).

    ``scheduled_sets`` names the sets ``expand_set_requests`` actually
    scheduled; W1/W2 consider only those (XR-l81-1), so a set skipped for a
    missing source, target or architecture is never named. Whether the
    run is set dispatch at all still follows ``ctx.individual_test_sets``.

    Set dispatch, per family:
    - run-level ``[<family>_api].build_references`` non-empty: it is ignored
      for sets (Q-ART-6);
    - the family given on the CLI while any scheduled set (with its preset)
      defines build references in any family: every set inherits it (W1);
    - the family given on the CLI while scheduled sets define references in
      that same family: name those sets (W2).
    Non-set dispatch: W2 only, when the CLI family replaces non-empty
    run-level references.  Never an error.
    """
    selected = getattr(ctx, "individual_test_sets", None) or []
    sets = [
        s for s in selected if scheduled_sets is None or s.get("name") in scheduled_sets
    ]

    def set_refs(test_set, family):
        api = test_set["effective_values"].get(f"{family}_api") or {}
        return _build_reference_list(api.get("build_references"))

    for family in ("copr", "brew"):
        label = _FAMILY_LABEL[family]
        on_cli = bool(getattr(ctx.cli_args, family, None))
        run_api = getattr(ctx, f"{family}_api", None) or {}
        run_refs = _build_reference_list(run_api.get("build_references"))
        if not selected:
            if on_cli and run_refs:
                LOGGER.warning(
                    "--%s replaces [%s_api].build_references", family, family
                )
            continue
        if run_refs:
            LOGGER.warning(
                "[%s_api].build_references is ignored for set dispatch; define "
                "references in the set or its preset, or pass --%s",
                family,
                family,
            )
        if not on_cli:
            continue
        if any(set_refs(s, f) for s in sets for f in _FAMILY_LABEL):
            LOGGER.warning(
                "All scheduled sets will inherit command-line defined %s builds "
                "(--%s), in-set definitions might be overwritten and scheduled "
                "runs might be polluted",
                label,
                family,
            )
        replaced = [s["name"] for s in sets if set_refs(s, family)]
        if replaced:
            LOGGER.warning(
                "--%s replaces %s references defined in set(s): %s",
                family,
                label,
                ", ".join(replaced),
            )


def _log_request(spec, idx, total):
    """Log the request header."""
    label_parts = [f"[{idx}/{total}]"]
    if spec.set_name:
        label_parts.append(spec.set_name)
    if spec.tier:
        label_parts.append(spec.tier)
    if spec.plan:
        label_parts.append(spec.plan)
    label_parts.append(spec.arch)
    LOGGER.info(" ".join(label_parts), extra={"style": "bold"})


def _build_rp_context(spec, per_set_event):
    """Build ReportPortal request context dict, or None if no event."""
    if not per_set_event:
        return None
    return {
        "event": per_set_event,
        "set_name": spec.set_name,
        "tier": spec.tier,
        "architecture": spec.arch,
        "source_release": f"{spec.source_spec['major']}.{spec.source_spec['minor']}",
        "target_release": f"{spec.target_spec['major']}.{spec.target_spec['minor']}",
        "source_compose": spec.source_spec.get("compose_name"),
        "target_compose": spec.target_spec.get("compose_name"),
    }


def _configure_submit_test(spec, ctx):
    """Create and configure a SubmitTest instance."""
    submit_test = SubmitTest(ctx)
    submit_test.api_key = ctx.testing_farm.get("api_key")
    submit_test.tests_git_url = (
        getattr(ctx.cli_args, "git_url", None)
        or spec.effective_values.get("git_url")
        or ctx.tests.get("git_url")
        or ctx.project.get("repo_url")
    )
    submit_test.tests_git_ref = (
        getattr(ctx.cli_args, "git_ref", None)
        or spec.effective_values.get("git_ref")
        or ctx.tests.get("git_ref")
    )
    submit_test.testfilter = getattr(
        ctx.cli_args, "testfilter", None
    ) or spec.effective_values.get("test_filter")
    submit_test.test_name = getattr(ctx.cli_args, "test", None)
    submit_test.plan = spec.plan.rstrip("/") if spec.plan else None
    submit_test.business_unit_tag = ctx.testing_farm.get("cloud_resources_tag")
    submit_test.parallel_limit = (
        spec.effective_values.get("parallel_limit")
        or getattr(ctx, "parallel_limit", None)
        or ctx.tests.get("parallel_limit")
    )

    if is_rhui_compose_name(spec.source_spec.get("compose_name", "")):
        submit_test.skip_guest_setup = True
        LOGGER.info("RHUI source detected — setting skip_guest_setup=true")

    return submit_test


def _build_plan_filter(spec, ctx):
    """Build the plan filter string, or a failure dict on ValueError."""
    try:
        additional_filters = []
        only_rhsm_mock_cdn = getattr(ctx.cli_args, "only_rhsm_mock_cdn", False)
        no_rhsm = getattr(ctx.cli_args, "no_rhsm", False)
        only_rhsm_stage_cdn = getattr(ctx.cli_args, "only_rhsm_stage_cdn", False)
        if only_rhsm_mock_cdn:
            additional_filters.append("tag:rhsm")
            LOGGER.info("Scheduling only 'rhsm' tagged test for execution")
        elif only_rhsm_stage_cdn:
            additional_filters.append("tag:rhsm_stage")
            LOGGER.info("Scheduling only 'rhsm_stage' tagged test for execution")
        elif no_rhsm:
            additional_filters.append("tag:-rhsm")
            additional_filters.append("tag:-rhsm_stage")
            LOGGER.info("Excluding RHSM-tagged tests from execution")

        tier_plan_filter = None
        base_plan_filter = None
        if spec.tier:
            tier_config = ctx.tests.get("tier", {})
            tier_plan_filter = generate_tier_plan_filter(
                [spec.tier],
                tier_config,
                spec.upgrade_path,
                additional_filters if additional_filters else None,
            )
            LOGGER.log(
                VERBOSE,
                f"Generated plan filter for tier '{spec.tier}': {tier_plan_filter}",
            )
        else:
            base_plan_filter = generate_tier_plan_filter(
                [],
                None,
                spec.upgrade_path,
                additional_filters if additional_filters else None,
            )
            LOGGER.log(
                VERBOSE, f"Generated base non-tier plan filter: {base_plan_filter}"
            )
        cli_planfilter = getattr(ctx.cli_args, "planfilter", None)
        set_planfilter = spec.effective_values.get("plan_filter")
        planfilter = (
            cli_planfilter or set_planfilter or tier_plan_filter or base_plan_filter
        )
        if spec.plan:
            LOGGER.log(VERBOSE, f"Using specific plan: {spec.plan}")
        return planfilter
    except ValueError as e:
        LOGGER.error(f"Failed to generate plan filter for tier '{spec.tier}': {e}")
        return {
            "status": "failed",
            "set_name": spec.set_name,
            "tier": spec.tier,
            "arch": spec.arch,
            "error": str(e),
        }


def _build_tmt_context_and_env(spec, per_set_event, ctx, req_ctx):
    """Build TMT context dict and merged environment variables."""
    tmt_context = generate_tmt_context(
        spec.source_spec,
        spec.target_spec,
        event=per_set_event,
        tier=spec.tier,
    )

    merged_env_vars = merge_set_environment_variables(req_ctx)

    tmt_context = apply_centos_context_overrides(
        tmt_context, spec.source_spec, spec.target_spec, merged_env_vars
    )
    if "TARGET_COMPOSE_URL" in merged_env_vars:
        target_compose = parse_target_compose_from_url(
            merged_env_vars["TARGET_COMPOSE_URL"]
        )
        if target_compose:
            tmt_context["target_compose"] = target_compose

    set_context = spec.effective_values.get("context", {}) or {}
    if per_set_event:
        tmt_context = merge_tmt_context(tmt_context, {"event": per_set_event})
    if set_context:
        tmt_context = merge_tmt_context(tmt_context, set_context)

    try:
        cli_context_args = getattr(ctx.cli_args, "context", None)
        cli_context = parse_tmt_context(cli_context_args)
        if cli_context:
            tmt_context = merge_tmt_context(tmt_context, cli_context)
    except ValueError as e:
        LOGGER.error(f"Failed to parse --context: {e}")

    only_rhsm_stage_cdn = getattr(ctx.cli_args, "only_rhsm_stage_cdn", False)
    if only_rhsm_stage_cdn:
        merged_env_vars["RHSM_MODE"] = "stage"
        tmt_context["product_phase"] = "rc"
        LOGGER.debug("Applied RHSM stage settings: RHSM_MODE=stage, product_phase=rc")

    return tmt_context, merged_env_vars


def _build_reference_list(value) -> List[Any]:
    """Normalize a ``build_references`` value; absent or empty gives []."""
    if not value:
        return []
    return list(value) if isinstance(value, list) else [value]


def _run_level_api(api: Dict[str, Any], spec) -> Dict[str, Any]:
    """The run-level api dict a spec may inherit from.

    A set's references come only from the set (with its preset) and the
    CLI (Q-ART-3/Q-ART-6), so for a set spec the run-level
    ``build_references`` key is dropped; every other key (package,
    endpoints, repository) still inherits.  Non-set specs keep the whole
    dict.
    """
    if spec.set_name is None:
        return dict(api)
    return {k: v for k, v in api.items() if k != "build_references"}


def _resolve_spec_artifact_refs(spec, ctx):
    """Derive per-spec artifact references for one request.

    Each artifact family (copr, brew) is resolved independently — a CLI
    override in one family must not suppress set-level resolution in the
    other.  Within a family, the effective api dict is a per-key merge of
    the run-level ctx dict (base) with the set-level dict layered over it;
    set-level keys win per-key, empty-string values are dropped (inherit
    the run-level value).

    References: the CLI family wins and applies to every scheduled set.
    Otherwise a set spec uses only its own (preset-resolved)
    ``build_references`` and never the run-level ones or another set's
    (Q-ART-3, Q-ART-6); a set with none sends none for that family.  A
    non-set spec falls back to the run-level references.
    """
    cli_copr = getattr(ctx.cli_args, "copr", None)
    cli_brew = getattr(ctx.cli_args, "brew", None)
    is_set = spec.set_name is not None

    set_copr_api = spec.effective_values.get("copr_api", {})
    set_brew_api = spec.effective_values.get("brew_api", {})

    if cli_copr:
        copr_refs = ctx.copr_references
        copr_api = ctx.copr_api
    else:
        copr_api = {
            **_run_level_api(ctx.copr_api, spec),
            **{k: v for k, v in set_copr_api.items() if v != ""},
        }
        merged_copr_refs = copr_api.get("build_references")
        if merged_copr_refs:
            copr_refs = (
                list(merged_copr_refs)
                if isinstance(merged_copr_refs, list)
                else [merged_copr_refs]
            )
        elif is_set:
            copr_refs = []
        else:
            copr_refs = ctx.copr_references

    if cli_brew:
        brew_refs = ctx.brew_references
        brew_api = ctx.brew_api
    else:
        brew_api = {
            **_run_level_api(ctx.brew_api, spec),
            **{k: v for k, v in set_brew_api.items() if v != ""},
        }
        merged_brew_refs = brew_api.get("build_references")
        if merged_brew_refs:
            brew_refs = (
                list(merged_brew_refs)
                if isinstance(merged_brew_refs, list)
                else [merged_brew_refs]
            )
        elif is_set:
            brew_refs = []
        else:
            brew_refs = ctx.brew_references

    return {
        "copr_references": copr_refs,
        "copr_reference": copr_refs[0] if copr_refs else None,
        "copr_api": copr_api,
        "brew_references": brew_refs,
        "brew_reference": brew_refs[0] if brew_refs else None,
        "brew_api": brew_api,
    }


def _resolve_artifacts(spec, submit_test, tmt_context, ctx, artifact_resolver):
    """Resolve build artifacts; returns a failure dict or None on success."""
    artifact_refs = _resolve_spec_artifact_refs(spec, ctx)
    spec_ctx = SimpleNamespace(
        cli_args=ctx.cli_args,
        copr_reference=artifact_refs["copr_reference"],
        copr_references=artifact_refs["copr_references"],
        copr_api=artifact_refs["copr_api"],
        brew_reference=artifact_refs["brew_reference"],
        brew_references=artifact_refs["brew_references"],
        brew_api=artifact_refs["brew_api"],
        project=ctx.project,
        tmt_context=tmt_context,
        source_spec=spec.source_spec,
    )
    resolver = artifact_resolver or ArtifactResolver()
    try:
        info = resolver.resolve_builds(spec.source_spec["compose_name"], ctx=spec_ctx)
    except ArtifactResolutionError as e:
        # One request's references are unusable; the rest of the run goes on.
        return {
            "status": "failed",
            "set_name": spec.set_name,
            "tier": spec.tier,
            "arch": spec.arch,
            "error": str(e),
        }
    if not info:
        LOGGER.warning(
            f"No artifact information found for {spec.set_name}"
            f" tier: {spec.tier} arch: {spec.arch}"
        )
        return {
            "status": "failed",
            "set_name": spec.set_name,
            "tier": spec.tier,
            "arch": spec.arch,
            "error": "no artifact information found",
        }
    first_build = info[0]
    if spec.source_spec.get("is_cloud_image_source", False):
        submit_test.compose = format_cloud_image_compose_name(
            spec.source_spec, spec.arch
        )
    elif spec.source_spec.get("is_centos_stream", False):
        submit_test.compose = spec.source_spec["compose_name"]
    else:
        submit_test.compose = first_build["compose"]
    submit_test.tmt_distro = first_build["distro"]
    submit_test.artifacts.clear()
    for build in info:
        if build.get("build_id") is not None:
            submit_test.add_artifact(
                artifact_id=str(build["build_id"]),
                artifact_type=build["type"],
                packages=build["packages"],
                nvr=build.get("nvr"),
            )
    return None


def _create_launch(spec, submit_test, rp_context, merged_env_vars, ctx, run_id=None):
    """Create RP launch if applicable; returns the launch UUID, a failure dict, or None."""
    per_set_event = rp_context["event"] if rp_context else None
    if not (rp_context and per_set_event in RP_COMPATIBLE_EVENT):
        return None
    is_dryrun = getattr(ctx.cli_args, "dryrun", False)
    try:
        complete_tmt_context = submit_test.get_complete_tmt_context()
        complete_tmt_context.update(submit_test.set_tmt_context or {})
        if spec.arch:
            complete_tmt_context["arch"] = spec.arch

        launch_uuid = rp_create_launch(
            ctx=ctx,
            context=rp_context,
            tmt_context=complete_tmt_context,
            dryrun=is_dryrun,
            run_id=None if is_dryrun else run_id,
        )
        if launch_uuid or is_dryrun:
            if is_dryrun:
                placeholder_uuid = "00000000-0000-0000-0000-000000000000"
                complete_tmt_context["uniq_id"] = placeholder_uuid
            else:
                complete_tmt_context["uniq_id"] = launch_uuid

            launch_uuid_effective = launch_uuid or placeholder_uuid
            submit_test.set_launch_uuid(launch_uuid_effective)

            rp_env = {
                k: v
                for (k, v) in merged_env_vars.items()
                if not (
                    k.startswith(TMT_PLUGIN_REPORT_REPORTPORTAL_PREFIX)
                    and (k.endswith("LAUNCH") or k.endswith("LAUNCH_DESCRIPTION"))
                )
            }
            upload_key = f"{TMT_PLUGIN_REPORT_REPORTPORTAL_PREFIX}UPLOAD_TO_LAUNCH"
            rp_env[upload_key] = launch_uuid_effective

            pool = spec.effective_values.get("pool")
            submit_test.set_specific_data(
                [spec.arch], rp_env, complete_tmt_context, pool=pool
            )
            return launch_uuid
    except Exception as e:
        LOGGER.error(f"Failed to create ReportPortal launch: {e}")
        return {
            "status": "failed",
            "set_name": spec.set_name,
            "tier": spec.tier,
            "arch": spec.arch,
            "error": str(e),
        }
    return None


def _build_request_context(spec, per_set_event, ctx):
    """Construct the RequestContext for one dispatch request."""
    copr_artifact = getattr(ctx.cli_args, "copr", None)
    brew_artifact = getattr(ctx.cli_args, "brew", None)
    # Same references `_resolve_artifacts` sends (XR-artifacts-2).
    artifact_refs = _resolve_spec_artifact_refs(spec, ctx)
    auto_env_vars = generate_environment_variables(
        spec.source_spec,
        spec.target_spec,
        has_copr=bool(copr_artifact or artifact_refs["copr_references"]),
        has_brew=bool(brew_artifact or artifact_refs["brew_references"]),
    )
    cli_env_args = getattr(ctx.cli_args, "environment", None)
    cli_env_vars = parse_environment_variables(cli_env_args)
    set_env_vars = spec.effective_values.get("environment", {})
    from enge.dispatch.context import RequestContext

    return RequestContext(
        spec=spec,
        config=ctx.config,
        cli_args=ctx.cli_args,
        api_key=ctx.testing_farm.get("api_key"),
        event=per_set_event,
        auto_env_vars=auto_env_vars,
        set_env_vars=set_env_vars,
        cli_env_vars=cli_env_vars,
        set_reportportal_config=spec.effective_values.get("reportportal", {}),
    )


def _send_and_collect(
    submit_test,
    ctx,
    spec,
    manifest_writer=None,
    launch_uuid=None,
    source=None,
    target=None,
    event=None,
):
    """Send the TF request and assemble the result dict."""
    output_format = getattr(ctx.cli_args, "output_format", "terminal")
    submit_test.compact_output = output_format != "json"
    submit_test.silent_output = output_format == "json"
    req_header, req_payload = submit_test.build_payload()
    try:
        submit_test.send_request(req_payload, req_header)
    except SubmissionError as e:
        # send_request already logged it at ERROR; no second record here.
        return {
            "status": "failed",
            "set_name": spec.set_name,
            "tier": spec.tier,
            "arch": spec.arch,
            "error": str(e),
        }

    task_id = None
    if submit_test.log_artifact_url:
        task_id = submit_test.log_artifact_url.rsplit("/", 1)[-1]

    if task_id and manifest_writer and not getattr(ctx.cli_args, "dryrun", False):
        from pathlib import Path

        manifest_writer.add_request(
            task_id,
            set_name=spec.set_name,
            tier=spec.tier,
            arch=spec.arch,
            plan=spec.plan,
            source_compose=submit_test.compose,
            target_compose=submit_test.target_compose,
            artifacts_url=submit_test.log_artifact_url,
            launch_uuid=launch_uuid,
            source=source,
            target=target,
            git_ref=submit_test.tests_git_ref,
            event=event,
            build_ids=[a["id"] for a in submit_test.artifacts],
            build_artifacts=[
                {"id": a["id"], "type": a["type"]} for a in submit_test.artifacts
            ],
            tests=split_test_filter(submit_test.test_name),
        )
        manifest_writer.flush(Path(ctx.manifest_runs_dir), Path(ctx.manifest_latest))

    result = {
        "status": "submitted",
        "summary": submit_test.dispatch_summary,
        "set_name": spec.set_name,
        "tier": spec.tier,
        "plan": spec.plan,
        "arch": spec.arch,
        "compose": submit_test.compose,
        "artifacts": [
            {
                "type": a.get("type"),
                "id": a.get("id"),
                "nvr": a.get("nvr"),
                "packages": a.get("packages", []),
            }
            for a in submit_test.artifacts
        ],
        "results_url": submit_test.log_artifact_url,
        "task_id": task_id,
    }
    if getattr(submit_test, "dryrun_payload", None) is not None:
        result["payload"] = submit_test.dryrun_payload
    return result


def process_request_spec(
    idx: int,
    total_expected_requests: int,
    spec: RequestSpec,
    artifact_resolver: Optional[ArtifactResolver] = None,
    *,
    ctx,
    manifest_writer=None,
) -> Optional[Dict[str, Any]]:
    """Prepare SubmitTest, optionally create RP launch, and send the request."""
    per_set_event = spec.effective_values.get("event") or getattr(
        ctx.cli_args, "event", None
    )

    _log_request(spec, idx, total_expected_requests)

    submit_test = _configure_submit_test(spec, ctx)

    plan_filter_result = _build_plan_filter(spec, ctx)
    if isinstance(plan_filter_result, dict):
        return plan_filter_result
    submit_test.planfilter = plan_filter_result

    req_ctx = _build_request_context(spec, per_set_event, ctx)
    tmt_context, merged_env_vars = _build_tmt_context_and_env(
        spec, per_set_event, ctx, req_ctx
    )

    pool = spec.effective_values.get("pool")
    submit_test.set_specific_data([spec.arch], merged_env_vars, tmt_context, pool=pool)

    failure = _resolve_artifacts(spec, submit_test, tmt_context, ctx, artifact_resolver)
    if failure:
        return failure

    rp_context = _build_rp_context(spec, per_set_event)
    run_id = manifest_writer.run_id if manifest_writer else None
    launch_result = _create_launch(
        spec, submit_test, rp_context, merged_env_vars, ctx, run_id=run_id
    )
    if isinstance(launch_result, dict):
        return launch_result

    return _send_and_collect(
        submit_test,
        ctx,
        spec,
        manifest_writer=manifest_writer,
        launch_uuid=launch_result,
        source=req_ctx.auto_env_vars.get("SOURCE_RELEASE"),
        target=req_ctx.auto_env_vars.get("TARGET_RELEASE"),
        event=per_set_event,
    )

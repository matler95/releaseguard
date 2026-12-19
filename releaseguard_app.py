import csv
import io
import json
import time
from datetime import datetime, timezone

import streamlit as st

st.set_page_config(
    page_title="ReleaseGuard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------
# ReleaseGuard — single-page Streamlit MVP
# Mock data only. Replace the functions in the "Integration points"
# section with Git, production DB, dbt and Databricks integrations.
# ---------------------------------------------------------------------

FILES = [
    {"path": "models/staging/stg_orders.sql", "type": "SQL", "change": "Modified", "added": 18, "removed": 4},
    {"path": "models/staging/stg_customers.sql", "type": "SQL", "change": "Added", "added": 42, "removed": 0},
    {"path": "models/marts/fct_sales.sql", "type": "SQL", "change": "Modified", "added": 26, "removed": 8},
    {"path": "models/marts/dim_customer.sql", "type": "SQL", "change": "Modified", "added": 11, "removed": 3},
    {"path": "models/schema.yml", "type": "YAML", "change": "Modified", "added": 15, "removed": 2},
    {"path": "dbt_project.yml", "type": "YAML", "change": "Modified", "added": 3, "removed": 1},
    {"path": "jobs/daily_sales.yml", "type": "YAML", "change": "Added", "added": 28, "removed": 0},
    {"path": "scripts/reconcile_sales.py", "type": "PY", "change": "Modified", "added": 31, "removed": 6},
]

DEFAULT_JOBS = [
    {"name": "01 · Load staging", "description": "Load source data into staging tables", "depends": "—"},
    {"name": "02 · Transform core", "description": "Build core models and dimensions", "depends": "Load staging"},
    {"name": "03 · Build sales marts", "description": "Build sales facts and aggregates", "depends": "Transform core"},
    {"name": "04 · Reconciliation", "description": "Run sales reconciliation checks", "depends": "Build sales marts"},
]

def init_state():
    defaults = {
        "release_id": "105",
        "prod_release_id": "104",
        "files": FILES,
        "jobs": DEFAULT_JOBS.copy(),
        "test_results": None,
        "job_results": {},
        "run_started": None,
        "last_report": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def run_automated_checks():
    """Mock checks. Replace with real validators; never call dbt run here."""
    results = []
    release = st.session_state.release_id.strip()
    prod = st.session_state.prod_release_id.strip()

    try:
        release_num, prod_num = int(release), int(prod)
        passed = release_num > prod_num
        results.append({
            "group": "Release control",
            "name": "Release ID is greater than production",
            "status": "PASSED" if passed else "FAILED",
            "detail": f"Deployment release_id = {release_num}; production release_id = {prod_num}.",
            "blocking": not passed,
        })
    except ValueError:
        results.append({
            "group": "Release control",
            "name": "Release ID is a valid integer",
            "status": "FAILED",
            "detail": "Release ID and production value must both be valid integers.",
            "blocking": True,
        })

    # Illustrative static checks. These are mock results, not real dbt parsing.
    results.extend([
        {"group": "Project & YAML", "name": "YAML syntax", "status": "PASSED",
         "detail": "7 YAML files checked in the sample release.", "blocking": False},
        {"group": "Project & YAML", "name": "dbt project configuration", "status": "PASSED",
         "detail": "Project configuration and model paths look consistent.", "blocking": False},
        {"group": "dbt", "name": "Model and source references", "status": "PASSED",
         "detail": "All sample ref() and source() references resolve.", "blocking": False},
        {"group": "dbt", "name": "SQL compilation", "status": "WARNING",
         "detail": "Mock warning: compilation should be confirmed against the target dbt profile.", "blocking": False},
        {"group": "dbt", "name": "Dependency consistency", "status": "PASSED",
         "detail": "No missing or circular dependencies detected in the sample graph.", "blocking": False},
        {"group": "Repository", "name": "Changed-file inventory", "status": "PASSED",
         "detail": f"{len(st.session_state.files)} changed files detected.", "blocking": False},
    ])
    st.session_state.test_results = results
    st.session_state.last_report = datetime.now().astimezone().isoformat(timespec="seconds")

def move_job(index, delta):
    jobs = st.session_state.jobs
    target = index + delta
    if 0 <= target < len(jobs):
        jobs[index], jobs[target] = jobs[target], jobs[index]

def validate_job_order():
    # Demo dependency rule: each job depends on the preceding job.
    jobs = st.session_state.jobs
    expected = [job["name"] for job in DEFAULT_JOBS]
    actual = [job["name"] for job in jobs]
    if actual == expected:
        return True, "The proposed order satisfies all sample dependencies."
    return False, "Dependency issue: keep each prerequisite before the job that depends on it. The sample sequence is shown in the default order."

def run_jobs_sequentially():
    valid, message = validate_job_order()
    if not valid:
        st.session_state.job_results = {"_error": message}
        return
    results = {}
    for i, job in enumerate(st.session_state.jobs):
        results[job["name"]] = {"status": "SUCCEEDED", "duration": "0.8s", "detail": "Mock execution completed."}
        st.session_state.job_results = results.copy()
    st.session_state.last_report = datetime.now().astimezone().isoformat(timespec="seconds")

def all_checks_passed():
    if not st.session_state.test_results:
        return False
    return not any(r["status"] == "FAILED" and r["blocking"] for r in st.session_state.test_results)

def status_pill(status):
    colors = {
        "PASSED": ("#DCFCE7", "#166534"),
        "SUCCEEDED": ("#DCFCE7", "#166534"),
        "FAILED": ("#FEE2E2", "#991B1B"),
        "WARNING": ("#FEF3C7", "#92400E"),
        "PENDING": ("#F1F5F9", "#475569"),
        "RUNNING": ("#DBEAFE", "#1D4ED8"),
        "SKIPPED": ("#F1F5F9", "#64748B"),
    }
    bg, fg = colors.get(status, ("#F1F5F9", "#475569"))
    st.markdown(
        f'<span style="display:inline-block;padding:3px 9px;border-radius:999px;'
        f'background:{bg};color:{fg};font-size:11px;font-weight:700;letter-spacing:.02em">{status}</span>',
        unsafe_allow_html=True,
    )

init_state()

# Styling
st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1440px;}
h1 {letter-spacing: -0.035em;}
.small-muted {color: #64748b; font-size: .88rem;}
.metric-card {background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 16px;}
.section-note {color:#64748b;font-size:0.88rem;margin-top:-8px;}
div[data-testid="stMetric"] {background:#fff;border:1px solid #e2e8f0;padding:12px 14px;border-radius:12px;}
div.stButton > button {border-radius:8px;}
</style>
""", unsafe_allow_html=True)

# Header
left, right = st.columns([3, 1])
with left:
    st.markdown("# 🛡️ ReleaseGuard")
    st.caption("Pre-deployment validation · Data engineering release")
with right:
    st.markdown("<div style='text-align:right;padding-top:12px;color:#64748b;font-size:13px'>ENVIRONMENT<br><b style='color:#0f172a'>PRE-PRODUCTION</b></div>", unsafe_allow_html=True)

# Release context strip
ctx1, ctx2, ctx3, ctx4 = st.columns([1.2, 1.5, 1.5, 1.3])
with ctx1:
    st.text_input("Release ID", key="release_id")
with ctx2:
    st.text_input("Production release ID", key="prod_release_id")
with ctx3:
    st.text_input("Deployment branch", value="deployment", key="branch_name")
with ctx4:
    st.text_input("Commit", value="a81f2c9", key="commit_sha")

st.divider()

tabs = st.tabs(["Overview & tests", "Changed files", "Job execution", "Report"])

# TAB 1 — Overview and automated checks
with tabs[0]:
    st.subheader("Release readiness")
    results = st.session_state.test_results or []
    passed = sum(r["status"] == "PASSED" for r in results)
    warnings = sum(r["status"] == "WARNING" for r in results)
    failed = sum(r["status"] == "FAILED" for r in results)
    total = len(results)

    readiness = "NOT CHECKED" if not results else ("BLOCKED" if failed else ("READY WITH WARNINGS" if warnings else "CHECKS PASSED"))
    readiness_color = "#64748b" if not results else ("#b91c1c" if failed else ("#a16207" if warnings else "#15803d"))

    st.markdown(
        f'<div style="border:1px solid #e2e8f0;border-left:5px solid {readiness_color};'
        f'border-radius:12px;padding:14px 18px;background:#fff;margin-bottom:16px">'
        f'<div style="font-size:11px;color:#64748b;font-weight:700;letter-spacing:.08em">CURRENT STATUS</div>'
        f'<div style="font-size:22px;font-weight:750;color:{readiness_color};margin-top:3px">{readiness}</div>'
        f'<div style="font-size:13px;color:#64748b;margin-top:3px">Run automated checks before preparing the Databricks execution.</div></div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Changed files", len(st.session_state.files))
    m2.metric("Checks passed", passed, help="Automated checks with a passed result")
    m3.metric("Warnings", warnings)
    m4.metric("Blocking errors", failed)

    action_col, info_col = st.columns([1, 2])
    with action_col:
        if st.button("▶ Run automated tests", type="primary", use_container_width=True):
            run_automated_checks()
            st.rerun()
    with info_col:
        st.info("Checks are read-only. dbt validation must use parsing/compilation only — never `dbt run`.")

    st.markdown("#### Automated test results")
    if not results:
        st.markdown('<div class="small-muted">No tests have been run for this release yet. Select “Run automated tests” to start.</div>', unsafe_allow_html=True)
    else:
        groups = {}
        for result in results:
            groups.setdefault(result["group"], []).append(result)
        for group, items in groups.items():
            group_failed = any(x["status"] == "FAILED" for x in items)
            group_warning = any(x["status"] == "WARNING" for x in items)
            icon = "🔴" if group_failed else ("🟠" if group_warning else "🟢")
            with st.expander(f"{icon}  {group}  ·  {len(items)} checks", expanded=True):
                for item in items:
                    c1, c2 = st.columns([4, 1])
                    with c1:
                        st.markdown(f"**{item['name']}**")
                        st.caption(item["detail"])
                    with c2:
                        status_pill(item["status"])

    st.markdown("#### Release workflow")
    stages = [
        ("1", "Automated tests", "Complete" if results else "Not started"),
        ("2", "Review changed-file overview", "Available"),
        ("3", "Validate job order", "Complete" if st.session_state.job_results and "_error" not in st.session_state.job_results else "Not started"),
        ("4", "Run Databricks jobs", "Complete" if st.session_state.job_results and "_error" not in st.session_state.job_results else "Not started"),
        ("5", "Export report", "Available"),
    ]
    cols = st.columns(len(stages))
    for col, (num, name, state) in zip(cols, stages):
        with col:
            st.markdown(f"**{num}. {name}**")
            st.caption(state)

# TAB 2 — Collapsible file groups, deliberately no review workflow
with tabs[1]:
    st.subheader("Changed files")
    st.caption("Quick inventory of files included in the deployment branch. Expand a group to inspect the list.")
    search = st.text_input("Search files", placeholder="Filter by file name or path…", key="file_search")
    filtered = [f for f in st.session_state.files if search.lower() in f["path"].lower()]
    for file_type in ["SQL", "YAML", "PY"]:
        items = [f for f in filtered if f["type"] == file_type]
        with st.expander(f"{file_type} files  ·  {len(items)}", expanded=True):
            if not items:
                st.caption("No matching files.")
            for f in items:
                change_color = {"Added": "🟢", "Modified": "🔵", "Deleted": "🔴"}.get(f["change"], "⚪")
                st.markdown(
                    f"`{f['path']}`  &nbsp; {change_color} **{f['change']}**"
                    f"  <span style='color:#64748b;font-size:12px'>+{f['added']} / -{f['removed']} lines</span>",
                    unsafe_allow_html=True,
                )
    st.caption("File inventory is illustrative mock data. No manual file sign-off is required in this MVP.")

# TAB 3 — Job order and sequential execution
with tabs[2]:
    st.subheader("Databricks execution plan")
    st.caption("Set the job order, validate dependencies, then run the sequence. Jobs are executed sequentially.")
    st.warning("Prototype mode: execution is simulated. No Databricks workspace is contacted.")
    valid, validation_message = validate_job_order()
    for i, job in enumerate(st.session_state.jobs):
        with st.container(border=True):
            c_num, c_job, c_up, c_down = st.columns([0.45, 5, 0.55, 0.55])
            with c_num:
                st.markdown(f"### {i+1}")
            with c_job:
                st.markdown(f"**{job['name']}**")
                st.caption(f"{job['description']} · Depends on: {job['depends']}")
                job_result = st.session_state.job_results.get(job["name"], {})
                if job_result:
                    status_pill(job_result.get("status", "PENDING"))
                    st.caption(f"{job_result.get('duration','')} {job_result.get('detail','')}")
                else:
                    status_pill("PENDING")
            with c_up:
                st.write("")
                if st.button("↑", key=f"up_{i}", disabled=(i == 0), help="Move job up"):
                    move_job(i, -1)
                    st.rerun()
            with c_down:
                st.write("")
                if st.button("↓", key=f"down_{i}", disabled=(i == len(st.session_state.jobs)-1), help="Move job down"):
                    move_job(i, 1)
                    st.rerun()

    st.markdown("#### Execution controls")
    vcol, rcol, resetcol = st.columns([1.2, 1.4, 1])
    with vcol:
        if st.button("Validate job order", use_container_width=True):
            st.session_state.order_validation = validate_job_order()
    with rcol:
        if st.button("▶ Run all jobs", type="primary", use_container_width=True):
            ok, msg = validate_job_order()
            if ok:
                run_jobs_sequentially()
            else:
                st.session_state.job_results = {"_error": msg}
            st.rerun()
    with resetcol:
        if st.button("Reset order", use_container_width=True):
            st.session_state.jobs = DEFAULT_JOBS.copy()
            st.session_state.job_results = {}
            st.rerun()

    if "order_validation" in st.session_state:
        ok, msg = st.session_state.order_validation
        (st.success if ok else st.error)(msg)
    if st.session_state.job_results.get("_error"):
        st.error(st.session_state.job_results["_error"])
    elif st.session_state.job_results:
        st.success("All jobs in the sequence completed successfully (simulated).")

# TAB 4 — Exportable report
with tabs[3]:
    st.subheader("Release report")
    st.caption("A consolidated snapshot of the current validation and execution state.")
    results = st.session_state.test_results or []
    job_results = {k: v for k, v in st.session_state.job_results.items() if k != "_error"}
    report = {
        "release_id": st.session_state.release_id,
        "production_release_id": st.session_state.prod_release_id,
        "branch": st.session_state.get("branch_name", "deployment"),
        "commit": st.session_state.get("commit_sha", "a81f2c9"),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "changed_files": st.session_state.files,
        "automated_checks": results,
        "job_order": st.session_state.jobs,
        "job_results": job_results,
        "execution_error": st.session_state.job_results.get("_error"),
        "prototype": True,
    }
    if results:
        st.write(f"**Automated checks:** {sum(x['status']=='PASSED' for x in results)} passed · "
                 f"{sum(x['status']=='WARNING' for x in results)} warnings · "
                 f"{sum(x['status']=='FAILED' for x in results)} failed")
    else:
        st.info("Run automated tests to populate the report.")
    st.write(f"**Databricks jobs:** {len(job_results)} / {len(st.session_state.jobs)} simulated executions completed")
    json_data = json.dumps(report, indent=2, ensure_ascii=False)
    st.download_button("Download JSON report", json_data, file_name=f"release_{st.session_state.release_id}_report.json", mime="application/json", type="primary")
    rows = []
    for r in results:
        rows.append({"group": r["group"], "check": r["name"], "status": r["status"], "details": r["detail"]})
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=["group", "check", "status", "details"])
    writer.writeheader()
    writer.writerows(rows)
    st.download_button("Download findings CSV", csv_buffer.getvalue(), file_name=f"release_{st.session_state.release_id}_findings.csv", mime="text/csv")
    with st.expander("Preview report data"):
        st.json(report)

st.divider()
st.caption("ReleaseGuard MVP · Mock data only · Integrations are intentionally not connected")

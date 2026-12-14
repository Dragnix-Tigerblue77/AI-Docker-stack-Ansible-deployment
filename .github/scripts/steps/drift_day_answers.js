// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Find the answers Artificial Analysis gave earlier today" of "LiteLLM_model_drift.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
// BEGIN day answers
// The latest run of this workflow, on this branch, of the same day in UTC and before this one, that kept the answers
// Artificial Analysis gave it: the "read" job then reads them again rather than asking that source, whose free key
// allows a hundred requests a day. Only the "read" job of a run of this workflow on main uploads that artifact, and
// the drift script checks what it holds before reading any of it. No such run is no answer: the source is asked.
// "check_drift_publish_guard.py" plays this code against made-up days; keep the markers.
const { owner, repo } = context.repo;
const name = process.env.DAY_ANSWERS_ARTIFACT;
core.setOutput('run', '');
const { data: current } = await github.rest.actions.getWorkflowRun({ owner, repo, run_id: context.runId });
const day = current.created_at.slice(0, 10);
const { data: listed } = await github.rest.actions.listWorkflowRuns({
  owner, repo, workflow_id: current.workflow_id, branch: current.head_branch, created: `>=${day}`, per_page: 100,
});
const before = listed.workflow_runs
  .filter((run) => run.head_branch === current.head_branch &&
    run.created_at.slice(0, 10) === day && run.created_at < current.created_at)
  .sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
for (const run of before) {
  const { data } = await github.rest.actions.listWorkflowRunArtifacts({ owner, repo, run_id: run.id, name, per_page: 100 });
  if (data.artifacts.some((artifact) => artifact.name === name && !artifact.expired)) {
    core.notice(`Run ${run.id} kept the answers Artificial Analysis gave it today: they are read again, not asked anew.`);
    core.setOutput('run', String(run.id));
    return;
  }
}
core.notice('No earlier run of the day kept the answers of Artificial Analysis: this one asks for them.');
// END day answers
};

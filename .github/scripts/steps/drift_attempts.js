// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Find what the earlier attempts of the day ended with" of "LiteLLM_model_drift.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
// BEGIN gate
// Whether this attempt has anything to do, from what GitHub lists and nothing else: the
// cron that fired, and the names of the artifacts of the day's earlier scheduled runs. A
// retry runs when the latest of them that recorded an outcome recorded "unreadable". A run
// whose "read" job ended without an outcome, cancelled, timed out or failed, recorded one
// too: it could not read the catalogues.
// "check_drift_publish_guard.py" plays this code against made-up days; keep the markers.
const { owner, repo } = context.repo;
const prefix = process.env.OUTCOME_PREFIX;
const schedules = process.env.SCHEDULES.split('\n').map((line) => line.trim()).filter(Boolean);
const decide = (run, attempt, last, earlier) => {
  core.setOutput('run', run ? 'true' : 'false');
  core.setOutput('attempt', String(attempt));
  core.setOutput('last', last ? 'true' : 'false');
  core.setOutput('earlier', earlier.join(' '));
};
if (context.eventName !== 'schedule') {
  core.notice('A run started by hand is one attempt: it reads every catalogue once, may close the issue and never opens it.');
  decide(true, 1, false, []);
  return;
}
const attempt = schedules.indexOf(context.payload.schedule) + 1;
if (attempt === 0) {
  core.setFailed(`The schedule "${context.payload.schedule}" is none of SCHEDULES: give it its place there.`);
  decide(false, 0, false, []);
  return;
}
if (attempt === 1) {
  decide(true, 1, false, []);
  return;
}
const { data: current } = await github.rest.actions.getWorkflowRun({ owner, repo, run_id: context.runId });
const day = current.created_at.slice(0, 10);
const { data: listed } = await github.rest.actions.listWorkflowRuns({
  owner, repo, workflow_id: current.workflow_id, event: 'schedule', created: `>=${day}`, per_page: 100,
});
// The day's earlier scheduled runs, the latest first. A run started by hand is no attempt
// of the chain, and a run of another day belongs to another chain.
const before = listed.workflow_runs
  .filter((run) => run.event === 'schedule' &&
    run.created_at.slice(0, 10) === day && run.created_at < current.created_at)
  .sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
const outcomes = [];
for (const run of before) {
  const { data } = await github.rest.actions.listWorkflowRunArtifacts({ owner, repo, run_id: run.id, per_page: 100 });
  const names = data.artifacts.map((artifact) => artifact.name).filter((name) => name.startsWith(prefix));
  let outcome = names.length === 1 ? names[0].slice(prefix.length) : null;
  if (names.length === 0) {
    const { data: listedJobs } = await github.rest.actions.listJobsForWorkflowRun({ owner, repo, run_id: run.id, per_page: 100 });
    const read = listedJobs.jobs.find((job) => job.name === process.env.READ_JOB);
    const brokenModelList = (read?.steps ?? []).some((step) => step.name === process.env.MODEL_LIST_STEP && step.conclusion === 'failure');
    if (read && ['cancelled', 'timed_out', 'failure'].includes(read.conclusion) && !brokenModelList) outcome = 'unreadable';
  }
  if (['read', 'unreadable'].includes(outcome)) outcomes.push({ run, outcome });
}
if (outcomes.length === 0) {
  core.notice(`Attempt ${attempt}: no earlier attempt of the day left an outcome, so there is nothing to try again.`);
  decide(false, attempt, false, []);
  return;
}
if (outcomes[0].outcome !== 'unreadable') {
  core.notice(`Attempt ${attempt}: the attempt before read every catalogue, so there is nothing to try again.`);
  decide(false, attempt, false, []);
  return;
}
const earlier = outcomes.filter((each) => each.outcome === 'unreadable')
  .map((each) => (each.run.run_started_at ?? each.run.created_at).replace(/\.[0-9]+Z$/, 'Z')).reverse();
core.notice(`Attempt ${attempt}: the attempt before could not read a catalogue, so this one reads them again.`);
decide(true, attempt, attempt === schedules.length, earlier);
// END gate
};

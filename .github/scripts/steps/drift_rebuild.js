// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Start the drift run when one of its pull requests is behind main" of
// "LiteLLM_model_drift_rebuild.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
const { owner, repo } = context.repo;
const main = context.payload.repository.default_branch;
const { data: branch } = await github.rest.repos.getBranch({ owner, repo, branch: main });
const mainSha = branch.commit.sha;
// Read as the gate reads it.
const review = new RegExp(`^${process.env.REVIEW_HEADING.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*$`, 'm');

const behind = [];
for (const name of ['REMOVALS_BRANCH', 'SHEETS_BRANCH', 'ADDITIONS_BRANCH'].map((key) => process.env[key])) {
  const { data: pulls } = await github.rest.pulls.list({
    owner, repo, state: 'open', head: `${owner}:${name}`, base: main, per_page: 10,
  });
  for (const pull of pulls) {
    if (pull.head.repo?.full_name !== `${owner}/${repo}` || pull.head.ref !== name) continue;
    if (pull.draft) continue;
    if (review.test(pull.body ?? '')) {
      core.notice(`#${pull.number} (${name}) asks a person to read it, and the gate never merges it: left as it is.`);
      continue;
    }
    const { data: comparison } = await github.rest.repos.compareCommitsWithBasehead({
      owner, repo, basehead: `${mainSha}...${pull.head.sha}`, per_page: 1,
    });
    if (comparison.behind_by > 0) behind.push(`#${pull.number} (${name}, ${comparison.behind_by} behind)`);
  }
}
if (behind.length === 0) {
  core.notice(`No model drift pull request the gate could merge is behind ${main}: nothing to rebuild.`);
  return;
}

// A run queued or running on main's current commit builds on it already.
const workflow_id = process.env.DRIFT_WORKFLOW;
const active = async () => {
  const { data } = await github.rest.actions.listWorkflowRuns({ owner, repo, workflow_id, branch: main, per_page: 20 });
  return data.workflow_runs.find((run) => run.status !== 'completed' && run.head_sha === mainSha);
};
const running = await active();
if (running) {
  core.notice(`${behind.join(', ')} behind ${main}; the drift run ${running.html_url} already builds on ${mainSha}.`);
  return;
}

await github.rest.actions.createWorkflowDispatch({ owner, repo, workflow_id, ref: main });
// Wait for the run to be listed, so that the next run of this workflow, held until this one
// ends, finds it and starts no second one.
for (let tries = 0; tries < 12; tries += 1) {
  await new Promise((resolve) => setTimeout(resolve, 5000));
  const started = await active();
  if (started) {
    core.notice(`${behind.join(', ')} behind ${main}: the drift run ${started.html_url} rebuilds them.`);
    return;
  }
}
core.notice(`${behind.join(', ')} behind ${main}: the drift run was started, and is not listed yet.`);
};

// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Read the decisions a person took by reacting to a comment" of "LiteLLM_model_drift.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
// BEGIN decisions
// "check_drift_publish_guard.py" plays this code against made-up pull requests, branches and comments; keep the markers.
const { owner, repo } = context.repo;
const DECIDERS = ['tigerblue77'];
const template = 'templates/LiteLLM_config.yaml.j2';
const DAY = '[0-9]{4}-[0-9]{2}-[0-9]{2}';
const ID = /^(?!.*(?:::|\/\/))(?:@cf\/)?[A-Za-z0-9][A-Za-z0-9._:\/+~-]{0,198}[A-Za-z0-9]$/;
const MARKER = /^<!-- LiteLLM-model-drift-decision: ([a-z][a-z0-9]{0,30})\/(\S+) -->\n/;
const VERIFIED = new RegExp(`^  # Verified by (\\S+) on (${DAY}): ([a-z][a-z0-9]{0,30})\\/(\\S+)\\.$`);
const DROPPED = new RegExp(`^  # drift-ignore: ([a-z][a-z0-9]{0,30})\\/(\\S+) -- set aside by (?:a person|(\\S+)) on (${DAY})$`);
const LIMIT = 50;
const bots = ['github-actions[bot]'].concat(/^[A-Za-z0-9-]{1,100}$/.test(process.env.APP_SLUG ?? '') && process.env.APP_SLUG ? [`${process.env.APP_SLUG}[bot]`] : []);
const decisions = new Map();
const notes = [];
const emit = () => core.setOutput('decisions', JSON.stringify({ decisions: [...decisions.values()].slice(0, LIMIT), notes: notes.slice(0, LIMIT) }));
const textAt = async (path, ref) => {
  const { data } = await github.rest.repos.getContent({ owner, repo, path, ref });
  return data.type === 'file' && data.encoding === 'base64' ? Buffer.from(data.content, 'base64').toString('utf8') : null;
};
try {
  // What the ready pull request's branch already says: lines its commit adds to main's template, a branch that is
  // the Actions bot's alone being the only one read.
  const readyBranch = process.env.ADDITIONS_BRANCH;
  let readyHead = null;
  try {
    readyHead = (await github.rest.git.getRef({ owner, repo, ref: `heads/${readyBranch}` })).data.object.sha;
  } catch (error) {
    if (error.status !== 404) throw error;
  }
  if (readyHead) {
    const { data: comparison } = await github.rest.repos.compareCommitsWithBasehead({ owner, repo, basehead: `main...${readyHead}`, per_page: 100 });
    const ours = comparison.total_commits === comparison.commits.length &&
      comparison.commits.every((commit) => commit.commit.author?.name === 'github-actions[bot]' || commit.parents.length > 1);
    if (ours) {
      const [onMain, onBranch] = [await textAt(template, 'main'), await textAt(template, readyHead)];
      if (onMain !== null && onBranch !== null) {
        const old = new Set(onMain.split('\n'));
        for (const line of onBranch.split('\n')) {
          if (old.has(line)) continue;
          let found = VERIFIED.exec(line);
          if (found && DECIDERS.includes(found[1]) && ID.test(found[4])) {
            decisions.set(`${found[3]}/${found[4]}`, { action: 'keep', provider: found[3], id: found[4], by: found[1], on: found[2] });
            continue;
          }
          found = DROPPED.exec(line);
          // A line of a model set aside names who decided; one written before it did is the one person who could.
          if (found && (found[3] === undefined || DECIDERS.includes(found[3])) && ID.test(found[2])) {
            decisions.set(`${found[1]}/${found[2]}`, { action: 'drop', provider: found[1], id: found[2], by: found[3] ?? DECIDERS[0], on: found[4] });
          }
        }
      }
    }
  }

  // The reactions of a person to the comments that put a candidate up for a decision: those of the pull request of the models
  // to verify, and those of the issue of the doubtful links (their marker names "link" in place of a provider), the Actions
  // bot's alone, which the publish job writes with its own token.
  const { data: pulls } = await github.rest.pulls.list({
    owner, repo, state: 'open', head: `${owner}:${process.env.ADDITIONS_TO_VERIFY_BRANCH}`, base: 'main', per_page: 5,
  });
  const issues = await github.paginate(github.rest.issues.listForRepo, { owner, repo, state: 'open', per_page: 100 });
  const votes = issues.filter((issue) => !issue.pull_request && issue.user?.login === 'github-actions[bot]' &&
    issue.title === process.env.VOTES_ISSUE_TITLE && (issue.body ?? '').startsWith(process.env.VOTES_ISSUE_MARKER))
    .sort((a, b) => a.number - b.number)[0];
  for (const thread of [pulls[0], votes]) {
    const comments = thread ? await github.paginate(github.rest.issues.listComments, { owner, repo, issue_number: thread.number, per_page: 100 }) : [];
    for (const comment of comments) {
      const marker = bots.includes(comment.user?.login) ? MARKER.exec(comment.body ?? '') : null;
      if (!marker || !ID.test(marker[2])) continue;
      const reactions = await github.paginate(github.rest.reactions.listForIssueComment, { owner, repo, comment_id: comment.id, per_page: 100 });
      // A reaction counts from the person's own account, posted after the text it was given to was last written.
      const counted = reactions.filter((reaction) => DECIDERS.includes(reaction.user?.login) && ['+1', '-1'].includes(reaction.content) &&
        reaction.created_at >= comment.updated_at).sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
      const up = counted.find((reaction) => reaction.content === '+1');
      const down = counted.find((reaction) => reaction.content === '-1');
      if (up && down) notes.push({ provider: marker[1], id: marker[2], code: 'both' });
      else if (up || down) {
        const reaction = up ?? down;
        decisions.set(`${marker[1]}/${marker[2]}`, { action: up ? 'keep' : 'drop', provider: marker[1], id: marker[2], by: reaction.user.login, on: reaction.created_at.slice(0, 10) });
      }
    }
  }
} catch (error) {
  // A reading that fails decides nothing: the models stay as the run finds them, and the next run reads again.
  core.warning(`The decisions could not be read (${error.status ?? error.name}): none is applied in this run.`);
  decisions.clear();
  notes.length = 0;
}
emit();
// END decisions
};

# Maintenance decisions

Decisions about the repository's own tooling (CI actions, build tools) that are
not code changes yet. Each entry says what was decided, from which version to
which, and what must hold before the change merges.

## 2026-12-28: GitHub Actions behind their current major

The repository health record flagged two actions in `.github/workflows/media.yml`
(the "Media list is whole" job) as behind their current major version. `ci.yml`
and `release.yml` already use `actions/checkout@v7`. Release versions below were
read from each action's GitHub releases on 2026-12-28.

This note records the decisions only. The workflow edit itself is a separate
change (a workflow file is landed by a person while the repository lives on
GitHub), and Dependabot's weekly `github-actions` updates
(`.github/dependabot.yml`) may propose it as well.

### Decision: upgrade actions/checkout from v5 to v7

| | |
|---|---|
| Where | `.github/workflows/media.yml`, step `actions/checkout@v5` (with `fetch-depth: 0`) |
| Current major | v5 |
| Target major | v7 (latest release v7.0.1, 2026-07-20) |
| Decision | Upgrade, once the prerequisites below hold |
| Why | v7 is the current major and the one the other two workflows already use, so all three workflows check out the same way. v7.0.0's change blocks checking out a fork's pull request under `pull_request_target` and `workflow_run`; `media.yml` runs on `pull_request`, `push` and `workflow_dispatch` only, so that change does not apply to it. |

### Decision: upgrade actions/setup-python from v6 to v7

| | |
|---|---|
| Where | `.github/workflows/media.yml`, step `actions/setup-python@v6` (with `python-version: "3.12"`) |
| Current major | v6 |
| Target major | v7 (latest release v7.1.0, 2026-10-22) |
| Decision | Upgrade, once the prerequisites below hold |
| Why | v7 is the current major. Its breaking change is the removal of the `pip-install` input, which `media.yml` does not use; Python 3.12 stays a supported version. |

### Prerequisites before merging either upgrade

Each upgrade may land on its own; each must meet all of these first:

1. **Runner compatibility.** Both target majors run on `node24`, as the current
   v5 and v6 already do; the runner must support `node24` actions (GitHub
   runner v2.327.1 or later). `ubuntu-latest` hosted runners do; a self-hosted
   or lab runner that picks the job up must be checked.
2. **Checkout succeeds.** The upgraded `actions/checkout` step completes in the
   pull request's `media` run, with the full history `fetch-depth: 0` asks for.
3. **Python setup succeeds.** The `actions/setup-python` step completes and
   provides Python 3.12 in the pull request's `media` run.
4. **The existing CI suite passes.** Every existing check on the pull request is
   green: `ci.yml` (build, vet and tests) and all of `media.yml` (its tests,
   `media.py check` and `media.py status`), with no test skipped or loosened to
   get there.

## 2026-12-30: a change lands on our own Git server

`master` lives on our own Git server (Forgejo) since December 30, 2026. A change
lands there once the checks of
[`lab-checks.yml`](../.forgejo/workflows/lab-checks.yml) (build, vet, the tests
and the media list) have passed on the very commit that lands. GitHub has a copy
of `master`; releases are still made there, from that copy.

# Contributing

Thanks for helping improve Ocelescope.

## Issues

Please use the issue templates:

- Bug report: <https://github.com/promi4s/ocelescope/issues/new?template=bug-report.yml>
- Feature request: <https://github.com/promi4s/ocelescope/issues/new?template=feature-request.yml>
- Package update (plugin environment): <https://github.com/promi4s/ocelescope/issues/new?template=plugin-package-request.yml>
- Plugin listing request (add plugin to the docs page): <https://github.com/promi4s/ocelescope/issues/new?template=plugin-submission.yml>

## Pull Requests

If you want to contribute code/docs, please follow GitHub’s fork → branch → PR flow:
<https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-a-project>

Fork: <https://github.com/promi4s/ocelescope/fork>

CI checks the branch name and the gitmoji PR title (`scripts/check_pr.py`), and the PR template asks for the rest.

### Before you open a PR

Run `pnpm run check`. It runs the same checks as CI: formatting, lint, import layers, types, spelling, and tests. `pnpm run init` installs it as a pre-push hook.

Some problems need a reviewer, such as building a second system beside an existing one. For AI-assisted changes, run the review skill in `.claude/skills/ocelescope-review` before asking for review.

## More details (wiki)

For more details about the project and internal step-by-step guides, see the repo wiki:

- Home: <https://github.com/promi4s/ocelescope/wiki>
- Development setup: <https://github.com/promi4s/ocelescope/wiki/Development-Setup>
- Repository structure: <https://github.com/promi4s/ocelescope/wiki/Repository-Structure>
- Contribution notes: <https://github.com/promi4s/ocelescope/wiki/Contributing>

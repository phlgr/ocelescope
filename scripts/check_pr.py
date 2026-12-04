"""Check a pull request's branch name and title against the house format.

CI passes them as PR_BRANCH and PR_TITLE; run it locally the same way.
"""

import os
import re
import sys

BRANCH = re.compile(r"^((fix|feat|docs|chore|ci)/[a-z0-9][a-z0-9.-]*|renovate/.+)$")
GITMOJI = re.compile(r"^(:[a-z0-9_+-]+:|[^\x00-\x7f]+)\s+\S")


def problems(branch: str, title: str) -> list[str]:
    found = []
    if not BRANCH.match(branch):
        found.append(
            f"Branch {branch!r} must be <type>/<short-description>, with type one "
            "of fix, feat, docs, chore, ci (e.g. fix/plugin-runner-crash)."
        )
    if not GITMOJI.match(title):
        found.append(
            f"Title {title!r} must start with a gitmoji (https://gitmoji.dev), "
            "e.g. ':bug: Fix plugin runner crash' or '🐛 Fix plugin runner crash'."
        )
    return found


if __name__ == "__main__":
    found = problems(os.environ["PR_BRANCH"], os.environ["PR_TITLE"])
    print("\n".join(found))
    sys.exit(1 if found else 0)

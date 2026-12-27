# Profile assets

The header and project cards are original SVG illustrations, not application screenshots. See the linked repositories for actual evidence. The SVG icons are adapted from Devicon under its MIT license (see tech/NOTICE.md).

The statistics panels use GitHub REST repository metadata. Public repository count includes forks and the profile repo; active non-fork project count excludes forks, archived repos and the profile repo. Language bars count each remaining repo once by its GitHub-detected primary language. Repositories without a detected language are omitted from the bars. No private repository name, language or count is collected for display.

The scheduled workflow runs from main once the pull request is merged. It uses the built-in GitHub token rather than third-party live statistics services. If fetch/test/generation fails, no SVG commit is made and the last successful dated snapshot remains available. Branch protection or Actions policy can block the refresh; run the workflow manually after merge to verify it.

Local tests: `python3 -m unittest discover -s scripts -p 'test_profile_stats.py'`.

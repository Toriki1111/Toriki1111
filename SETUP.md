# Toriki orbital profile


See [UI principles](UI_PRINCIPLES.md) for layout, motion, calendar rules and release checks.
This is the Lone Trail-inspired personal profile layout, with a nearly black space background and a blue-hot planetary calendar. It does not contain any Arknights artwork. 

## Installation
1. Create a **public** repository named exactly `Toriki1111` under the GitHub user `Toriki1111`, or use the existing profile repository if present. Preserve any existing files.
2. Upload this package's contents, including `.github/workflows/orbital-profile.yml`, to the default branch.
3. Under Actions, select **Refresh orbital profile → Run workflow**. The workflow runs the Python unit tests, queries the official GitHub GraphQL contribution calendar using the automatically issued GitHub Actions token, and publishes `assets/widgets/profile-grid.svg` only when it changes. No paid AI API or external server is required. The token's visibility determines the contribution data returned; private activity that is not disclosed by GitHub is not synthesized. If GitHub denies the calendar or push, the workflow fails rather than overwriting the previous graphic or changing settings automatically.
4. The next automatic refresh is scheduled daily at 10:23 Vietnam time (03:23 UTC); GitHub may delay scheduled jobs. Pushes affecting supported background images, the banner, the renderer, pixel font module, test files (`tools/test_*.py`), or the refresh workflow also trigger a run. Documentation-only changes do not. Run manually whenever desired.
5. Upload your own permitted background file under `images/background.png` (also accepts .jpg, .jpeg, .webp, max 5 MiB). Use only one such file. The renderer crops it to the artwork field. Until you upload a background, it displays a dark orbital guide.

The public image includes daily counts returned by GitHub for this user and displays them as planetary colors. It does not expose repository names or tokens. Contributions are read, not generated; generated-image commits use the GitHub Actions bot identity. A rejected or inconsistent GraphQL response leaves the old image in place. The initial image says awaiting GitHub data, not zero.

Color levels: gray 0; steel-blue 1–3; pale blue 4–7; blue 8–12; glowing blue 13–20; blue-white 21+.

## Verify a refresh

- Run `python3 -m unittest discover -s tools -v` before changing the renderer, banner or tests. These tests use fixtures and mocked GitHub responses; no API token is needed.
- Open [Actions](https://github.com/Toriki1111/Toriki1111/actions/workflows/orbital-profile.yml) and inspect the latest run's trigger and commit. A scheduled run can start later than the configured time; manual runs and push-triggered runs are separate.
- In the publish step, `Nothing changed.` means the generated image already matches the latest fetched calendar. This is a successful run without a new commit. If tests, data retrieval or publishing fail, inspect that step before retrying. Do not force-push generated images.
- Compare the generated image with the [GitHub contribution graph](https://github.com/Toriki1111?tab=overview). The graph counts eligible user activity, not workflow executions; an automated image commit is authored by `github-actions[bot]`, not the profile owner.

Reference: [GitHub GraphQL contributions](https://docs.github.com/en/graphql/reference/users#contributioncalendar) and [GitHub Actions token](https://docs.github.com/en/actions/concepts/security/github_token).

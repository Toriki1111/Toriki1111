# Toriki orbital profile


See [UI principles](UI_PRINCIPLES.md) for layout, motion, calendar rules and release checks.
This is the Lone Trail-inspired personal profile layout, with a nearly black space background and a blue-hot planetary calendar. It does not contain any Arknights artwork. 

## Installation
1. Create a **public** repository named exactly `Toriki1111` under the GitHub user `Toriki1111`, or use the existing profile repository if present. Preserve any existing files.
2. Upload this package's contents, including `.github/workflows/orbital-profile.yml`, to the default branch.
3. Under Actions, select **Refresh orbital profile → Run workflow**. The workflow queries the official GitHub GraphQL contribution calendar using the automatically issued GitHub Actions token, runs local tests, and updates only the generated picture when it changes. No paid AI API or external server is required. The token's visibility determines the contribution data returned; private activity that is not disclosed by GitHub is not synthesized. If GitHub denies the calendar or push, the workflow fails rather than overwriting the previous graphic or changing settings automatically.
4. The next automatic refresh is scheduled daily at 10:23 Vietnam time (03:23 UTC); GitHub may delay scheduled jobs. Background uploads also trigger a refresh. Run manually whenever desired.
5. Upload your own permitted background file under `images/background.png` (also accepts .jpg, .jpeg, .webp, max 5 MiB). Use only one such file. The renderer crops it to the artwork field. Until you upload a background, it displays a dark orbital guide.

The public image includes daily counts returned by GitHub for this user and displays them as planetary colors. It does not expose repository names or tokens. Contributions are read, not generated; generated-image commits use the GitHub Actions bot identity. A failed or incomplete GraphQL response leaves the old image in place. The initial image says awaiting GitHub data, not zero.

Color levels: gray 0; steel-blue 1–3; pale blue 4–7; blue 8–12; glowing blue 13–20; blue-white 21+.

Reference: [GitHub GraphQL contributions](https://docs.github.com/en/graphql/reference/users#contributioncalendar) and [GitHub Actions token](https://docs.github.com/en/actions/concepts/security/github_token).

# Toriki GitHub profile UI principles

The first frame should tell visitors who Toriki is and how to read the calendar. Motion adds a story. The profile must still make sense when the image stays still.

## Keep the profile recognizable

- Follow the [personal page](https://toriki-preview.vercel.app/) for visual direction. Use a charcoal sky, small square stars, pixel planets and thin elliptical orbits. Reserve moss green `#5c7f71`, brick red `#802823` and ochre `#ba8530` for accents.
- Keep the orbital scene on the left and the left-aligned profile panel on the right. Use the small rocket dog only in the calendar. Leave the banner clear of oversized mascots.
- Keep the introduction short. Show **TORIKI**, a one-line greeting, **STACK** with Python, C++ and TypeScript, and **ID** with @Toriki1111. Omit specialty and job-title claims.
- Use the built-in 5×7 pixel alphabet for visible SVG labels. Keep the source text accessible. Draw clouds and sprites with stepped edges and flat colors. Use smooth circular planets with radial gradients for the calendar and legend. Type the greeting once and keep its cursor blinking. Keep all other labels stationary. Check the image at GitHub profile width and on a narrow screen.

## Make every planet traceable to a day

Use **02 / ACTIVITY** above seven rows of planets. Keep weekday initials out of the left margin. Use one planet per date returned by GitHub, including zero days and partial weeks. Preserve the date and count in its SVG title.

Label the latest twelve calendar months in chronological order, ending with the month of the last returned date. Center each name in an equal-width slot across the weekly grid. Each name appears at most once. For a range from 28 December 2025 through 31 December 2026, show JAN through DEC and retain the four earlier December days without a second DEC label.

| Daily contributions | Appearance |
| --- | --- |
| 0 | Gray |
| 1–3 | Steel blue |
| 4–7 | Pale blue |
| 8–12 | Blue with rings |
| 13–20 | Glowing blue |
| 21+ | Blue-white |

Keep the total and legend visible throughout the flight. An impact hides a planet visually and leaves the underlying count intact. Preserve the last valid graphic if GitHub returns incomplete data. An initial loading state must distinguish missing data from zero activity.

## Keep motion predictable

1. Shuffle all zero days first, using the latest calendar date as the seed. The same calendar produces the same route on replay.
2. Once all gray planets are gone, target positive counts in ascending order. Within a tie, choose the nearest remaining planet.
3. Fire once per date. Aim within ±45° of horizontal, align the beam with the planet center, and start the pixel burst at impact.
4. After the last shot, let the dog leave. Keep the cleared grid until the viewer reopens the animation. Ambient parallax may continue independently.

| Setting | Current behavior |
| --- | --- |
| Travel | `FLIGHT_SPEED = 0.70` applies to movement only |
| Pause at each target | 600 ms, including zero days |
| Laser | 540 ms, with impact at 144 ms |
| Rocket exhaust | 30 animation steps per second |
| Background | Four parallax layers traverse in 16 seconds. A tinted cloud drifts diagonally down-left in 56 seconds at up to 7% opacity, leaving text untouched. |

Keep travel speed, shot timing and visual smoothness independent. A longer route should take longer. Preserve these settings when changing target order or optimizing rendering. Actual frame rate depends on the browser and device.

Use self-contained SVG and CSS that work inside a GitHub README image. Under reduced motion, show the complete calendar with static scenery and no shooting effects. Keep descriptive alt text, a replay link and a link to GitHub activity in the [README](README.md).

## Verify changes where visitors see them

- Edit the [banner](assets/banners/frame.svg) for scenery and profile text, or the [renderer](tools/render_profile.py) for calendar layout and motion. The [published SVG](assets/widgets/typing-orbit.svg) is generated. Manual edits to it alone disappear on refresh.
- Run `python3 -m unittest discover -s tools -v` and `git diff --check`. Add regression tests for changes to calendar boundaries, ordering or timing.
- For visual edits, inspect the SVG as an embedded image. Check the first shot, the transition from zero to positive days, the final frame and reduced motion. Confirm that all dates appear exactly once in the firing order.
- After publishing a visual change, follow the image URL in the [public profile](https://github.com/Toriki1111) and compare the served SVG with the intended revision. GitHub can cache the profile HTML and image separately. If the asset path changes, update the README image, replay link, renderer, [refresh workflow](.github/workflows/orbital-profile.yml) and this guide together.

See [SETUP.md](SETUP.md) for configuration and scheduled updates.

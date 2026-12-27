# Training routes in Coach

Draft · Feature 1 · [Research](../research.md)

## Rider workflow

1. Export a saved route from Komoot and import its GPX into Trainer. Supply a start by coordinate, named place, or selected point on an imported route. A future start is simply a location supplied for the planned workout. The rider can also share their current location explicitly.
2. Ask the coach to fit an outdoor cycling workout to that start and any destination, surface, duration, or climbing preferences. Coach reads the selected plan and relevant recent riding context via existing Trainer tools. Explicit workout constraints take precedence over preferences inferred from history.
3. Review ranked routes with estimated moving time, distance, ascent, surface coverage, workout fit, and trade-offs. Use the existing Komoot route or export a generated candidate as GPX for manual import into Komoot.

## Requirements

- Support point-to-point rides and loops. Compare imported tracks first and optionally generate candidates through a cycling router when requested and configured.
- Accept target duration or range, route form, optional finish and waypoints, riding discipline, and any explicit terrain or surface constraints. Distinguish required constraints from preferences. Surface and gradient limits can matter for intervals even when total duration fits.
- Return stable route IDs, source, start and finish, geometry reference, geometry gaps, distance, elevation coverage, estimated ascent, surface coverage, and a moving-time range with assumptions. Describe how candidates fit planned work and flag where suitability for an interval is uncertain.
- Derive a baseline from comparable outdoor rides when sufficient data is available. Use a rider-supplied pace or show the documented estimate and uncertainty when history is sparse. Keep planned intensity and any rider-supplied restrictions visible in the fit rationale.
- Keep owned route files under Trainer home. External routing receives the minimum coordinates and routing preferences required. Recent Garmin activities, plan text, recovery metrics, and body data stay out of provider requests.
- First release uses file-based Komoot exchange. Account sync and unattended access require a separate provider decision.

## Acceptance examples

- A saved Komoot GPX can be imported and found through the existing Trainer MCP. The coach can suggest it for a two-hour endurance ride and explain whether travel from the chosen start is accounted for.
- With a different start for tomorrow and an enabled router, the coach can return a loop or point-to-point candidate with a usable GPX.
- A GPX lacking elevations or surface information still imports. Output identifies the missing coverage and leaves the relevant constraints unverified.
- When every candidate misses a hard constraint, the coach reports the mismatch or returns no match without silently relaxing the workout.

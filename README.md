# Personal Trainer

A cycling coach that syncs Garmin Connect data into SQLite and exposes it to Claude Code through a stdio MCP server.

## How it works

- `trainer sync` and `trainer backfill` pull your Garmin data into a local SQLite file.
- The MCP server (`trainer-mcp`) exposes that data and your plan files to Claude.
- `/coach <question>` in Claude Code loads the coaching stance (`trainer://coach`) and answers from your data.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- [Claude Code](https://claude.com/claude-code)
- A Garmin Connect account

## Setup

1. Clone the repo and install dependencies.

   ```sh
   git clone https://github.com/0fjm/coach.git
   cd coach
   uv sync
   ```

2. Create your data folder and the MCP config. Pick a folder outside the repo, for example `~/trainer-data`. It holds your database, login token and plans.

   ```sh
   uv run trainer init --home ~/trainer-data
   ```

   This creates the folders, runs `git init` there so plan changes are versioned, and writes `.mcp.json` with the right paths. An existing `.mcp.json` is never overwritten.

3. Start Claude Code in this repo and run `/coach`. With no `profile.md` yet, the coach interviews you (races, weekly hours, injuries, equipment, experience) and writes `profile.md`, `season-<year>.md` and `log.md`.

4. Log in to Garmin in your own terminal. It asks for email, password and MFA code. The token goes to the OS keychain.

   ```sh
   uv run trainer login
   ```

   If no keychain is available, use `uv run trainer login --store file`. The token is then written to `$TRAINER_HOME/.secrets/`.

5. Import your history. The default is one year; use `--since YYYY-MM-DD` for more.

   ```sh
   uv run trainer backfill
   ```

6. Run `/coach how am I doing?`.

`init` remembers the folder in `.trainer-home` (gitignored), so later commands find it. `TRAINER_HOME` overrides it. Without `--home`, `init` uses the repo folder itself, which keeps your data next to the code.

## Commands

All commands run as `uv run trainer <command>`.

| Command | Purpose |
| --- | --- |
| `init [--home PATH]` | Create the data folder and `.mcp.json` |
| `login [--store keychain\|file]` | Log in to Garmin and store the token |
| `sync` | Fetch the recent days (7 day overlap) |
| `backfill [--since DATE] [--interval SECONDS]` | Import history |
| `rebuild` | Rebuild the database from stored raw responses |
| `status` | Show last sync, oldest synced day and activity count |

`/coach` calls `sync` itself, so you rarely need to run it by hand.

## Komoot routes

Export a saved route as GPX in Komoot, then import it into Trainer.

```sh
uv run trainer route import ~/Downloads/ride.gpx
```

With Trainer MCP connected, ask `/coach` which saved route fits your planned workout. Include a moving pace if you have one and share a starting coordinate if the route needs to begin near a specific place. Coach checks distance, duration and available elevation. GPX surface stays unknown, and moving time excludes the ride to the start.

To get the original GPX back for manual import into Komoot, use the route ID printed by import or shown by the coach.

```sh
uv run trainer route export ROUTE_ID ~/Downloads/ride-copy.gpx
```

Imported tracks are stored under `TRAINER_HOME/data/routes/`. This workflow works locally with saved GPX files.

## iCloud Drive on macOS

On each Mac, keep a separate checkout of Coach. Once your Coach folder is available in iCloud Drive, run this from the checkout with the path to your existing folder.

```sh
uv run trainer init --home "$HOME/Library/Mobile Documents/com~apple~CloudDocs/personal/sport/cycling/Coach"
```

If you already have an MCP config, set its `TRAINER_HOME` to that same folder. Update any `TRAINER_HOME` export in your shell configuration as well.

Coach publishes a complete SQLite snapshot to iCloud Drive after a database update. Run Garmin syncs, backfills, and other edits from one Mac at a time. Wait for iCloud Drive to finish syncing the folder on both Macs before switching. iCloud Drive does not merge simultaneous edits to the database or training logs.

In an iCloud folder, `trainer login` defaults to storing the Garmin session token in `credentials/garmin.token` so it can sync between Macs. Use a private iCloud Drive folder. An existing shared token can be used as soon as the folder has synced.

## Privacy

- `TRAINER_HOME` holds `data/` (SQLite and imported routes) and `plans/` (profile and logs). Garmin sessions live in the OS keychain or a private token file.
- Keep personal data and `.mcp.json` out of the Coach code repository.
- Run `login` and `backfill` only in your own terminal, never through an AI tool.

## Limits

- The Garmin client (`garminconnect`) is unofficial. Garmin can change or block it, and logins can be rate limited.
- This is not medical advice. See a professional for pain or injury.

## Tests

```sh
uv run pytest
```

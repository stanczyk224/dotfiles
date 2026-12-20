# Astral Watch and Adventurer’s Journal

![Desktop layout proof](previews/widgets.png)

The image is a layout proof from the real clock, frame and wallpaper renderers. The GTK editor and buttons are approximated in the proof, using the blank template only. The widgets appear below the existing panel on **empty i3 workspaces**. They hide on occupied or fullscreen workspaces so they do not cover tiled applications or claim desktop space. A floating application also counts as occupied.

## First use

1. In a terminal in your i3 session run `frieren --refresh` once. This restarts the existing Frieren dock and reloads i3 without logging out.
2. Press **Super+Shift+N**, your existing shortcut for an empty workspace, or choose any empty seal. The widgets start enabled.
3. **Super+U** hides or shows both. If you press it while working in a tiled application it updates the preference for empty desktops and shows a notification. It does not switch workspaces.

The existing i3 `exec_always` dock entry loads the widget module on login. No independent widget service is required. The dock lock prevents duplicate panels. The profile keeps Ctrl+Alt+O, Super+Shift+D and all previous shortcuts. The only added shortcut is Super+U. If the command is already assigned in a future profile, the installer stops before overwriting it.

## Moving and tuning

Drag the heading of either artifact to move it. Drag the three lines at its bottom right to resize. Lock fixes that widget's position and dimensions and hides the grip. It leaves the journal editable. Unlock restores dragging. **Tune** opens an in-place page. **Done** returns to the widget.

Opacity, editor font size, motion intensity, mana, metal and glass colors, and the 12/24-hour switch are shared. Clock lettering scales within the dial. Font size does not change other desktop applications. The theme's reduced motion, effects and low power options in `settings.json` take precedence over widget animation. A stationary dial still updates once a second.

Positions, sizes, locks, last note, visibility and tuning are saved in `~/.local/state/frieren-desktop/widgets.json`. Default layout targets a single 1920×1080 display. Geometry is clamped to the available area below the dock.

## Working in the journal

Open the journal and click straight into the text. It is a Markdown source editor with inline styling for headings, bold text, inline code and task lists. It preserves other Markdown as text. The first note is a blank handoff for the StockFlow AI Java backend. No project history has been inferred. The heading and all sections are ordinary editable text.

- **New** and **Rename** open a name field. Enter confirms and Escape cancels. Names are Markdown filenames. Changing the filename leaves the project heading and contents alone.
- The left and right arrows cycle through notes in alphabetical order.
- **+ Task** adds a task in the checklist. Click the checkbox marker or use Ctrl+Enter on its line to toggle it.
- **Ctrl+S** saves immediately. Changes save automatically after 420 ms of inactivity, after about three seconds of continuous typing and when hiding or leaving the editor.
- **Delete** asks for confirmation and moves the file into a dated directory in the journal's hidden `.trash/` folder. Move the file back to recover it. Removing the last note starts a new blank adventure.

Notes are local UTF-8 Markdown files under `~/Documents/Obsidian Vault/Adventurer's Journal/`. Open the same note in Neovim with:

```sh
nvim "$HOME/Documents/Obsidian Vault/Adventurer's Journal/StockFlow AI.md"
```

The widget watches that folder for external edits. A detected conflict saves your unsaved buffer in a separate `Recovered … .md` file instead of overwriting the external version. Avoid editing a note in two editors simultaneously. If the panel cannot flush an edit on shutdown it attempts a recovery file in `~/.local/state/frieren-desktop/unsaved-*.md`. No cloud service, project scanner or application server is involved. Any independent Obsidian sync settings still apply to files in your vault.

## Clock and rendering

The clock follows the OS local timezone and shows seconds, weekday, date and local zone. The phase indicator uses a mean lunar cycle, an illustration rather than an astronomical ephemeris. Its reference is the [NASA 2000 January 6 new moon](https://eclipse.gsfc.nasa.gov/phase/phases1901.html) and [mean synodic month](https://eclipse.gsfc.nasa.gov/phase/phasecat.html). Phase and illumination are approximate. It needs no network connection.

The GTK 3 widgets use the panel's i3 IPC listener. X11 desktop windows are unmanaged, lowered and shaped to the artwork. They do not request struts. An explicit editor click transfers input focus without a keyboard grab. The dock continues to use the existing native tray helper. Rebuild the helper with `scripts/build` after an ABI change. Glass uses an RGBA visual if a compositor is present. Otherwise a worker caches the feh image at `~/Pictures/Wallpapers/frierenwallpaper.jpg` with the same centered fill crop. The cache in `~/.cache/frieren-desktop/` uses about 8 MiB of disk at 1080p. ImageMagick runs only on cache misses. Each widget reads its own rectangle into the frame buffer and immediately unmaps the file. Hiding the widgets releases the frames and clock dial. Tune controls are created on demand. No desktop screenshots or new compositor are required. The wallpaper fallback refreshes at panel startup.

## Disable and recovery

`frieren --widgets-off` disables the widgets persistently while keeping the Frieren panel and notes. `frieren --widgets-on` enables them. Super+U controls normal visibility when enabled. The disable marker is `~/.local/state/frieren-desktop/widgets.disabled`. The original pre-widget backup is `~/.local/state/frieren-desktop/widgets-backup-20261220-055412/`. The full `frieren --restore` command returns to the pre-Frieren desktop, not just the previous widget settings. Neither operation deletes notes.

## Tests

From `~/.config/frieren-desktop`, run `python tests/widgets_check.py -v`, `python tests/check.py -v` and `python tests/widgets_check.py --bench`. The journal tests use temporary directories and a GTK text buffer. `scripts/render-widgets` regenerates previews without reading your private journal content.

In the offscreen clock benchmark, the default animation at 13 fps took 1.06 ms median per frame and 2.46% of one CPU core. The seconds-only setting took 0.49% of a core. The standalone test process used 66.8–67.6 MiB RSS including Python and GTK, not the incremental memory of the running dock. The timer is removed when hidden. Live X11 pointer movement, focus, stacking, rendering and actual resource use could not be measured from the restricted session.

Check the live result on an empty workspace by dragging, resizing and locking each artifact, switching away and returning, typing in a throwaway note and reopening it. Test Super+U twice. `frieren --verify` checks the panel and screen mode. Startup errors are logged in `~/.local/state/frieren-desktop/panel.log` when using `frieren --refresh`.

### Memory comparison

Run `python tests/ram.py` to measure the isolated Cairo rendering path with the non-composited wallpaper fallback and default widget dimensions. Median process RSS from three fresh runs was 77.04 MiB before and 68.07 MiB after with the frames visible, 77.04 MiB before and 65.82 MiB after hiding. The test measures retained memory, including shared Python and GTK libraries. It excludes live X11 windows, the note editor, temporary ImageMagick memory and other desktop services. The live panel's RSS is available from `frieren --verify`.

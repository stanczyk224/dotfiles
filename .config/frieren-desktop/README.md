# Frieren — Arcane Desktop

A reversible GTK 3 / X11 profile for Stanczyk’s EndeavourOS desktop. The project lives in `~/.config/frieren-desktop`. Its entry point is `~/.local/bin/frieren`.

![Sword demonstration with example numbers](previews/sword.gif)

## Desktop widgets

[Widget guide, controls and storage](WIDGETS.md) · [Layout preview](previews/widgets.png)

Run `frieren --refresh` after this update. Switch to an empty workspace with Super+Shift+N. Super+U toggles the Astral Watch and Adventurer’s Journal. Use `frieren --widgets-off` to disable both without affecting the rest of this profile and `frieren --widgets-on` to re-enable them.

## Try it

Run the commands in your existing i3 session.

| Command | Behavior |
|---|---|
| `frieren --check` | Report local tools and missing custom commands. |
| `frieren --preview` | Open the interactive panel below Polybar. Right-click the preview strip to exit. No dock reservation, tray ownership, compositor launch or profile changes. Applications, workspace switches and control actions are **live**. |
| `frieren` | Back up, validate and activate the profile. If already active, restart the dock with your updated settings. |
| `frieren --refresh` | Validate the active files, restart only the panel, reload i3 and Dunst and verify the dock. |
| `frieren --refresh --test-live` | Refresh and test the installed Super+Shift+D shortcut twice on an idle X11 desktop. Save the two window captures locally. |
| `frieren --verify` | Query the live i3 tree and X properties, print the dock reservation, selected workspace, panel memory and display mode. |
| `frieren --restore` | Back up current profile edits, restore the originals, stop the dock and bring back Polybar. |

First installation starts inactive. This update preserves the current profile selection. If your shell has an old command cache, use `~/.local/bin/frieren`. Close the preview before activating. New GTK and Kitty windows pick up the settings on launch. Some existing applications need to be reopened. The panel never changes the display mode or wallpaper. The previous Ctrl+Alt+O launcher is independent.

## Controls

| Artifact | Interaction |
|---|---|
| Star Archive | Click the book or press Super+Shift+D. Press the shortcut again to dismiss it. Type to filter commands and installed applications by name. Use Up, Down, Tab or Page Up/Down. Click an entry or press Enter. Escape or a click outside closes the book. |
| Sword | Hover over the scabbard or grip. The hilt moves and a clipped blade exposes CPU, RAM and filesystem usage. Ten small engravings represent each percentage. Gold light indicates 85% or higher. The entire revealed blade stays interactive. Click for btop in Kitty. |
| Seals | Left to right, workspaces 1–13, then up to eight higher numbered occupied workspaces. Cyan shows focus, gold shows occupancy, muted silver marks empty spaces. The first six retain your existing icon names. |
| Crystals | Left to right, network, Bluetooth, audio, notifications, media and power. Hover, then move down to a row and click. Wi-Fi toggles the radio. Connections opens the NetworkManager editor. Bluetooth opens Blueman or switches the adapter. Audio uses WirePlumber. Media uses the active playerctl player. The last crystal delegates to your existing power menu and lock command. |
| Clock | Local time. Click to show this month and today's date. Click the arrows to change months. Move away to dismiss. No external calendar provider was detected or connected. |
| Tray | The right edge hosts XEmbed icons including compatible Blueman applet builds. It never steals an existing tray selection. Icons share a centerline and 8-pixel gaps. Use the frame arrows to expose additional icons when the tray is full. Preview leaves tray ownership untouched. |

The grimoire found all 13 commands at audit time. It checks executability on opening and skips missing ones. It launches `stanczyk`, `dev`, `stockflow`, `dashboard`, `network`, `study`, `music`, `hackerman` and `rice` directly. It uses Kitty for interactive `sable`, `morning` and a 25-minute `focus 25` session. The separate workspace tool `restore --menu` opens its snapshot browser. **Use `frieren --restore` to undo the desktop profile.** Existing scripts and keyboard commands stay in place.

![Open grimoire](previews/grimoire.png)

![Tray layouts with local Qogir sample icons](previews/tray.png)

### Integration update

Run `frieren --refresh --test-live` in an unlocked i3 session while no other launcher, modal dialog or fullscreen app is open. Release the keys after you run it. This checks the loaded binding before using XTest to send Super+Shift+D twice. It uses scrot to capture just the titled panel and book X windows in `~/.local/state/frieren-desktop/live-*/`. No applications are launched by this test. Use `frieren --refresh` for a reload without key simulation or captures. The test requires libXtst, xprop and scrot. Hover controls, app-specific menus and native XEmbed interactions still need visual inspection. Existing clients may need reopening for GTK CSS changes. Third-party apps that paint their own menus keep their styles.

The pre-update snapshot is `~/.local/state/frieren-desktop/integration-20261220-053302/`. The original pre-activation snapshot is intact. The active restore pointer uses a copy extended with the two workspace menu themes.

## Settings and effects

Edit `settings.json` here, then run `frieren` again while active. Keep JSON booleans lowercase.

- `reduced_motion` makes opening, sheathing, card movement and rune transitions immediate and suppresses optional movement.
- `effects` controls particles, load light, ring movement and eligibility for the compositor. Set it to false for simpler rendering.
- `low_power` caps transitions near 30 fps and disables optional work including the particle loop. Normal transitions target approximately 60 fps on your 120 Hz display.
- `window_fades` defaults to false. To animate window and notification entry and exit, set it to true with effects enabled and both reduced motion and low power off. The active panel starts its own Picom XRender instance only if the X screen has no compositor. No shadows or blur. Existing compositors are left alone. i3 handles geometry and fullscreen. It does not animate window layouts. Picom fades are optional and unverified in the live session.
- `disk` selects a mounted path, initially `/`.

## Implementation

- `app/panel.py` draws a 52-pixel GTK dock on the 1920 × 1080 display. It uses pointer events and bounded animation timers. The main dock yields to i3 fullscreen windows. The preview uses a temporary popup. The grimoire acquires input only while open.
- `app/tray.c` sets X11 dock struts and hosts legacy tray clients using GTK sockets and the XEmbed tray protocol. Rebuild the included local shared library with `scripts/build` after a GTK ABI change. No separate tray daemon.
- `app/system.py` subscribes to workspace, window and shutdown events via a Unix socket. A separate connection reads the tree on relevant changes. One-second psutil sampling supplies CPU, RAM and filesystem usage. Controls run bounded background queries when opened or used. A disconnected i3 listener retries every three seconds. Installed applications come from GIO. If no Qt theme has been selected, applications launched from the grimoire can use the detected Qt 6 GTK platform theme plugin. No global Qt override.
- `assets/atelier.py` and `assets/pages.py` are the editable Cairo artwork. The scabbard, blade and handle are separate cached layers. Animated highlights and moving particles render over them. `scripts/render` regenerates transparent SVG layers, previews and the 1920 × 1080 lock ward. `scripts/animate` uses ffmpeg to export the sword GIF. The previews use example readings.
- `style/` contains restrained Kitty, GTK, panel, Rofi and optional Picom styles. `scripts/manage.py` stages and validates profile changes. The panel uses a PID file and advisory lock to prevent duplicates.
- `~/.config/i3/config` adds Super+U for the widgets and changes Super+Shift+D from the Stanczyk command to a Grimoire toggle. The panel subscribes to the dedicated frieren-grimoire i3 IPC tick. The original command is still in the book. Wallpaper restoration uses feh with fallback to `~/Pictures/Wallpapers/frierenwallpaper.jpg`. The existing HDMI-1 120 Hz script, user projects, Neovim, Zsh, Starship and workspace scripts are untouched. Kitty keeps `wall.jpg`, cscaled, the original tint and opacity. An existing malformed Kitty startup_session path was left alone. Panel-owned Kitty commands use `--session=none`.

## Dependencies and recovery

The audit found i3-wm 4.25.1, GTK 3.24.52, python-gobject, python-cairo, python-psutil, libX11, GCC, pkg-config, DejaVu fonts, Polybar 3.7.2, Kitty, btop, i3lock, xss-lock, rofi, Dunst, blueman, BlueZ, NetworkManager, nm-connection-editor, wpctl, pavucontrol, playerctl, xprop, xrandr and optional Picom 13. Services still need to be running for their controls. No packages were installed. The target is the audited single-screen X11 configuration. No Wayland support or automatic multi-monitor hotplug layout.

The initial read-only baseline is under `~/.local/state/frieren-desktop/audit-20261220-051512/`. Every activation from the original profile creates a new `before-*` tree there. `active` stores the exact backup directory. Before restoration, `before-restore-*` preserves all current edits. These snapshots are private. Keep them until after restoration.

Files relative to `~/.config` included in activation and restoration:

- `i3/config` and `i3/scripts/blur-lock`
- `kitty/kitty.conf` and `dunst/dunstrc`
- `gtk-3.0/settings.ini` and `gtk-3.0/gtk.css`
- `rofi/rofidmenu.rasi` and `rofi/powermenu.rasi`
- `dev-workspace/rofi/center.rasi` and `dev-workspace/rofi/menu.rasi`

The original Polybar config is never rewritten. Activation requires live X and i3 access and validates a staged config with `i3 -C`. It stops the current user's main Polybar, starts the dock and waits for an i3 snapshot. Failure triggers rollback. Output from managed startup goes to `~/.local/state/frieren-desktop/panel.log`. If the panel becomes inaccessible, press Super+Return and run `~/.local/bin/frieren --restore`. From a text console, the same command can restore files offline. Start a new i3 session to apply them. If the restore command itself is unavailable, copy only the ten originals from the backup named in `active` into their matching paths, preserving executable modes. The backup's `new/` subdirectory contains the staged theme.

## Validation and measurements

From `~/.config/frieren-desktop` run `python tests/check.py -v` and `python tests/bench.py`. The tests use isolated profile copies and simulated session endpoints. They cover the 101 sword positions, workspace and crystal targeting, i3 message framing, occupied/fullscreen state, application filtering, launch command construction, calendars, rendering, all bindings, byte-exact restore and rollback on simulated startup failure. The native tray compiled and linked locally. Kitty parsed the staged theme and retained its image layout.

The benchmark uses the local Intel i5-9400 and Cairo image surfaces. It measures a five-second idle sample and three seconds per active mode. CPU is the process share of one logical core. RSS includes Python and GTK libraries. The first frame includes cold drawing. See `tests/results.txt`.

| Mode | Render rate | Median draw | 95th percentile | CPU | RSS |
|---|---:|---:|---:|---:|---:|
| Idle clock | 1 Hz | 0.69 ms | 7.74 ms | 0.24% | 61.6 MiB |
| Extended sword | 60 fps | 1.15 ms | 1.53 ms | 7.48% | 67.3 MiB |
| Low power transition test | 30 fps | 0.78 ms | 1.20 ms | 2.83% | 67.3 MiB |

These measurements exclude X11 presentation, the compositor, services and live input latency. The sandbox rejected connections to the X server and i3 IPC. There was no Xvfb or Xephyr. The profile was already active when the integration update was prepared. The earlier screenshot showed three native icons to the right of the gold frame. This build still needs a live reload in the user session.

**Live verification** — Preview the sword, enter and leave its blade, test book search and Escape, and check the calendar. After activation run `frieren --verify`. Check that the dock reserves one strip, Blueman remains available, the audio controls reflect changes, and Super+F fullscreen hides the dock. Confirm the active refresh line is still 120 Hz. Check lock and unlock from a local session and verify Dunst with `notify-send 'Arcane desktop' 'Notification test'`. Use `frieren --restore` to return to the saved desktop.
## Frieren live wallpaper on i3/X11

Ctrl+Alt+V cycles videos. Ctrl+Alt+B returns to static. Ctrl+Alt+W opens Skwd-wall v2. Select a static image there to apply it with feh and disable live mode. The Grimoire includes playback controls. The Media crystal offers toggle and next below the player controls.

Use `frieren-video list` to see MP4, WebM, MKV and GIF files under `~/Pictures/Wallpapers/Videos`. Use `next` or `previous` to cycle, `start` to reload the selection, `stop` for static, and `toggle` to switch modes. `pause` saves a manual hold across logins and wallpaper changes. `resume` clears it. `status` shows the selection, hold and renderer state. Add `--notify` to status for a notification.

i3 runs `frieren-video restore` once at login. feh paints the saved background first, falling back to the previous feh fill command or `~/Pictures/Wallpapers/frierenwallpaper.jpg`. Keep that file readable. State lives in `~/.local/state/frieren-video/settings.json`. The old numeric index imports the selection only. Live mode defaults off without a saved enable flag. A missing video disables live mode.

While live, next and previous wake the service to replace the file via mpv IPC. The window and decoder process stay alive and feh is skipped. A new stream still needs time to initialize. The first switch from an older service performs one full restart. Playback uses display-resample without interpolation for 60 fps video on the 120 Hz display. The player leaves the X11 cursor alone. i3 suppresses startup feedback for the noninteractive theme helper.

The CLI imports the X11 environment into the systemd user manager. i3 owns startup, so leave the unit disabled at boot. The service owns xwinwrap and mpv together. It passes %WID through a shell argument, uses OpenGL/EGL and automatic hardware decoding, and controls pause through `$XDG_RUNTIME_DIR/frieren-video/mpv.sock` inside a private directory. i3 window and workspace events trigger tree checks. Tiled, floating and fullscreen apps on the focused workspace pause playback. Empty workspaces resume at the same position. Super+L and xss-lock use blur-lock, which holds a file lock while i3lock runs. Launching i3lock directly bypasses this hook.

For a static-only desktop check `frieren-video status`, then `journalctl --user -u frieren-video.service -b`. A terminal itself triggers automatic pause. Switch to an empty workspace to see motion. Check mpv's hardware decoding line in the journal and inspect `vainfo` if decoding falls back to software. To inspect dropped frames use `echo '{"command":["get_property","frame-drop-count"]}' | socat - UNIX-CONNECT:"$XDG_RUNTIME_DIR/frieren-video/mpv.sock"`. Compare `systemd-cgtop --user` or process CPU readings while playing and paused. Run `frieren-video start` after correcting renderer problems. Stop targets only wallpaper services.


## Arcane Soundscape

Open **Audio crystal → Sound settings** or search for **Arcane Sound Settings** in the Grimoire. **Ctrl+Alt+S** toggles all desktop effects. Escape closes the settings window. The default is enabled at 35%. Volume affects these effects alone. Each Preview button cycles through its category, including disabled categories for auditioning. Master mute and zero volume silence previews.

The panel saves choices to `~/.config/frieren-desktop/sound-settings.json`. Each category has its own switch.

| Category | Cue |
| --- | --- |
| Hover / Selection | Tiny tick on icon entry and a crystal click on selection |
| Workspaces | Five pitches follow focused workspace changes |
| Grimoire | Leather impact, rustling paper and a fading harmonic on opening and closing |
| Sword | Draw and sheath follow changes in animation direction. Reduced motion skips these cues |
| Crystals | Six pitches for the six panel crystals on click |
| Menus | Short rising and falling air sounds on card and widget settings transitions |
| Wallpaper | start.wav after playback loads or a static image is applied |
| Notifications / Errors | Normal Dunst bells and a low tone for critical alerts, failed launches or journal writes |
| Success | Checking off journal tasks, changing widget locks and enabling effects |
| Login & logout | A short ascending motif once per session and a descending phrase on Power menu logout |

The GTK panel hosts one audio worker. It preloads 26 mono 48 kHz WAVs into anonymous memory files and sends them through libcanberra's Pulse driver to pipewire-pulse. It follows the default output without changing system volume or Bluetooth profiles. Three cancellable voices, a bounded queue, stale-event rejection and category cooldowns limit overlap. The panel uses existing i3 events. No hover starts a process. The notification hook sends only fixed event names and ignores Frieren's own popups and volume alerts. The normal logout menu allows 700 ms before exit. Direct i3 exit can truncate audio.

The original cues are synthesized from scratch with damped oscillators, modal partials and filtered noise. The local Wallpaper and Stockflow cues use converted copies of Music/start.mp3 and Music/water.wav. Ctrl+Alt+O launches Stockflow with the water cue. The original wind.wav remains available. Regenerate with `~/.config/frieren-desktop/scripts/forge-sounds`. Run `python ~/.config/frieren-desktop/tests/sounds_check.py` for offline checks. The null driver benchmark measures software dispatch only.

After installing, run `frieren --refresh` from the active X11 session or log in again. Restart an already-running wallpaper worker with `frieren-video start` only if live mode is enabled. If silent, check master mute, category switches, `pactl info`, `systemctl --user status pipewire-pulse`, and the libcanberra Pulse driver. Test the menu with `i3-msg -t send_tick frieren-sound-settings`. For missing bells check Dunst's pause state and reload its rules with `dunstctl reload`.

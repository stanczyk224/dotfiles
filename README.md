# EndeavourOS · Frieren Arcane Desktop

An i3/X11 desktop with a GTK 3 dock, clock, journal, animated launcher, Rofi, Dunst, Kitty, Zsh, Starship and Neovim. The active profile overlays Kitty's BlackMetal palette. Tokyo Night remains available in Kitty as `tokyo-night.conf` and in Neovim. See the [desktop guide](.config/frieren-desktop/README.md), [widget controls](.config/frieren-desktop/WIDGETS.md) and [workspace commands](.local/lib/dev-workspace/README.md).

![Example clock and journal](.config/frieren-desktop/previews/widgets.png)

## Desktop profiles

Run `dark` for the black desktop, `frieren` for the Arcane desktop, or `desktop-toggle` to switch. Super+Shift+T also toggles. Move to the top pixel to reveal the Dark status bar. It overlays windows until the pointer leaves.

The installer builds the X11 bar with Cairo and generates the Frieren sound files locally. It sets up the links listed in `.config/desktop-profiles/links` and keeps the current selection on reinstall. Fresh installs start in Frieren. Files listed in the link map use their original repository locations for Frieren. Dark overrides live under `.config/desktop-profiles/dark/`. Keep the generated links intact when editing settings.

For live wallpapers install `xwinwrap-git` and place videos in `~/Pictures/Wallpapers/Videos`. Run `frieren-video start` in Frieren. Keep the user service disabled at boot so the selected profile controls it.

## Restore on a fresh EndeavourOS installation

Use a regular account from a text console before starting i3. Review scripts and package lists first. The package list includes optional launcher applications and development tools. Omit unused applications if desired.

```sh
git clone https://github.com/stanczyk224/dotfiles.git
cd dotfiles
sudo pacman -Syu --needed - < packages.txt
yay -S --needed - < aur-packages.txt
pipx install ascii-earth==1.2.1
```

Copy the private `private-art/` directory from the backup into this checkout, preserving hidden files. If using the companion archive, run `tar -xf /path/to/desktop-art.tar` here. These ten files are listed in [art.txt](art.txt). Without them the wallpaper, Fastfetch anime, Kitty background and spell icons may be missing. Qogir, Arc and fonts come from distribution packages.

```sh
./install.sh --dry-run
./install.sh
```

The installer builds the tray in a temporary directory, translates home paths, and saves replaced files and links under `~/.local/state/dotfiles-backups/` before writing. It rejects symlinked parent directories, replaces individual files atomically, skips identical files and leaves unrelated files alone. To recover, inspect the printed backup and copy desired entries back to their matching home paths. New files have no previous version. A rerun reapplies the saved profile, including widget preferences.

Before login, adapt `~/.screenlayout/monitor.sh` (HDMI-1, 1920×1080 at 120 Hz) and `~/.config/dev-workspace/settings.conf`. The original Frieren Kitty startup_session line in `~/.config/desktop-profiles/frieren/kitty.conf` contains a space in “sessio n”. Correct it to `stockflow.kitty-session` if using that project layout. Set Zsh with `chsh -s /usr/bin/zsh` if desired. Start an i3 session and check `~/.local/bin/frieren --check`. Super+Shift+D opens the grimoire and Super+U toggles widgets. `frieren --restore` returns to the saved Polybar profile. The installer does not start services or reload the desktop.

Run `:Lazy restore` in Neovim to use lazy-lock.json. Use `:MasonInstall bash-language-server java-debug-adapter java-test json-lsp lua-language-server shfmt stylua yaml-language-server`. For Java, unpack Eclipse JDT LS (original version 1.64.0-202612071418) into ~/.local/share/jdtls and supply lombok.jar there. Install Codex separately if used. Personal projects, assistant profiles, database credentials, accounts, browser data and journal entries stay local.

## Refresh the backup

Run from a dedicated checkout with Frieren active. Review local edits first. The script replaces managed checkout files, including local artwork. It does not delete stale paths, stage files, commit or push.

```sh
git status --short
./backup.sh --dry-run
./backup.sh
git diff
git ls-files --others --exclude-standard
```

[files.txt](files.txt) lists approved regular paths. Add new configurations individually after checking their contents. The helper also handles three system links, widget preferences and the ten original Polybar profile files. Keep private-art outside Git and copy it separately to trusted storage. Inspect all changes including new files before staging and review `git diff --cached` before committing. Pattern checks cannot identify every secret.

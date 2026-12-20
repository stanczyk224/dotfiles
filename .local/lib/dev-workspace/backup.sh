: "${state:?}"
backups="$state/backups"
backup() {
    "$HOME/.local/bin/restore" --backup | tail -n 1
}
restore() (
    local selected="$1"
    [[ $selected =~ ^[0-9]{4}-[0-9-]+_[0-9-]+(-[a-zA-Z0-9]+)?$ ]]
    cd "$backups/$selected" || exit 1
    sha256sum --check --status SHA256SUMS
    local check
    check=$(mktemp "$state/check.XXXXXX")
    trap 'rm -f -- "$check"' EXIT
    tar -xOf files.tar .config/i3/config > "$check"
    i3 -C -c "$check" >/dev/null 2>&1
    # Legacy archives remain local. Protect the current files before replacing.
    backup
    if [[ -e "$HOME/.config/.git" || -f "$HOME/.git/HEAD" || -f "$HOME/.git" ]]; then
        echo "Обнаружен репозиторий конфигураций." >&2
        return 1
    fi
    tar -xf files.tar -C "$HOME" --no-same-owner
)

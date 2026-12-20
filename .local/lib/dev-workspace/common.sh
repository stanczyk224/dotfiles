set -euo pipefail
shopt -s inherit_errexit
umask 077
lib="$HOME/.local/lib/dev-workspace"
cfg="$HOME/.config/dev-workspace"
state="$HOME/.local/state/dev-workspace"
export PATH="$HOME/.local/bin:$PATH"
: "${lib:?}" "${state:?}"
source "$cfg/settings.conf"

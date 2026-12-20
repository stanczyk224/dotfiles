# History
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000

setopt SHARE_HISTORY
setopt HIST_IGNORE_DUPS
setopt AUTO_CD

# Completion
autoload -Uz compinit
compinit

# Autosuggestions
source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh

# Starship
eval "$(starship init zsh)"

# Syntax highlighting

source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
[[ ~/.config/desktop-profiles/current -ef ~/.config/desktop-profiles/dark ]] || fastfetch

# >>> Codex installer >>>
export PATH="/home/stanczyk/.local/bin:$PATH"
# <<< Codex installer <<<

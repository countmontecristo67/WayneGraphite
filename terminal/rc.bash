# Only the WayneGraphite Glass profile uses this interactive startup file.
[[ -r ~/.bashrc ]] && source ~/.bashrc
[[ $- == *i* && -t 1 && $TERM != dumb ]] || return
if [[ -r /usr/lib/git-core/git-sh-prompt ]]; then
    source /usr/lib/git-core/git-sh-prompt
fi
__graphite_branch() {
    if declare -F __git_ps1 >/dev/null; then
        __git_ps1 '  ⎇  %s' 2>/dev/null
    fi
}
__graphite_status() {
    local status=$?
    ((status == 0)) || printf ' × %d' "$status"
}
PS1='\[\e[38;2;242;159;145m\]$(__graphite_status)\[\e[38;2;154;184;177m\]${debian_chroot:+($debian_chroot)}\u\[\e[38;2;107;129;128m\]  /  \[\e[1;38;2;223;233;229m\]\w\[\e[0;38;2;159;188;211m\]$(__graphite_branch)\n\[\e[1;38;2;175;216;198m\]❯\[\e[0m\] '
# Optional custom 72-column artwork.
__graphite_greeting() {
    local cols=${COLUMNS:-80} rows=${LINES:-24} cfg="$HOME/.config/graphite/fetch.jsonc"
    local line pad info oss desktop kernel mem uptime
    local -a stats
    (( rows >= 12 && cols >= 44 )) || return 0
    if (( cols >= 119 && rows >= 19 )); then
        printf '\n'
        /usr/bin/fastfetch --config "$cfg" --logo-padding-left "$(( (cols-115)/2 ))" 2>/dev/null
        printf '\n'
    elif (( cols >= 72 && rows >= 18 )); then
        pad=$(( (cols-72)/2 ))
        (( rows < 20 )) || printf '\n'
        printf '\033[38;2;199;219;213m'
        while IFS= read -r line; do
            printf '%*s%s\n' "$pad" '' "$line"
        done < "$HOME/.config/graphite/logo.txt"
        printf '\033[0m'
        if (( rows >= 22 )); then
            mapfile -t stats < <(/usr/bin/fastfetch --config "$cfg" --logo none --pipe true 2>/dev/null)
            if (( ${#stats[@]} >= 6 )); then
                oss=${stats[1]:10}; kernel=${stats[2]:10}; desktop=${stats[3]:10}
                mem=${stats[4]:10}; uptime=${stats[5]:10}
                printf '\n'
                info="W A Y N E G R A P H I T E   ·   $oss   ·   $desktop"
                (( ${#info} <= cols )) || info="W A Y N E G R A P H I T E   ·   $oss"
                printf '%*s\033[1;38;2;174;209;199m%.*s\033[0m\n' "$(( (cols-${#info})/2 ))" '' "$cols" "$info"
                info="$kernel   ·   $mem   ·   $uptime"
                (( ${#info} <= cols )) || info="$kernel   ·   $mem"
                printf '%*s\033[38;2;170;185;186m%.*s\033[0m\n' "$(( (cols-${#info})/2 ))" '' "$cols" "$info"
            fi
        fi
        (( rows < 19 )) || printf '\n'
    else
        /usr/bin/fastfetch --config "$cfg" --logo none 2>/dev/null
    fi
}
if [[ -x /usr/bin/fastfetch && -r ~/.config/graphite/logo.txt ]]; then
    __graphite_greeting
fi
unset -f __graphite_greeting

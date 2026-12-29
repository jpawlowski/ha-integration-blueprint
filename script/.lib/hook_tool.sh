#!/usr/bin/env bash
# Finds the project's own copy of a tool for the commands in .pre-commit-config.yaml.
# A git hook inherits no `mise env`, so what comes first on PATH can be another release, or a mise shim that has no
# version in this checkout and only fails. Works from the repository root and, unlike output.sh, in macOS's bash 3.2.

# Print the first copy of tool $1 on PATH that is no mise shim.
_tool_on_path() {
    local candidate
    while IFS= read -r candidate; do
        if [[ -n $candidate && $candidate != */shims/* ]]; then
            printf '%s' "$candidate"
            return 0
        fi
    done <<<"$(type -aP "$1")"
    return 1
}

_mise_has() {
    command -v mise >/dev/null 2>&1 && mise which "$1" >/dev/null 2>&1
}

# run_venv_tool TOOL ARGS... — a tool bootstrap installs into the venv. Without one anywhere the commit goes through.
run_venv_tool() {
    local tool=$1 found
    shift
    if [[ -x .local/ha-venv/bin/$tool ]]; then
        ".local/ha-venv/bin/$tool" "$@"
    elif _mise_has "$tool"; then
        mise exec -- "$tool" "$@"
    elif found="$(_tool_on_path "$tool")"; then
        "$found" "$@"
    else
        echo "⚠️  Skipping $tool (venv not ready)"
    fi
}

# run_mise_tool TOOL ARGS... — a tool mise.toml pins. When mise cannot resolve it and PATH has none, mise exec
# installs it or says why it cannot.
run_mise_tool() {
    local tool=$1 found
    shift
    if _mise_has "$tool"; then
        mise exec -- "$tool" "$@"
    elif found="$(_tool_on_path "$tool")"; then
        "$found" "$@"
    elif command -v mise >/dev/null 2>&1; then
        mise exec -- "$tool" "$@"
    else
        echo "⚠️  Skipping $tool (toolchain not ready)"
    fi
}

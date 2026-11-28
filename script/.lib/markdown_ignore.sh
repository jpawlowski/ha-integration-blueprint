#!/bin/bash

# script/.lib/markdown_ignore.sh: The project's own Markdown ignores, for Prettier and markdownlint-cli2
#
# .prettierignore and .markdownlint-cli2.jsonc belong to the blueprint and are replaced by every template sync.
# A project lists the Markdown it keeps away from both tools in .config/markdown-ignore instead, which the sync
# leaves alone: one gitignore-style pattern per line, `#` comments, no negation.
#
# Usage:
#   source script/.lib/markdown_ignore.sh
#   prettier --write ... "${MARKDOWN_PRETTIER_IGNORE[@]}"
#   markdownlint-cli2 ... "${MARKDOWN_LINT_IGNORE[@]}"
#   markdown_ignore_filter "$@"; prettier --write "${MARKDOWN_FILES[@]}"   # for a hook that passes file names

MARKDOWN_IGNORE_FILE=".config/markdown-ignore"

# Exclusion globs, not --ignore-path: Prettier resolves an ignore file's patterns against the file's own directory.
MARKDOWN_PRETTIER_IGNORE=()
MARKDOWN_LINT_IGNORE=()

if [[ -f $MARKDOWN_IGNORE_FILE ]]; then
    while IFS= read -r _mi_line || [[ -n $_mi_line ]]; do
        _mi_line="${_mi_line%%[[:space:]]}"
        [[ -z $_mi_line || $_mi_line == \#* ]] && continue
        if [[ $_mi_line == !* ]]; then
            echo "⚠️  $MARKDOWN_IGNORE_FILE: negation is not supported, skipping: $_mi_line" >&2
            continue
        fi
        _mi_line="${_mi_line#/}"
        [[ $_mi_line == */ ]] && _mi_line="${_mi_line}**"
        [[ ${_mi_line%/\*\*} == */* ]] || _mi_line="**/$_mi_line"
        MARKDOWN_PRETTIER_IGNORE+=("!$_mi_line")
        MARKDOWN_LINT_IGNORE+=("#$_mi_line")
    done <"$MARKDOWN_IGNORE_FILE"
    unset _mi_line
fi

# Keep the file names that no pattern in .config/markdown-ignore matches, in MARKDOWN_FILES. Prettier fails on an
# explicitly named file that an exclusion glob ignores, so a hook that passes file names filters them first.
markdown_ignore_filter() {
    local file glob ignored
    MARKDOWN_FILES=()
    for file in "$@"; do
        ignored=false
        for glob in "${MARKDOWN_PRETTIER_IGNORE[@]}"; do
            glob="${glob#!}"
            # shellcheck disable=SC2053 # the pattern is a glob on purpose
            if [[ $file == $glob || $file == ${glob#\*\*/} ]]; then
                ignored=true
                break
            fi
        done
        $ignored || MARKDOWN_FILES+=("$file")
    done
}

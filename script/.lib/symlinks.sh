#!/usr/bin/env bash

# script/.lib/symlinks.sh: Report a checkout that holds plain files where the repository has symlinks
#
# Git without symlink support writes each link's target into a text file and git status stays clean, so nothing else
# notices. The links are read from the index, which covers one a project adds itself.
#
# Usage:
#   source script/.lib/symlinks.sh
#   report_missing_symlinks   # from the repository root; prints nothing when every link is one, always returns 0

report_missing_symlinks() {
    local link placeholders=()
    while IFS= read -r link; do
        if [[ -f $link && ! -L $link ]]; then
            placeholders+=("$link")
        fi
    done < <(git ls-files -s 2>/dev/null | awk -F'\t' '/^120000 /{print $2}')
    if ((${#placeholders[@]})); then
        echo "This checkout has no symlinks: ${placeholders[*]} should be links and are plain files, so what reads" \
            "them finds nothing. Repair (on Windows, turn on Developer Mode first): git config core.symlinks true &&" \
            "rm ${placeholders[*]} && git checkout -- ${placeholders[*]}"
    fi
}

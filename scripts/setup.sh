#!/usr/bin/env bash
# Build once from the Linux lock, then run local checks on every invocation.
set -euo pipefail
umask 077
unset CDPATH PYTHONHOME PYTHONPATH

cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
prefix="$PWD/.conda/cricintel"

if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    echo "The CricIntel package lock requires Linux x86_64." >&2
    exit 1
fi

# A linked prefix or cache could run another checkout's Python or write outside this one.
for path in .conda .conda/{home,pkgs,envs} "$prefix" "$prefix"/{bin,conda-meta}; do
    if [[ -L "$path" ]]; then
        echo "Refusing linked Conda directory: $path" >&2
        exit 1
    fi
done

for file in environment.yml conda-linux-64.lock conda-linux-64.sha256; do
    if [[ ! -f "$file" || -L "$file" ]]; then
        echo "Expected a regular project file: $file" >&2
        exit 1
    fi
done

# Line 1 binds the exact lock. Each following digest names the archive at
# the same position in the explicit package list. Validate before any download.
mapfile -t specs < <(grep -Ev '^(#|$)' conda-linux-64.lock)
mapfile -t hashes < conda-linux-64.sha256
if [[ "${specs[0]:-}" != @EXPLICIT || ${#specs[@]} -lt 2 ||
      ${#specs[@]} -ne ${#hashes[@]} ||
      "${hashes[0]:-}" != "$(sha256sum conda-linux-64.lock)" ]]; then
    echo "Lock and SHA-256 manifest disagree." >&2
    exit 1
fi

package='^https://conda\.anaconda\.org/conda-forge/(linux-64|noarch)/([A-Za-z0-9_][A-Za-z0-9_.-]*\.conda)#[0-9a-f]{32}$'
for ((i=1; i<${#specs[@]}; i++)); do
    if [[ ! ${specs[i]} =~ $package ]]; then
        echo "Expected an explicit HTTPS conda-forge lock with checksums." >&2
        exit 1
    fi
    files[i]=${BASH_REMATCH[2]}
    digest=${hashes[i]%% *}
    if [[ ! $digest =~ ^[0-9a-f]{64}$ || ${hashes[i]} != "$digest  ${files[i]}" ]]; then
        echo "Invalid SHA-256 entry for ${files[i]}." >&2
        exit 1
    fi
done

if [[ -e "$prefix" ]]; then
    if [[ ! -f "$prefix/conda-meta/history" || -L "$prefix/conda-meta/history" ||
          ! -f "$prefix/bin/python" || ! -x "$prefix/bin/python" ]]; then
        echo "Incomplete Conda environment at $prefix. Inspect it before retrying." >&2
        exit 1
    fi
    echo "Checking existing environment at $prefix"
else
    conda_exe="$(type -P conda)" || {
        echo "Add the Miniconda condabin directory to PATH and retry." >&2
        exit 1
    }
    # Keep the native 20 GiB reserve plus 1 GiB for this small environment.
    available_kib=$(df -Pk . | awk 'END {print $4}')
    if [[ ! $available_kib =~ ^[0-9]+$ ]] || (( available_kib < 21 * 1024 * 1024 )); then
        echo "Could not confirm 21 GiB free. Review free space before setup." >&2
        exit 1
    fi

    # Start with a private cache so stale extracted packages cannot be reused.
    (
        cache="$PWD/.conda/pkgs"
        mkdir -p "$cache"
        work=$(mktemp -d "$PWD/.conda/install.XXXXXXXX")
        trap 'rm -r -- "$work"' EXIT
        offline=${CONDA_OFFLINE:-false}
        for ((i=1; i<${#specs[@]}; i++)); do
            file=${files[i]}
            url=${specs[i]%#*}
            if [[ -f "$cache/$file" && ! -L "$cache/$file" ]]; then
                cp -- "$cache/$file" "$work/$file"
            elif [[ -e "$cache/$file" || -L "$cache/$file" ]]; then
                echo "Unsafe package cache entry: $file" >&2
                exit 1
            elif [[ ${offline,,} =~ ^(1|yes|true|on)$ ]]; then
                echo "Offline archive missing: $file" >&2
                exit 1
            else
                curl -q --fail --silent --show-error --proto '=https' --location \
                    --max-redirs 0 --connect-timeout 15 --max-time 180 --retry 2 \
                    --output "$work/$file" "$url"
            fi
            (cd "$work" && sha256sum --check --strict --quiet <<< "${hashes[i]}")
            if [[ ! -e "$cache/$file" ]]; then
                cp -- "$work/$file" "$cache/$file"
            fi
            printf '%s\n' "$url" >> "$work/urls.txt"
        done

        export HOME="$PWD/.conda/home" CONDA_PKGS_DIRS="$work"
        export CONDA_ENVS_PATH="$PWD/.conda/envs" CONDA_AUTO_UPDATE_CONDA=false
        export PYTHONNOUSERSITE=1 CONDA_SSL_VERIFY=true
        mkdir -p "$HOME" "$CONDA_ENVS_PATH"
        # Explicit locks do not carry environment.yml's nodefaults setting.
        "$conda_exe" create --yes --offline --no-default-packages --prefix "$prefix" \
            --override-channels --channel https://conda.anaconda.org/conda-forge \
            --file conda-linux-64.lock
    )
fi

if [[ "$(readlink -f "$prefix/bin/python")" != "$prefix/bin/"* ]]; then
    echo "Expected the interpreter inside $prefix/bin." >&2
    exit 1
fi

"$prefix/bin/python" -I --version
"$prefix/bin/python" -I -m pip --no-cache-dir check
"$prefix/bin/python" -I -m pytest -q tests/test_environment.py

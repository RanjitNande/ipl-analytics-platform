#!/usr/bin/env bash
# Build once from the Linux lock, then run local checks on every invocation.
set -euo pipefail

cd -P "$(dirname "${BASH_SOURCE[0]}")/.."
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

if [[ -e "$prefix" ]]; then
    if [[ ! -f "$prefix/conda-meta/history" || ! -x "$prefix/bin/python" ]]; then
        echo "Incomplete Conda environment at $prefix. Inspect it before retrying." >&2
        exit 1
    fi
    echo "Checking existing environment at $prefix"
else
    conda_exe="$(type -P conda)" || {
        echo "Add the Miniconda condabin directory to PATH and retry." >&2
        exit 1
    }
    # Minimum for environment creation only. Size later workloads separately.
    available_kib=$(df -Pk . | awk 'END {print $4}')
    if (( available_kib < 7 * 1024 * 1024 )); then
        echo "Less than 7 GiB available. Review free space before setup." >&2
        exit 1
    fi

    # Explicit URLs bypass channel selection. Check their origin before downloading.
    channel=https://conda.anaconda.org/conda-forge
    if ! awk -v origin="$channel/" '
        /^#/ || /^$/ { next }
        $0 == "@EXPLICIT" && !header { header = 1; next }
        header && index($0, origin) == 1 {
            file = substr($0, length(origin) + 1)
            if (file ~ /^(linux-64|noarch)\/[A-Za-z0-9_.-]+\.conda#[0-9a-f]{32}$/) {
                builds++
                next
            }
        }
        { exit 1 }
        END { if (!builds) exit 1 }
    ' conda-linux-64.lock; then
        echo "Expected an explicit HTTPS conda-forge lock with checksums." >&2
        exit 1
    fi

    # Scope Conda's registry, cache and auto-update settings to this command.
    (
        export HOME="$PWD/.conda/home" CONDA_PKGS_DIRS="$PWD/.conda/pkgs"
        export CONDA_ENVS_PATH="$PWD/.conda/envs" CONDA_AUTO_UPDATE_CONDA=false
        export PYTHONNOUSERSITE=1
        mkdir -p "$HOME" "$CONDA_PKGS_DIRS" "$CONDA_ENVS_PATH"
        if [[ -z "${CONDA_SSL_VERIFY:-}" && -f /etc/ssl/certs/ca-certificates.crt ]]; then
            export CONDA_SSL_VERIFY=/etc/ssl/certs/ca-certificates.crt
        fi
        # Explicit locks do not carry environment.yml's nodefaults setting.
        "$conda_exe" create --yes --no-default-packages --prefix "$prefix" \
            --override-channels --channel "$channel" \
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

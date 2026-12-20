#!/usr/bin/env bash
# Build once from the Linux lock, then run local checks on every invocation.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
prefix="$PWD/.conda/cricintel"

if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    echo "The CricIntel package lock requires Linux x86_64." >&2
    exit 1
fi

if [[ -e "$prefix" || -L "$prefix" ]]; then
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
    # Allow 1 GiB for creation in addition to the VM's 6 GiB free-space reserve.
    available_kib=$(df -Pk . | awk 'END {print $4}')
    if (( available_kib < 7 * 1024 * 1024 )); then
        echo "Less than 7 GiB available. Review free space before setup." >&2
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
        "$conda_exe" create --yes --no-default-packages --prefix "$prefix" \
            --file conda-linux-64.lock
    )
fi

"$prefix/bin/python" -I --version
"$prefix/bin/python" -I -m pip --no-cache-dir check
"$prefix/bin/python" -I -m pytest -q tests/test_environment.py

#!/usr/bin/env bash
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

# Build and install HemeLB, the geometry tool and the Python tools on
# macOS (Apple Silicon or Intel) or Debian/Ubuntu Linux.
#
# Run with --help for the options. Nothing is installed with sudo except
# system packages from apt.

set -euo pipefail

REPO_URL="https://github.com/lepotatoguy/hemelb.git"
REPO_BRANCH="fix/hemelb-improvements"

PREFIX="$HOME/.local/hemelb"
JOBS=""
ENV_NAME="gmy-tool"
ENV_PREFIX=""
FORCE_ENV=0
INSTALL_SYSTEM_DEPS=1
INSTALL_GMY_TOOL=1
INSTALL_GUI=1
RUN_TESTS=1
CMAKE_EXTRA_ARGS=()

usage() {
    cat <<EOF
Usage: $(basename "$0") [options]

  --prefix DIR        Install HemeLB here (default: $PREFIX)
  --jobs N            Parallel build jobs (default: number of CPUs)
  --env-name NAME     Conda environment for the geometry tool (default: $ENV_NAME)
  --env-prefix DIR    Create the conda environment at DIR instead of by name
  --force-env         Replace an existing conda environment if present
  --cmake-arg ARG     Extra argument forwarded to CMake (may be repeated)
  --no-system-deps    Do not install Homebrew or apt packages
  --no-gmy-tool       Build HemeLB only; skip the geometry and Python tools
  --no-gui            Skip the macOS GUI launcher setup
  --no-tests          Do not run hemelb-tests / ctest after building
  -h, --help          Show this help

Run it from a HemeLB checkout, or from anywhere to clone
$REPO_URL ($REPO_BRANCH) into ./hemelb.
EOF
}

log() { printf '\n==> %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

require_value() {
    if [[ $# -lt 2 || -z "$2" ]]; then
        usage
        die "option $1 requires a value"
    fi
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --prefix) require_value "$@"; PREFIX="$2"; shift 2 ;;
        --prefix=*) PREFIX="${1#*=}"; [[ -n "$PREFIX" ]] || die "--prefix requires a value"; shift ;;
        --jobs) require_value "$@"; JOBS="$2"; shift 2 ;;
        --jobs=*) JOBS="${1#*=}"; [[ -n "$JOBS" ]] || die "--jobs requires a value"; shift ;;
        --env-name) require_value "$@"; ENV_NAME="$2"; shift 2 ;;
        --env-name=*) ENV_NAME="${1#*=}"; [[ -n "$ENV_NAME" ]] || die "--env-name requires a value"; shift ;;
        --env-prefix) require_value "$@"; ENV_PREFIX="$2"; shift 2 ;;
        --env-prefix=*) ENV_PREFIX="${1#*=}"; [[ -n "$ENV_PREFIX" ]] || die "--env-prefix requires a value"; shift ;;
        --cmake-arg) require_value "$@"; CMAKE_EXTRA_ARGS+=("$2"); shift 2 ;;
        --cmake-arg=*) CMAKE_EXTRA_ARGS+=("${1#*=}"); shift ;;
        --force-env) FORCE_ENV=1; shift ;;
        --no-system-deps) INSTALL_SYSTEM_DEPS=0; shift ;;
        --no-gmy-tool) INSTALL_GMY_TOOL=0; shift ;;
        --no-gui) INSTALL_GUI=0; shift ;;
        --no-tests) RUN_TESTS=0; shift ;;
        -h|--help) usage; exit 0 ;;
        *) usage; die "unknown option: $1" ;;
    esac
done

OS="$(uname -s)"
ARCH="$(uname -m)"
case "$OS" in
    Darwin|Linux) ;;
    *) die "unsupported operating system: $OS" ;;
esac

if [[ "$OS" == Linux && "$ARCH" != x86_64 && "$INSTALL_GMY_TOOL" -eq 1 ]]; then
    die "VMTK 1.5 (required by the geometry tool) is only published for x86_64 on Linux (detected $ARCH). Re-run with --no-gmy-tool for a solver-only installation."
fi

if [[ -z "$JOBS" ]]; then
    if [[ "$OS" == Darwin ]]; then JOBS="$(sysctl -n hw.ncpu)"; else JOBS="$(nproc)"; fi
fi
if ! [[ "$JOBS" =~ ^[1-9][0-9]*$ ]]; then
    die "--jobs must be a positive integer, got: $JOBS"
fi

mkdir -p "$(dirname "$PREFIX")"
PREFIX="$(cd "$(dirname "$PREFIX")" && pwd)/$(basename "$PREFIX")"

if [[ -n "$ENV_PREFIX" ]]; then
    # Normalise relative paths so existence checks match `conda env list`.
    mkdir -p "$(dirname "$ENV_PREFIX")"
    ENV_PREFIX="$(cd "$(dirname "$ENV_PREFIX")" && pwd)/$(basename "$ENV_PREFIX")"
fi

run_root() {
    if [[ "$(id -u)" -eq 0 ]]; then "$@"; else sudo "$@"; fi
}

# ---------------------------------------------------------------------------
# Source tree
# ---------------------------------------------------------------------------
find_source() {
    local script_dir
    script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    if [[ -f "$script_dir/../CMakeLists.txt" && -d "$script_dir/../Code" ]]; then
        SRC="$(cd "$script_dir/.." && pwd)"
        return
    fi
    if [[ ! -d hemelb ]]; then
        log "Cloning $REPO_URL ($REPO_BRANCH)"
        git clone --branch "$REPO_BRANCH" "$REPO_URL" hemelb
    fi
    SRC="$(cd hemelb && pwd)"
}

# ---------------------------------------------------------------------------
# System packages
# ---------------------------------------------------------------------------
install_macos_deps() {
    if ! xcode-select -p >/dev/null 2>&1; then
        xcode-select --install || true
        die "Install the Xcode Command Line Tools (a dialog has opened), then rerun this script."
    fi
    if ! command -v brew >/dev/null 2>&1; then
        log "Installing Homebrew"
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
        if [[ -x /opt/homebrew/bin/brew ]]; then
            eval "$(/opt/homebrew/bin/brew shellenv)"
        else
            eval "$(/usr/local/bin/brew shellenv)"
        fi
    fi
    # Avoid triggering multi-hour source upgrades of already-installed tools
    # (especially on Intel macOS where Homebrew no longer ships x86_64 bottles).
    local brew_pkgs=()
    command -v cmake >/dev/null 2>&1 || brew_pkgs+=(cmake)
    command -v git >/dev/null 2>&1 || brew_pkgs+=(git)
    command -v pkg-config >/dev/null 2>&1 || brew_pkgs+=(pkg-config)

    if [[ "$ARCH" == arm64 ]]; then
        if ! command -v mpicxx >/dev/null 2>&1 || ! command -v mpirun >/dev/null 2>&1; then
            brew_pkgs+=(open-mpi)
        fi
        local pkg
        for pkg in boost metis ctemplate; do
            brew list --formula "$pkg" >/dev/null 2>&1 || brew_pkgs+=("$pkg")
        done
    fi

    if [[ ${#brew_pkgs[@]} -gt 0 ]]; then
        log "Installing Homebrew packages: ${brew_pkgs[*]}"
        HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK=1 \
            brew install "${brew_pkgs[@]}"
    fi

    # On Intel macOS, Homebrew dropped x86_64 bottles for open-mpi (which would
    # otherwise compile GCC and Open MPI from source for hours). Install a
    # precompiled conda-forge Open MPI into $PREFIX/openmpi when MPI is absent;
    # Boost, ParMETIS/METIS, TinyXML and CTemplate are built by HemeLB's CMake.
    if [[ "$ARCH" != arm64 ]] && { ! command -v mpicxx >/dev/null 2>&1 || ! command -v mpirun >/dev/null 2>&1; }; then
        find_conda
        local mpi_prefix="$PREFIX/openmpi"
        if [[ ! -x "$mpi_prefix/bin/mpicxx" || ! -x "$mpi_prefix/bin/mpirun" ]]; then
            log "Installing precompiled Open MPI (conda-forge) into $mpi_prefix"
            mkdir -p "$PREFIX"
            conda create -y -p "$mpi_prefix" -c conda-forge --override-channels openmpi
        fi
        mkdir -p "$PREFIX/bin"
        cat > "$PREFIX/bin/mpirun" <<EOF
#!/bin/sh
exec "$mpi_prefix/bin/mpirun" "\$@"
EOF
        cat > "$PREFIX/bin/mpiexec" <<EOF
#!/bin/sh
exec "$mpi_prefix/bin/mpiexec" "\$@"
EOF
        chmod +x "$PREFIX/bin/mpirun" "$PREFIX/bin/mpiexec"
        export PATH="$mpi_prefix/bin:$PATH"
        export OMPI_CC="$(xcrun -f clang)"
        export OMPI_CXX="$(xcrun -f clang++)"
    fi
}

install_linux_deps() {
    if ! command -v apt-get >/dev/null 2>&1; then
        die "Only apt-based distributions are handled automatically. Install a C++20 compiler, CMake >= 3.13, MPI, Boost, TinyXML, ParMETIS, CTemplate and zlib, then rerun with --no-system-deps."
    fi
    log "Installing apt packages"
    run_root apt-get update
    run_root env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        build-essential cmake git curl ca-certificates pkg-config \
        libopenmpi-dev openmpi-bin libboost-dev libtinyxml-dev \
        libparmetis-dev libmetis-dev libctemplate-dev zlib1g-dev \
        libgl1 libglx0 libopengl0 libxt6
}

# ---------------------------------------------------------------------------
# HemeLB core
# ---------------------------------------------------------------------------
build_hemelb() {
    log "Building HemeLB into $PREFIX ($JOBS jobs)"
    mkdir -p "$PREFIX"
    cmake -S "$SRC" -B "$SRC/build" \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="$PREFIX" \
        -DHEMELB_DEPENDENCIES_INSTALL_PREFIX="$PREFIX" \
        -DHEMELB_SUBPROJECT_MAKE_JOBS="$JOBS" \
        ${CMAKE_EXTRA_ARGS[@]+"${CMAKE_EXTRA_ARGS[@]}"}
    cmake --build "$SRC/build" -j "$JOBS"
    [[ -x "$PREFIX/bin/hemelb" ]] || die "build finished but $PREFIX/bin/hemelb is missing"
    if [[ "$RUN_TESTS" -eq 1 ]]; then
        log "Running hemelb-tests"
        "$PREFIX/bin/hemelb-tests"
        if [[ -f "$SRC/build/hemelb-prefix/src/hemelb-build/CTestTestfile.cmake" ]]; then
            log "Running ctest (including MPI checkpoint restart)"
            # checkpoint-restart-mpi tests up to 4 ranks; on small runners (<4
            # cores) Open MPI needs --oversubscribe unless already configured.
            local ctest_mpirun_flags="${MPIRUN_FLAGS:-}"
            if [[ -z "$ctest_mpirun_flags" && "$JOBS" -lt 4 ]]; then
                ctest_mpirun_flags="--oversubscribe"
            fi
            MPIRUN_FLAGS="$ctest_mpirun_flags" \
                ctest --test-dir "$SRC/build/hemelb-prefix/src/hemelb-build" --output-on-failure
        fi
    fi
}

# ---------------------------------------------------------------------------
# Geometry tool and Python tools
# ---------------------------------------------------------------------------
find_conda() {
    if command -v conda >/dev/null 2>&1; then
        CONDA_BASE="$(conda info --base)"
    else
        local candidate
        for candidate in "$HOME/miniforge3" "$HOME/anaconda3" "$HOME/miniconda3"; do
            if [[ -x "$candidate/bin/conda" ]]; then CONDA_BASE="$candidate"; break; fi
        done
    fi
    if [[ -z "${CONDA_BASE:-}" ]]; then
        log "Installing Miniforge (conda) into $HOME/miniforge3"
        local mf_os="$OS"
        if [[ "$OS" == Darwin ]]; then mf_os="MacOSX"; fi
        local latest_url tag
        latest_url="$(curl -fsSLI --retry 5 --retry-connrefused -o /dev/null -w '%{url_effective}' \
            https://github.com/conda-forge/miniforge/releases/latest)"
        tag="${latest_url##*/}"
        [[ -n "$tag" && "$tag" != latest ]] || die "failed to resolve latest Miniforge release tag"
        local installer_name="Miniforge3-$tag-$mf_os-$ARCH.sh"
        local tmpdir
        tmpdir="$(mktemp -d)"
        trap "rm -rf \"$tmpdir\"" EXIT
        local installer_path="$tmpdir/$installer_name"
        local sha_path="$tmpdir/$installer_name.sha256"
        local base_url="https://github.com/conda-forge/miniforge/releases/download/$tag"
        curl -fsSL --retry 5 --retry-connrefused -o "$installer_path" \
            "$base_url/$installer_name"
        curl -fsSL --retry 5 --retry-connrefused -o "$sha_path" \
            "$base_url/$installer_name.sha256"
        local expected_sha actual_sha
        expected_sha="$(awk '{print $1}' "$sha_path")"
        if command -v shasum >/dev/null 2>&1; then
            actual_sha="$(shasum -a 256 "$installer_path" | awk '{print $1}')"
        else
            actual_sha="$(sha256sum "$installer_path" | awk '{print $1}')"
        fi
        [[ "$actual_sha" == "$expected_sha" ]] || die "Miniforge checksum mismatch (expected $expected_sha, got $actual_sha)"
        bash "$installer_path" -b -p "$HOME/miniforge3"
        rm -rf "$tmpdir"
        trap - EXIT
        CONDA_BASE="$HOME/miniforge3"
    fi
    # shellcheck disable=SC1091
    source "$CONDA_BASE/etc/profile.d/conda.sh"
}

conda_env_exists() {
    local target_path
    if [[ -n "$ENV_PREFIX" ]]; then
        target_path="$ENV_PREFIX"
        conda env list | awk '{print $NF}' | grep -Fxq "$target_path"
    else
        conda env list | awk 'NF > 0 && $1 !~ /^#/ {print $1}' | grep -Fxq "$ENV_NAME"
    fi
}

install_gmy_tool() {
    find_conda

    local env_args
    if [[ -n "$ENV_PREFIX" ]]; then env_args=(-p "$ENV_PREFIX"); else env_args=(-n "$ENV_NAME"); fi

    # VMTK 1.5 is only published for x86_64, so Apple Silicon uses an
    # Intel environment under Rosetta 2.
    if [[ "$OS" == Darwin && "$ARCH" == arm64 ]]; then
        if ! arch -x86_64 /usr/bin/true 2>/dev/null; then
            log "Installing Rosetta 2"
            softwareupdate --install-rosetta --agree-to-license
        fi
        export CONDA_SUBDIR=osx-64
    fi

    if conda_env_exists; then
        if [[ "$FORCE_ENV" -eq 1 ]]; then
            log "Removing existing conda environment ${ENV_PREFIX:-$ENV_NAME}"
            conda env remove -y "${env_args[@]}"
        else
            die "conda environment '${ENV_PREFIX:-$ENV_NAME}' already exists. Re-run with --force-env to replace it, remove it manually (conda env remove ${env_args[*]}), or choose another with --env-name."
        fi
    fi

    # The lock file pins every package to an exact build, so the environment
    # is the same as the one tested. Other platforms solve the pinned
    # environment file instead.
    local subdir="" lock="" used_lock=0
    if [[ "$OS" == Darwin ]]; then subdir=osx-64
    elif [[ "$ARCH" == x86_64 ]]; then subdir=linux-64
    fi
    if [[ -n "$subdir" ]]; then lock="$SRC/geometry-tool/conda-lock/$subdir.txt"; fi
    log "Creating conda environment ${ENV_PREFIX:-$ENV_NAME}"
    if [[ -n "$lock" && -f "$lock" ]]; then
        conda create -y "${env_args[@]}" --file "$lock"
        used_lock=1
    else
        conda env create "${env_args[@]}" -f "$SRC/geometry-tool/conda-environment.yml"
    fi
    conda activate "${ENV_PREFIX:-$ENV_NAME}"
    if [[ -n "${CONDA_SUBDIR:-}" ]]; then
        conda config --env --set subdir "$CONDA_SUBDIR"
    fi

    # --no-deps: every dependency comes from conda at its locked version, so
    # pip must not upgrade or add anything. --no-build-isolation: build
    # against the environment's NumPy, Cython and pybind11.
    log "Installing the Python tools and geometry tool"
    rm -rf "$SRC/geometry-tool/_skbuild"
    # Use the environment's CGAL, Boost and VTK, not Homebrew or system copies.
    export CMAKE_PREFIX_PATH="$CONDA_PREFIX"
    # On Apple Silicon running an osx-64 Rosetta Python, /usr/bin/clang's
    # xcrun shim can fail when libxcrun is arm64-only. Point directly at the
    # resolved CLT compilers and SDK targeting x86_64.
    if [[ "$OS" == Darwin && "$ARCH" == arm64 ]] && command -v xcrun >/dev/null 2>&1; then
        local clt_cc clt_cxx clt_sdk
        clt_cc="$(xcrun -f clang)"
        clt_cxx="$(xcrun -f clang++)"
        clt_sdk="$(xcrun --show-sdk-path)"
        export CC="$clt_cc" CXX="$clt_cxx" SDKROOT="$clt_sdk"
        export CFLAGS="-arch x86_64 ${CFLAGS:-}"
        export CXXFLAGS="-arch x86_64 ${CXXFLAGS:-}"
        export LDFLAGS="-arch x86_64 ${LDFLAGS:-}"
        export CMAKE_ARGS="-DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_C_COMPILER=$clt_cc -DCMAKE_CXX_COMPILER=$clt_cxx -DCMAKE_OSX_SYSROOT=$clt_sdk ${CMAKE_ARGS:-}"
    fi
    python -m pip install --no-deps --no-build-isolation "$SRC/python-tools"
    python -m pip install --no-deps --no-build-isolation "$SRC/geometry-tool"

    if [[ "$OS" == Darwin && "$INSTALL_GUI" -eq 1 ]]; then
        log "Setting up the macOS GUI launcher"
        # Lock files already include python.app=1.4; avoid re-solving against
        # conda-forge (which could mutate locked packages) unless pythonw is missing.
        if [[ "$used_lock" -eq 0 && ! -x "$CONDA_PREFIX/bin/pythonw" ]]; then
            conda install -y -c conda-forge python.app=1.4
        fi
        python "$SRC/geometry-tool/macos-fix-gui-launcher.py"
    fi

    hlb-gmy-cli --help >/dev/null
    conda deactivate
}

# ---------------------------------------------------------------------------
main() {
    find_source
    log "HemeLB source: $SRC ($OS $ARCH)"
    if [[ "$INSTALL_SYSTEM_DEPS" -eq 1 ]]; then
        if [[ "$OS" == Darwin ]]; then install_macos_deps; else install_linux_deps; fi
    fi
    build_hemelb
    if [[ "$INSTALL_GMY_TOOL" -eq 1 ]]; then install_gmy_tool; fi

    cat <<EOF

HemeLB is installed in $PREFIX/bin. Add it to your PATH:
    export PATH="$PREFIX/bin:\$PATH"
EOF
    if [[ "$INSTALL_GMY_TOOL" -eq 1 ]]; then
        cat <<EOF
Activate the geometry and Python tools with:
    conda activate ${ENV_PREFIX:-$ENV_NAME}
Commands: hlb-gmy-gui, hlb-gmy-cli, hlb-pro2pr2, hlb-dump-extracted-properties, hlb-extracted-to-vtk, hlb-gmy-to-stl
EOF
    fi
}

main

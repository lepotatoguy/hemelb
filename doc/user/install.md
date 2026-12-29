# Installing HemeLB on macOS or Linux

`Scripts/install_hemelb.sh` performs a complete, non-interactive installation
of the HemeLB solver, geometry tool, and Python tools on **macOS** (Apple
Silicon and Intel) and **Debian/Ubuntu Linux**.

## Quick start

```sh
git clone -b fix/hemelb-improvements https://github.com/lepotatoguy/hemelb.git
cd hemelb
Scripts/install_hemelb.sh
```

You need `git` and an internet connection. On macOS, running `git` for the
first time prompts to install the Xcode Command Line Tools, which the build
requires. The script builds from the checkout you run it in—check
`git branch --show-current` first.

### What the script does by default

1. **System packages:** Installs missing packages via Homebrew on macOS (or
   installs Homebrew if absent) or via `apt` on Debian/Ubuntu (using `sudo`).
   Already-installed tools (`cmake`, `git`, `pkg-config`, MPI) are left
   untouched so Homebrew does not trigger unnecessary source upgrades.
2. **Solver build and tests:** Compiles HemeLB and any missing C++ dependencies
   (such as ParMETIS or TinyXML) into `~/.local/hemelb`, then runs both
   `hemelb-tests` and `ctest` (`confcheck-four-cube` and `checkpoint-restart-mpi`).
3. **Tools environment:** Installs Miniforge into `~/miniforge3` if conda is
   missing (verifying the versioned installer's `.sha256` checksum), creates a
   locked `gmy-tool` conda environment from `geometry-tool/conda-lock/`, and
   installs `python-tools` and `geometry-tool`.

> [!IMPORTANT]
> Keep the solver and geometry-tool environments separate. On Apple Silicon,
> the solver builds natively (`arm64`) while the locked `gmy-tool` environment
> runs `osx-64` under Rosetta 2. Do not configure a native solver build from
> inside the `gmy-tool` conda environment.

## Options

Run `Scripts/install_hemelb.sh --help` for the live summary.

| Option | Effect |
| :--- | :--- |
| `--prefix DIR` | Install HemeLB into `DIR` instead of `~/.local/hemelb` |
| `--jobs N` | Parallel build jobs (defaults to CPU count) |
| `--env-name NAME` | Conda environment name (default: `gmy-tool`) |
| `--env-prefix DIR` | Create the conda environment at a path instead of by name |
| `--force-env` | Remove and recreate an existing conda environment instead of stopping |
| `--cmake-arg ARG` | Forward an extra argument to CMake (may be repeated) |
| `--no-gui` | Skip macOS GUI launcher setup (keeps GUI dependencies) |
| `--no-gmy-tool` | Build HemeLB only; skip conda, geometry tool, and Python tools |
| `--no-system-deps` | Skip Homebrew/apt/Open MPI setup and use existing system packages |
| `--no-tests` | Skip running `hemelb-tests` and `ctest` (tests are still built) |

Example with a custom environment name and parallel job count:

```sh
Scripts/install_hemelb.sh --env-name hemelb-tools --jobs 4
conda activate hemelb-tools
```

For `--env-prefix`, activate the directory path instead of a name. Use
`--no-gmy-tool` on headless servers or clusters where you already have prepared
`.gmy` and `.xml` inputs.

## Activate after installation

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"   # add to your shell profile
conda activate gmy-tool                        # for hlb-gmy-gui, hlb-gmy-cli, hlb-*
mpirun -n 4 hemelb -in input.xml -out results
```

## Verify the installation

```sh
command -v hemelb hemelb-confcheck
hemelb-tests
conda activate gmy-tool
hlb-gmy-cli --help
hlb-dump-extracted-properties --help
```

Substitute your custom environment name if you changed it. Unless `--no-tests`
was passed, the installer has already run both `hemelb-tests` and `ctest`
(including `checkpoint-restart-mpi`). To re-run `ctest` later, see
[Build and run — Test](main-application.md#test).

## Platform notes

The install script handles each of these automatically; they are documented
here for manual builds.

- **Intel macOS (`x86_64`) Open MPI:** Homebrew no longer ships precompiled
  `x86_64` macOS bottles for `open-mpi` or `boost`. When `mpicxx`/`mpirun` is
  absent on Intel macOS, the script installs precompiled `conda-forge` Open MPI
  into `$PREFIX/openmpi` (wrapping `mpirun`/`mpiexec` in `$PREFIX/bin` and
  pointing `OMPI_CC`/`OMPI_CXX` at AppleClang) and lets HemeLB's CMake build
  Boost headers, ParMETIS/METIS, TinyXML, and CTemplate.
- **Apple Silicon (`arm64`) Rosetta 2:** VMTK 1.5 is published only for
  `osx-64` and `linux-64`. On Apple Silicon, the `gmy-tool` environment uses
  `CONDA_SUBDIR=osx-64` under Rosetta 2 (installed automatically if needed) and
  points `CC`/`CXX`/`SDKROOT` directly at the resolved Xcode CLT compilers with
  `-arch x86_64` so Rosetta builds do not trip over `arm64`-only `libxcrun`.
- **CMake 4 compatibility:** Bundled ParMETIS 4.0.2 is configured with
  `CMAKE_POLICY_VERSION_MINIMUM=3.5`, and top-level CMake enables `CMP0135` and
  `CMP0167` (with a header-only `Boost::headers` fallback for Boost 1.77).
- **One CMake pass:** Super-build dependencies compiled from source (such as
  TinyXML) are found by the solver configure step in the same run.
- **CGAL 5.6 with modern Clang:** The geometry tool requires CGAL 5 (CGAL 6
  removed a needed header). Its CMake searches `$CONDA_PREFIX` first and builds
  against a build-local patched copy of `CGAL/boost/graph/iterator.h` without
  modifying the conda environment.
- **Optional VMTK & pip builds:** VMTK 1.5 is used when present in the conda
  environment; when absent (for example on Python 3.12/3.13 or native ARM64),
  the geometry tool falls back to a pure-VTK boundary-loop capper. A plain
  `pip install './geometry-tool[gui]'` works without editing `setup.py`; the
  installer still passes `--no-deps --no-build-isolation` to preserve every
  conda-locked build.
- **Locked package versions:** `geometry-tool/conda-lock/<platform>.txt` pins
  every conda package to an exact build (see [INSTALL](../../INSTALL) for pin
  sources and bundled C++ versions). System compilers, CMake, and MPI come from
  Homebrew/apt and are not pinned by this repository.
- **macOS GUI launcher:** `hlb-gmy-gui` requires a framework Python build on
  macOS. The locked `osx-64` environment includes `python.app=1.4`, and the
  script runs `geometry-tool/macos-fix-gui-launcher.py` so `hlb-gmy-gui` opens
  windows directly.

## Uninstall

Remove the solver prefix and conda environment (adjust paths/names if you
customised them; simulation outputs elsewhere are untouched):

```sh
rm -rf ~/.local/hemelb
conda env remove -n gmy-tool
```

## Next steps

- Run the bundled example in [Quick start](getting-started.md).
- For manual or cluster builds, see [Build and run](main-application.md).
- Hit a snag? Check [Troubleshooting](troubleshooting.md).

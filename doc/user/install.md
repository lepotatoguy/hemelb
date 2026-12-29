# Installing HemeLB on macOS or Linux

`Scripts/install_hemelb.sh` installs the HemeLB solver, geometry tool, and
Python tools on **macOS** (Apple Silicon and Intel) and **Debian/Ubuntu
Linux**.

## Install

```sh
git clone -b fix/hemelb-improvements https://github.com/lepotatoguy/hemelb.git
cd hemelb
Scripts/install_hemelb.sh
```

You need `git` and an internet connection. On macOS, if running `git` asks to
install the Xcode Command Line Tools, accept it and run the script again.

> [!TIP]
> If a conda environment named `gmy-tool` already exists, the installer stops
> instead of overwriting it. Pass `--force-env` to replace it or
> `--env-name hemelb-tools` to create a separate one.

By default, the script:
1. Installs missing system packages via Homebrew (macOS) or `apt` (Linux,
   using `sudo`). Already-installed tools are left untouched.
2. Builds HemeLB and any missing C++ dependencies into `~/.local/hemelb`, then
   runs `hemelb-tests` and `ctest`.
3. Installs Miniforge into `~/miniforge3` if conda is not installed, creates a
   locked conda environment named `gmy-tool`, and installs the geometry and
   Python tools into it.

## Activate and verify

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"   # add to your shell profile
conda activate gmy-tool                        # for hlb-gmy-gui, hlb-gmy-cli, hlb-*

command -v hemelb hemelb-confcheck
hemelb-tests
hlb-gmy-cli --help
```

Now follow [Quick start](getting-started.md) to run the bundled cylinder
example.

> [!IMPORTANT]
> On **Apple Silicon**, `hemelb` builds natively (`arm64`) while `gmy-tool`
> runs under Rosetta 2 (`osx-64`). Keep them separate: run `conda deactivate`
> before configuring any manual native solver build, or you will hit
> architecture/linker errors.

## Options

Run `Scripts/install_hemelb.sh --help` for the full list.

| Option | Effect |
| :--- | :--- |
| `--prefix DIR` | Install HemeLB into `DIR` instead of `~/.local/hemelb` |
| `--jobs N` | Parallel build jobs (defaults to CPU count) |
| `--env-name NAME` | Conda environment name (default: `gmy-tool`) |
| `--env-prefix DIR` | Create the conda environment at a chosen directory instead of by name |
| `--force-env` | Replace an existing conda environment instead of stopping |
| `--cmake-arg ARG` | Forward an extra argument to CMake (may be repeated) |
| `--no-gui` | Skip macOS GUI launcher setup (keeps GUI dependencies) |
| `--no-gmy-tool` | Build HemeLB only; skip conda, geometry tool, and Python tools |
| `--no-system-deps` | Skip Homebrew/apt setup and use packages already installed |
| `--no-tests` | Skip running `hemelb-tests` and `ctest` (tests still build) |

Example with a custom environment name and 4 build jobs:

```sh
Scripts/install_hemelb.sh --env-name hemelb-tools --jobs 4
conda activate hemelb-tools
```

Use `--no-gmy-tool` when you only need the solver (for example on a server
where `.gmy` and `.xml` inputs are prepared elsewhere).

## Uninstall

```sh
rm -rf ~/.local/hemelb
conda env remove -n gmy-tool
```

Adjust the path or environment name if you customised them; simulation outputs
stored elsewhere are unaffected.

## Platform notes (for manual builds)

The install script handles all of these automatically; they are only needed if
you build manually.

- **Apple Silicon (`arm64`):** The solver builds natively while `gmy-tool`
  uses the `osx-64` conda lock under Rosetta 2 (because VMTK 1.5 is x86_64
  only). Keep the native solver build separate from the `gmy-tool` conda
  environment.
- **Intel macOS (`x86_64`):** Because Homebrew no longer distributes `x86_64`
  macOS bottles for `open-mpi` or `boost`, the script installs precompiled
  `conda-forge` Open MPI into `$PREFIX/openmpi` (with `mpirun`/`mpiexec`
  wrappers in `$PREFIX/bin`) when MPI is absent, and lets CMake build Boost
  headers, ParMETIS, TinyXML, and CTemplate.
- **macOS GUI launcher:** `hlb-gmy-gui` needs a framework Python build on
  macOS. The locked `osx-64` environment includes `python.app=1.4`, and the
  script runs `geometry-tool/macos-fix-gui-launcher.py`.
- **Optional VMTK & CGAL 5:** VMTK is used when installed in conda; when
  absent (e.g. Python 3.12/3.13 or native ARM64), the geometry tool falls back
  to pure-VTK capping. Its CMake searches `$CONDA_PREFIX` first for CGAL 5 and
  compiles against a build-local patched copy of `CGAL/boost/graph/iterator.h`.
- **Reproducibility & CMake 4:** `geometry-tool/conda-lock/<platform>.txt`
  pins every conda package (see [INSTALL](../../INSTALL) for pin sources),
  Miniforge downloads verify versioned `.sha256` checksums, and CMake 4
  compatibility is handled in one configure pass.

## Next steps

- Run the bundled example in [Quick start](getting-started.md).
- For manual or cluster builds, see [Build and run](main-application.md).
- Hit a snag? Check [Troubleshooting](troubleshooting.md).

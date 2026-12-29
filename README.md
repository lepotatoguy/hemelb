# HemeLB: haemodynamic simulation with lattice Boltzmann

[![Main application](https://github.com/lepotatoguy/hemelb/actions/workflows/main-app.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/main-app.yml)
[![Python tools](https://github.com/lepotatoguy/hemelb/actions/workflows/py-hemetools.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/py-hemetools.yml)
[![Geometry tool](https://github.com/lepotatoguy/hemelb/actions/workflows/gmy-tool.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/gmy-tool.yml)
[![Install script](https://github.com/lepotatoguy/hemelb/actions/workflows/install-script.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/install-script.yml)

HemeLB simulates fluid flow through complex geometries—such as vascular
networks—using the lattice Boltzmann method and MPI. The geometry tool turns
an STL surface into solver inputs (`.gmy` and `.xml`), and the Python tools
inspect and convert simulation outputs for analysis and ParaView.

> [!NOTE]
> This fork's `fix/hemelb-improvements` branch uses **XML version 5**,
> **pressure in mmHg**, **stress/traction in Pa**, and **extraction/checkpoint
> version 5**. Always follow the documentation from the branch you build;
> configuration schemas and units can differ between branches. See the
> [changelog](CHANGELOG.md) for everything changed on this branch.

New to HemeLB? The [step-by-step guide](https://lepotatoguy.github.io/hemelb/improved.html)
walks through installing, running the bundled example, and viewing results in
ParaView.

## Quick install

On macOS (Apple Silicon or Intel) or Debian/Ubuntu Linux:

```sh
git clone --branch fix/hemelb-improvements https://github.com/lepotatoguy/hemelb.git
cd hemelb
Scripts/install_hemelb.sh
```

By default, the script installs the solver into `~/.local/hemelb`, runs
`hemelb-tests` and `ctest`, and creates a `gmy-tool` conda environment with
the geometry and Python tools. Pass `--no-system-deps` to skip Homebrew/apt or
`--no-gmy-tool` for a solver-only install.

Activate both tools before running:

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"
conda activate gmy-tool
```

Then run the [quick-start walkthrough](doc/user/getting-started.md) using the
bundled cylinder case in [examples/](examples/README.md).

## Documentation

| Goal | Guide |
| :--- | :--- |
| Install, customise paths, or resolve setup issues | [Installation](doc/user/install.md) |
| Run your first simulation and export results | [Quick start](doc/user/getting-started.md) |
| Turn your own STL into `.gmy` and `.xml` inputs | [Geometry tool](doc/user/geometry-tool.md) |
| Configure units, boundary conditions, and outputs | [XML configuration](doc/user/XmlConfiguration.md) |
| Build manually or on an HPC cluster | [Build and run](doc/user/main-application.md), [CMake options](doc/user/CMakeOptions.md) |
| Save and resume simulations across MPI rank counts | [Checkpoint workflow](doc/user/checkpoints.md) |
| Inspect results in Python or export for ParaView | [Python tools](doc/user/python-tools.md) |
| Diagnose common setup or runtime errors | [Troubleshooting](doc/user/troubleshooting.md) |
| Run test suites or inspect internals and file formats | [Developer guide](doc/dev/README.md) |

See the [documentation index](doc/README.md) for a full map of guides, file
extensions, units, and glossary terms. The older HemeLB Made Easy
[tutorial](https://docs.google.com/document/d/1_3WR3MR7mFyE9LxzcSeXy--G3qgnA3TBxO8aDqUDW2Q/edit?usp=sharing)
may reference different installation steps or file formats.

## Project and license

HemeLB began at University College London. Contributors and institutions are
listed in [AUTHORS](AUTHORS); the code is licensed under the [LGPL](LICENSE).
The upstream repository is [hemelb-codes/hemelb](https://github.com/hemelb-codes/hemelb).

## Publications

- M.D. Mazzeo & P.V. Coveney, "HemeLB: A high performance parallel
  lattice-Boltzmann code for large scale fluid flow in complex geometries",
  *Comput. Phys. Commun.* (2008).
  https://doi.org/10.1016/j.cpc.2008.02.013
- D. Groen, J. Hetherington, H.B. Carver, R.W. Nash, M.O. Bernabeu,
  "Analysing and modelling the performance of the HemeLB lattice-Boltzmann
  simulation environment", *J. Comput. Sci.* (2013).
  https://doi.org/10.1016/j.jocs.2013.03.002
- R.W. Nash, H.B. Carver, M.O. Bernabeu, J. Hetherington, D. Groen,
  T. Krüger, P.V. Coveney, "Choice of boundary condition for lattice-Boltzmann
  simulation of moderate-Reynolds-number flow in complex domains",
  *Phys. Rev. E* (2014).
  https://doi.org/10.1103/PhysRevE.89.023303

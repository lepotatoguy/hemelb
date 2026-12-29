# HemeLB: haemodynamic simulation with lattice Boltzmann

[![Main application](https://github.com/lepotatoguy/hemelb/actions/workflows/main-app.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/main-app.yml)
[![Python tools](https://github.com/lepotatoguy/hemelb/actions/workflows/py-hemetools.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/py-hemetools.yml)
[![Geometry tool](https://github.com/lepotatoguy/hemelb/actions/workflows/gmy-tool.yml/badge.svg?branch=fix%2Fhemelb-improvements)](https://github.com/lepotatoguy/hemelb/actions/workflows/gmy-tool.yml)

HemeLB simulates fluid flow through complex geometries—such as blood vessel
networks—using the lattice Boltzmann method and MPI. The geometry tool turns
an STL surface into solver inputs, and the Python tools export results for
analysis and ParaView.

New to HemeLB? Start with the [step-by-step guide](https://lepotatoguy.github.io/hemelb/improved.html),
which walks through installing, running the bundled example, and viewing
results in ParaView.

## Quick install

On macOS (Apple Silicon or Intel) or Debian/Ubuntu Linux:

```sh
git clone --branch fix/hemelb-improvements https://github.com/lepotatoguy/hemelb.git
cd hemelb
Scripts/install_hemelb.sh
```

The script builds HemeLB into `~/.local/hemelb`, runs its test suite, and
installs the geometry and Python tools into a conda environment called
`gmy-tool` (pass `--no-gmy-tool` for a solver-only install, or
`--no-system-deps` to use existing system packages).

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"
conda activate gmy-tool
```

Next, run the [quick-start walkthrough](doc/user/getting-started.md) with the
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
| Run tests or inspect internals and file formats | [Developer guide](doc/dev/README.md) |

See the [documentation index](doc/README.md) for file extensions, units, and
glossary terms, and [CHANGELOG.md](CHANGELOG.md) for what changed on this
branch (XML v5, pressure in mmHg, extraction v5). For background on manual
upstream setups, see the community [setup guide](https://docs.google.com/document/d/1_3WR3MR7mFyE9LxzcSeXy--G3qgnA3TBxO8aDqUDW2Q/edit?usp=sharing).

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

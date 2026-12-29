# Build and run HemeLB

For a local workstation setup, use the [install script](install.md). This
guide covers manual CMake builds—including HPC clusters with environment
modules—and running or testing the solver. Run commands from the repository
root unless noted otherwise.

## Requirements

- **Compiler:** C++20 compiler (CI tests GCC 11, 12, 13 and Clang).
- **Build tool:** CMake 3.13 or newer.
- **MPI:** MPI 3.0 or newer with compiler wrappers and a matching launcher.
- **Libraries:**

| Library | Minimum / requirement | Bundled fallback version |
| :--- | :--- | :--- |
| Boost headers | `>= 1.77` | `1.77.0` |
| ParMETIS | `4.x` (with METIS) | `4.0.2` |
| TinyXML | `2.x` *(not TinyXML2)* | `2.6.2` |
| CTemplate | Required | `2.4` |
| zlib | Required | `1.2.6` |
| Catch2 | `2.x` *(when tests enabled)* | `2.13.9` |
| HDF5 | `>= 1.8` *(RBC builds only)* | `1.8.15` |
| VTK | `>= 9.0` *(RBC builds only)* | `9.1.0` |
| MPWide | *(Multiscale builds only)* | `1.1` |

See [INSTALL](../../INSTALL) for pin sources and
[Geometry tool — Install](geometry-tool.md#install) for the separate Python
environment.

## Choose a build layout

| Source directory | When to use | Install behaviour |
| :--- | :--- | :--- |
| `.` *(repository root)* | **Super build:** find or compile missing dependencies, then build the solver | Installs automatically during `cmake --build` |
| `Code/` | **Code-only build:** fast rebuilds against pre-installed dependencies | Run `cmake --install` explicitly |
| `dependencies/` | **Dependency build:** pre-build shared dependencies once for multiple solver variants | Installs into `HEMELB_DEPENDENCIES_INSTALL_PREFIX` |

### Super build (recommended for manual installs)

```sh
git clone --branch fix/hemelb-improvements https://github.com/lepotatoguy/hemelb.git
cd hemelb

cmake -S . -B build -G "Unix Makefiles" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/.local/hemelb" \
  -DHEMELB_SUBPROJECT_MAKE_JOBS=4
cmake --build build -j 4
export PATH="$HOME/.local/hemelb/bin:$PATH"
```

- Use `Unix Makefiles` because the super build drives inner subprojects with
  `make`.
- Set `HEMELB_SUBPROJECT_MAKE_JOBS` to parallelise the inner solver build (the
  outer `-j` flag does not propagate into subprojects). One configure pass is
  enough.
- Control each dependency individually with `-DDEPS_<NAME>=Auto|System|Build`
  (for example `-DDEPS_PARMETIS=Build`).

### Code-only build (recommended on HPC clusters)

After loading your compiler/MPI modules and preparing dependencies:

```sh
cmake -S Code -B build-code \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/.local/hemelb" \
  -DHEMELB_DEPENDENCIES_INSTALL_PREFIX="$HOME/.local/hemelb-deps"
cmake --build build-code -j 4
cmake --install build-code
```

If dependencies live in separate prefixes, pass the hints listed in
[CMake options — How dependencies are found](CMakeOptions.md#how-dependencies-are-found).
To pre-build dependencies first:

```sh
cmake -S dependencies -B build-deps \
  -DHEMELB_DEPENDENCIES_INSTALL_PREFIX="$HOME/.local/hemelb-deps"
cmake --build build-deps -j 4
```

Use a dedicated build folder for each lattice, boundary model, or compiler/MPI
stack because model choices are compiled in (see [CMake options](CMakeOptions.md)).
For a cluster example, see [ARCHER2 notes](machine-specific-build-notes/archer2.md).

## Run

First check XML syntax, units, boundary compatibility, LBM stability (`tau`),
and (with `--check-geometry`) `.gmy` validity and iolet IDs:

```sh
hemelb-confcheck input.xml
hemelb-confcheck --check-geometry input.xml
```

`hemelb-confcheck` fails if `tau <= 0.5` and warns if `tau < 0.52` or `> 2.0`.

Launch the solver with MPI:

```sh
mpirun -n 2 hemelb -in input.xml -out results
```

| Option | Meaning |
| :--- | :--- |
| `-in FILE` | Configuration XML *(required)* |
| `-out FOLDER` | New output directory (default: `results` next to the XML) |
| `-debug 0\|1` | Disable or enable the built-in debugger (default: `0`) |

- Input paths inside the XML resolve relative to the XML file; `-out` resolves
  relative to the current working directory and must not already exist.
- Runs write `report.txt`, `report.xml`, and (when `<properties>` is present)
  `Extracted/`. Pressure is in **mmHg** on this branch.

> [!IMPORTANT]
> The MPI launcher (`mpirun` / `srun`) must come from the **same MPI
> installation** used to compile `hemelb`, and the rank count cannot exceed
> the number of fluid-containing blocks in the `.gmy` (HemeLB prints both
> counts if exceeded).

On HPC clusters, run inside a scheduler allocation with your site's MPI
launcher.

> [!TIP]
> On a laptop or VM with fewer CPU cores than requested MPI ranks, Open MPI
> may refuse to launch with a "not enough slots" error. Pass `--oversubscribe`
> to `mpirun` (or set `MPIRUN_FLAGS=--oversubscribe` when running `ctest`).

## Test

Run the full CTest suite (`hemelb-tests`, `confcheck-four-cube`, and—when
Python is available—`checkpoint-restart-mpi`):

```sh
# Super build
ctest --test-dir build/hemelb-prefix/src/hemelb-build --output-on-failure

# Code-only build
ctest --test-dir build-code --output-on-failure
```

On older CMake/CTest versions without `--test-dir`, `cd` into the build folder
and run `ctest --output-on-failure`. On machines with fewer than 4 CPU cores
running Open MPI, prefix with `MPIRUN_FLAGS=--oversubscribe`.

Note that the installed `hemelb-tests` binary runs only the C++ unit suite.
See [Developer guide — How to run the tests](../dev/README.md#how-to-run-the-tests)
for Python, geometry, Poiseuille, and RBC suites.

## Next steps

- Customise lattice, collision kernel, and boundaries in [CMake options](CMakeOptions.md).
- Resume simulations across rank counts in [Checkpoint workflow](checkpoints.md).
- Resolve build or runtime errors in [Troubleshooting](troubleshooting.md).

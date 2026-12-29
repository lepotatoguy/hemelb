# Building on ARCHER2

> [!WARNING]
> These notes are historical (written December 2021) and have not been
> re-verified against current ARCHER2 modules. Check `module avail` and
> [ARCHER2 documentation](https://docs.archer2.ac.uk) first. HemeLB requires a
> **C++20** compiler (GCC 11 or newer) and Boost headers `>= 1.77`.

```sh
module load cmake/3.21.3
module load PrgEnv-gnu
module swap gcc gcc/11.2.0
module load boost/1.72.0          # replace with >= 1.77, or omit to use bundled Boost 1.77
module load parmetis/4.0.3
module load cray-hdf5-parallel

thisdir=$(readlink -f "$(dirname "$BASH_SOURCE")")
build_dir="$thisdir/build"
install_dir="$thisdir/install"
source_dir="path/to/hemelb"

cmake -S "$source_dir" -B "$build_dir" -G "Unix Makefiles" \
      -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX="$install_dir" \
      -DHEMELB_BUILD_RBC=ON \
      -DHEMELB_SUBPROJECT_MAKE_JOBS=4
cmake --build "$build_dir" -j 4
```

- Omit `-DHEMELB_BUILD_RBC=ON` for fluid-only builds.
- Keep `HEMELB_SUBPROJECT_MAKE_JOBS` modest (e.g. `4`) on login nodes with
  per-user process limits.
- See [CMake options](../CMakeOptions.md) and [Build and run](../main-application.md)
  for current options and code-only cluster builds.

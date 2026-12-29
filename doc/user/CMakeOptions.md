# HemeLB build options

Pass options to CMake with `-D` (for example `-DHEMELB_LATTICE=D3Q19`) or
inspect them interactively with `ccmake build`. Definitions live in
`CMake/GlobalOptions.cmake` and `CMake/HemeLbOptions.cmake`.

Most users only need the defaults. Because the lattice, collision kernel, and
boundary implementations are compiled in, switching models requires a separate
build directory (use `HEMELB_EXECUTABLE` to distinguish binaries).

For build layouts and generators, see [Build and run](main-application.md).

## Installation paths and executable name

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `CMAKE_INSTALL_PREFIX` | System default | Solver install prefix |
| `HEMELB_DEPENDENCIES_INSTALL_PREFIX` | `CMAKE_INSTALL_PREFIX` | Install and search prefix for bundled dependencies |
| `HEMELB_EXECUTABLE` | `hemelb` | Installed solver binary name |

## Optional components

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `HEMELB_BUILD_TESTS` | `ON` | Build `hemelb-tests` and register CTest targets |
| `HEMELB_BUILD_RBC` | `OFF` | Immersed-boundary red blood cells (requires HDF5 and VTK 9) |
| `HEMELB_BUILD_MULTISCALE` | `OFF` | Multiscale coupling (requires MPWide) |
| `HEMELB_BUILD_COLLOIDS` | `OFF` | Colloid particles |
| `HEMELB_BUILD_DEBUGGER` | `ON` | Built-in debugger (`hemelb -debug 1`) |

## Lattice Boltzmann model

| Option | Default | Choices |
| :--- | :--- | :--- |
| `HEMELB_LATTICE` | `D3Q15` (`D3Q19` with RBC) | `D3Q15`, `D3Q19`, `D3Q27`, `D3Q15i` |
| `HEMELB_KERNEL` | `LBGK` (`GuoForcingLBGK` with RBC) | `LBGK`, `EntropicAnsumali`, `EntropicChik`, `MRT`, `TRT`, `NNCY`, `NNCYMOUSE`, `NNC`, `NNTPL`, `GuoForcingLBGK` |
| `HEMELB_WALL_BOUNDARY` | `SIMPLEBOUNCEBACK` | `SIMPLEBOUNCEBACK`, `BFL`, `GZS`, `JUNKYANG` |
| `HEMELB_INLET_BOUNDARY` | `NASHZEROTHORDERPRESSUREIOLET` | `NASHZEROTHORDERPRESSUREIOLET`, `LADDIOLET` |
| `HEMELB_OUTLET_BOUNDARY` | `NASHZEROTHORDERPRESSUREIOLET` | `NASHZEROTHORDERPRESSUREIOLET`, `LADDIOLET` |
| `HEMELB_STENCIL` *(RBC)* | `FourPoint` | `TwoPoint`, `ThreePoint`, `FourPoint`, `CosineApprox` |
| `HEMELB_USE_VELOCITY_WEIGHTS_FILE` | `OFF` | Enable per-site weights for `subtype="file"` velocity inlets ([guide](non-cylindrical-velocity-inlets.md)) |

> [!IMPORTANT]
> The lattice, collision kernel, and inlet/outlet boundaries are compiled into
> the executable: `NASHZEROTHORDERPRESSUREIOLET` requires XML **pressure**
> conditions, and `LADDIOLET` requires XML **velocity** conditions. Switching
> models requires a separate build directory (use `-DHEMELB_EXECUTABLE=...` to
> give each binary a distinct name).

### Example: velocity inlet, pressure outlet

Configure a separate build folder and set velocity inlets + pressure outlets
in your XML (see [XML configuration](XmlConfiguration.md#velocity-conditions)):

```sh
cmake -S . -B build-vel -G "Unix Makefiles" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/.local/hemelb" \
  -DHEMELB_EXECUTABLE=hemelb-vel \
  -DHEMELB_INLET_BOUNDARY=LADDIOLET \
  -DHEMELB_OUTLET_BOUNDARY=NASHZEROTHORDERPRESSUREIOLET \
  -DHEMELB_SUBPROJECT_MAKE_JOBS=4
cmake --build build-vel -j 4
```

## Logging and checks

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `HEMELB_LOG_LEVEL` | `Info` | `Critical`, `Error`, `Warning`, `Info`, `Debug`, or `Trace` |
| `HEMELB_VALIDATE_GEOMETRY` | `OFF` | Extra consistency checks during geometry loading |
| `HEMELB_USE_ALL_WARNINGS_GNU` | `ON` | Strict compiler warnings for development |

## Performance

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `HEMELB_SUBPROJECT_MAKE_JOBS` | `1` | Parallel make jobs for super-build subprojects (keep modest, e.g. `4`, on HPC login nodes with process limits) |
| `HEMELB_USE_SSE3` | `ON` (`x86_64`), `OFF` elsewhere | Enable SSE3 vector instructions |
| `HEMELB_COMPUTE_ARCHITECTURE` | `AMDBULLDOZER` | `INTELSANDYBRIDGE`, `AMDBULLDOZER`, `NEUTRAL`, `ISBFILEVELOCITYINLET` |
| `HEMELB_POINTPOINT_IMPLEMENTATION` | `Coalesce` | MPI point-to-point strategy: `Coalesce`, `Separated`, or `Immediate` |
| `HEMELB_GATHERS_IMPLEMENTATION`, `HEMELB_ALLTOALL_IMPLEMENTATION` | `Separated` | `Separated` or `ViaPointPoint` |
| `HEMELB_SEPARATE_CONCERNS` | `OFF` | Separate communication per concern |

> [!TIP]
> Always set `-DHEMELB_SUBPROJECT_MAKE_JOBS=4` (or your core count) in a super
> build—leaving it at the default `1` makes C++ compilation single-threaded.
> On shared HPC login nodes, keep it modest (e.g. `4`) so you don't hit
> per-user process limits.

## How dependencies are found

In a super build, `DEPS_<NAME>` selects `Auto` (default: use system library if
found, otherwise build bundled), `System` (fail if missing), or `Build` (force
bundled build)—for example `-DDEPS_PARMETIS=Build`.

If CMake misses an installed library, provide explicit hints:

| Library | CMake variables |
| :--- | :--- |
| Boost | `BOOST_ROOT`, or `BOOST_INCLUDEDIR` and `BOOST_LIBRARYDIR` |
| CTemplate | `CTEMPLATE_INCLUDE_DIR`, `CTEMPLATE_LIBRARIES` |
| METIS | `METIS_ROOT` or `METIS_DIR`, or `METIS_INCLUDE_DIR` and `METIS_LIBRARY` |
| ParMETIS | `ParMETIS_INCLUDE_DIR`, `ParMETIS_LIBRARY` |
| TinyXML | `TINYXML_INCLUDE_DIR`, `TINYXML_LIBRARIES` |
| VTK | `VTK_DIR` |

Pass these hints to the `Code/` configure step in code-only builds, or install
shared libraries into one `HEMELB_DEPENDENCIES_INSTALL_PREFIX` (forwarded
super-build variables are listed in `CMake/HemeLbOptions.cmake`).

# Velocity inlets with a per-site profile (non-cylindrical inlets)

> [!NOTE]
> Most simulations do not need this page. The default build uses **pressure**
> boundaries (which work for any cross-section), and built-in velocity profiles
> (`parabolic`, `womersley`) assume circular inlets. Use a *weights file* only
> when you need a velocity inlet on a non-circular cross-section.

## 1. Build HemeLB with velocity inlets and weights support

Configure a separate build with `LADDIOLET` and
`HEMELB_USE_VELOCITY_WEIGHTS_FILE=ON` (see [CMake options](CMakeOptions.md)):

```sh
cmake -S . -B build-vel-weights -G "Unix Makefiles" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/.local/hemelb" \
  -DHEMELB_EXECUTABLE=hemelb-vel-weights \
  -DHEMELB_INLET_BOUNDARY=LADDIOLET \
  -DHEMELB_OUTLET_BOUNDARY=NASHZEROTHORDERPRESSUREIOLET \
  -DHEMELB_USE_VELOCITY_WEIGHTS_FILE=ON \
  -DHEMELB_SUBPROJECT_MAKE_JOBS=4
cmake --build build-vel-weights -j 4
```

Optionally add `-DHEMELB_COMPUTE_ARCHITECTURE=ISBFILEVELOCITYINLET` to weight
inlet sites more heavily during domain decomposition (tuned for Intel Sandy
Bridge).

## 2. Configure the XML inlet

Use `type="velocity" subtype="file"` for the inlet (outlets remain
`type="pressure"`):

```xml
<inlet>
  <condition type="velocity" subtype="file">
    <path value="inlet0_velocity.txt" />
    <radius value="0.002" units="m" />
  </condition>
  <normal units="dimensionless" value="(0.0,0.0,1.0)" />
  <position units="m" value="(0.0,0.0,-0.05)" />
</inlet>
```

`inlet0_velocity.txt` contains one `time velocity` pair per line (`s` and
`m/s`); HemeLB linearly interpolates between entries.

## 3. Provide the companion weights file

Place a file named `<velocity_file>.weights.txt` (here
`inlet0_velocity.txt.weights.txt`) beside the velocity file, with one site per
line:

```text
x y z weight
```

- `x y z` are integer lattice coordinates of an inlet site.
- `weight` scales the interpolated velocity at that site.
- For each inlet boundary site, HemeLB searches up to 3 sites along the inlet
  normal; unlisted sites receive zero velocity. A missing weights file stops
  the run with `"File does not exist"`.
- Reference example: `Code/tests/resources/velocity_inlet.txt.weights.txt`.

## Generating a weights file

`geometry-tool/InletProcessing/CreateEmptyWeightsFile.py` was written to list
inlet sites with zero weights from a profile's `.xml`/`.gmy`:

```sh
cd geometry-tool/InletProcessing
python CreateEmptyWeightsFile.py profile.pr2 inlet0_velocity.txt.weights.txt
```

> [!WARNING]
> `CreateEmptyWeightsFile.py` dates from 2016, still calls the removed VTK 5
> method `GetProducerPort`, and is not covered by CI tests. Expect to update
> it for VTK 9 or generate the plain-text `x y z weight` file directly with
> your own script.

Once your weights file is ready, add `<properties>` as needed (see
[XML configuration](XmlConfiguration.md)) and run with your custom executable.

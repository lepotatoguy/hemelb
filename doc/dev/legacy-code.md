<!-- This file is part of HemeLB and is Copyright (C) -->
<!-- the HemeLB team and/or their institutions, as detailed in the -->
<!-- file AUTHORS. This software is provided under the terms of the -->
<!-- license in the file LICENSE. -->

# Legacy and abandoned components

> [!WARNING]
> The paths below are kept for history or specialised workflows. None are
> covered by CI, and several no longer run under current Python or VTK. Do not
> modify them during routine work unless you own them and add tests.

| Path | Role | Current state |
| :--- | :--- | :--- |
| `PiT/` | Parareal (parallel-in-time) experiments | Legacy Python; `Scripts/*.py` still import `xdrlib` (removed in Python 3.13) |
| `deploy/` | Fabric deployment scripts for historical clusters | Assumes an obsolete build layout |
| `python-tools/hlb/cache.py` | Old file-cache decorators with Python 2 compatibility code | Unused by `hlb` CLI tools |
| `Tools/estimates/estimate.py` | Estimates voxel size, site count, and steps from vessel diameter | Incomplete file (`if __name__ == '__main__':` has no body) and requires `unum` |
| `geometry-tool/InletProcessing/` | Generates velocity inlet weights files ([guide](../user/non-cylindrical-velocity-inlets.md)) | Calls removed VTK 5 method `GetProducerPort` |

Each item is retained intentionally until modernised as a dedicated effort or
formally retired.

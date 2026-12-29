# Restarting a checkpoint with a different MPI process count

Fluid checkpoints can be loaded on a different MPI rank count than the run
that wrote them, without changing the file format (extraction version 5, one
double-precision `distributions` field, no field offsets). For end-user setup,
see [Save and restart a fluid checkpoint](../user/checkpoints.md).

## Redistribution algorithm

`Code/extraction/LocalDistributionInput.cc` identifies every saved site by its
3D integer grid coordinate rather than writer rank order:

1. **Header & metadata validation (`RunOnIORank`):** Rank 0 checks that both
   the checkpoint `.xtr` and offset `.off` exist as regular files, validates
   the headers, site count, `voxel_size`, `origin`, and distribution field,
   and broadcasts any failure message to all ranks before throwing—so error
   paths never deadlock other ranks inside `MPI_Bcast`.
2. **Collective chunk reading:** Current ranks divide the saved site records
   evenly regardless of writer rank count and read them collectively with
   `MpiFile::ReadAtAll`.
3. **Batched exchange:** Each rank determines the new owner of every site it
   read and exchanges records via `MPI_Alltoallv` in bounded batches (sized
   for HPC rank counts with hoisted round buffers and safe handling of empty
   sends/receives).
4. **Local population & completeness checks:** Each owner copies received
   distributions into its site array. Invalid, duplicate, or missing sites
   trigger a coordinated error across all ranks.

The `.off` file remains required to locate each timestep record's start byte
and length (`data[n_ranks] - data[0]`), though its stored writer rank count no
longer needs to match the reader rank count. See
[Extraction format](file-formats/extraction.md) and
[Offset format](file-formats/offset.md).

> [!IMPORTANT]
> **MPI deadlock & layout invariants:** Rank-0 header checks must throw through
> `RunOnIORank` (which broadcasts error messages before raising) so peer ranks
> never hang inside `MPI_Bcast`. The reader also assumes the 8-byte timestep is
> written first by rank 0 (`LocalPropertyOutput.cc`), enforced by a
> `static_assert` on `IOCommunicator::IO_RANK`.

## Validation rules

- **Exact site & distribution match:** Total fluid sites, every site's integer
  grid coordinate, and distributions per site must match the current domain.
- **Physical geometry match:** Checkpoint `voxel_size` and `origin` must match
  the XML configuration within `1e-9 × max(|voxel_size|, |origin[i]|)`,
  preventing accidental loading into a shifted or rescaled domain with
  identical lattice indices.
- **Paired files:** `.xtr` and `.off` must belong to the same output series.

## Automated tests

`Code/tests/checkpoint_restart_mpi.py` runs `large_cylinder` for 4 steps,
restarts from step 2 across `2→1`, `1→2`, `2→4`, and `1→1` rank counts, and
verifies exact distribution equality at step 4 by grid coordinate. It also
verifies clean, deadlock-free rejection on **both 1 and 2 ranks** (with strict
timeouts) for:

- Mismatched `voxel_size` or `origin`
- Missing checkpoint file
- Non-existent target `<time>` timestep

```sh
MPIRUN_FLAGS=--oversubscribe python3 Code/tests/checkpoint_restart_mpi.py --hemelb /path/to/hemelb
```

Registered in CTest as `checkpoint-restart-mpi` and executed by both
`Main application` and `Install script` CI workflows.

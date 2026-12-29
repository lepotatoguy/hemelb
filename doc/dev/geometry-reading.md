# Reading, validating, and decomposing geometry

This note explains how HemeLB validates `.gmy` inputs, builds the initial MPI
domain decomposition, and guards against malformed files. For the binary byte
layout itself, see [Geometry file format](file-formats/geometry.md).

## Input validation (`GeometryReader` & `SimBuilder`)

Before opening the `.gmy`, `SimBuilder::ReadGmy` verifies on the I/O rank that
the XML path is a regular file (broadcasting the result to all ranks) so
missing paths or directories fail cleanly by name instead of inside MPI-IO.

`GeometryReader` treats the file as untrusted binary input and throws a
descriptive `Exception` naming the offending block/site on any violation:

- **Preamble & header:** Positive block dimensions and block size; checked
  64-bit block counts; cached `fileSize` verified so headers fit both `int`
  limits and actual file length before allocating block metadata.
- **Block records:** Fluid site count cannot exceed `sitesPerBlock`; fluid
  blocks must declare positive compressed and uncompressed byte lengths (with
  uncompressed length `<= sitesPerBlock * MaxFluidSiteRecordLength`); total
  compressed bytes must fit within the file.
- **Decompression:** `zlib` must complete the stream (`Z_STREAM_END`) and
  emit the exact declared uncompressed length. Compressed blocks are bounded
  by the `64 MiB` streaming buffer (`MAX_GMY_BUFFER_SIZE`).
- **Site records:** `XdrMemReader` enforces bounds checks in **all** build
  types (not just debug `HASSERT`). Trailing unread bytes after the last site
  in a block are rejected. Non-finite wall/iolet cut distances and non-finite
  wall normals are rejected.

> [!IMPORTANT]
> **Reader limits & invariants:** Compressed blocks are capped at `64 MiB`
> (`MAX_GMY_BUFFER_SIZE`); larger blocks are rejected rather than hanging.
> `XdrMemReader` enforces bounds checks in **all** build types (never downgrade
> these to debug-only `HASSERT`). `LookupTree.cc` uses a 32-bit node counter
> and 16-bit block coordinates, bounded further by dense block metadata, header
> limits, and host memory.

## Geometry writer (`geometry-tool`)

`GeometryWriter` manages block buffers with RAII (`std::unique_ptr`,
non-copyable/non-movable), writes to a `.tmp` file and atomically renames on
`Close()`, cleans up `zlib` state on failure, caps compressed blocks at
`64 MiB`, and checks every write, header update, and close.
`GeometryGenerator` aborts on unknown link cut types rather than writing
partial site records.

## Initial domain decomposition

`BasicDecomposition` partitions non-solid blocks across ranks using 64-bit
integer cumulative fluid-site counts (replacing an older `float` accumulation
that lost precision past ~16.7 million sites), with overflow checking before
ParMETIS refinement.

Every rank must receive at least one non-solid block; launching with more MPI
ranks than fluid-containing blocks stops with both counts and the maximum
usable `-n`.

## Post-load iolet checks

Once the domain is built, `SimBuilder::CheckIoletIds` verifies that every
inlet/outlet ID present in the `.gmy` is non-negative and within the XML
`<inlets>` / `<outlets>` bounds (avoiding out-of-bounds reads and integer
overflows). It also logs a warning when an XML-configured inlet or outlet has
zero matching geometry sites.

## Empty-buffer MPI helpers

The vector overloads in `net/mixins/InterfaceDelegationNet.h` safely handle
empty vectors for zero-count MPI transfers (avoiding null pointers in
collectives): scalar gathers size receive buffers to communicator size,
all-to-all helpers validate communicator-sized buffers, and variable-count
gathers validate counts and integer displacements.

## Test coverage

| Area | Test file |
| :--- | :--- |
| Header, record, decompression, truncation, and non-finite distance/normal checks | `Code/tests/geometry/GeometryReaderTests.cc` |
| Bounds-checked XDR reads | `Code/tests/io/XdrReaderTests.cc` |
| Lookup tree above 32,768 blocks | `Code/tests/geometry/LookupTreeTests.cc` |
| 64-bit decomposition arithmetic & too-many-processes error | `Code/tests/geometry/BasicDecompositionTests.cc` |
| Inlet/outlet ID bounds and zero-site warnings | `Code/tests/configuration/IoletIdCheckTests.cc` |
| Empty MPI collectives (4 ranks) | `Code/tests/net/MpiTests.cc` |
| Geometry writer & profile/CLI/GUI validation | `geometry-tool/tests/` |

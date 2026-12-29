// This file is part of HemeLB and is Copyright (C)
// the HemeLB team and/or their institutions, as detailed in the
// file AUTHORS. This software is provided under the terms of the
// license in the file LICENSE.

#include "GeometryWriter.h"
#include "BlockWriter.h"
#include "BufferPool.h"
#include "GenerationError.h"

#include <array>
#include <cstdint>
#include <limits>
#include <memory>

#include "io/formats/formats.h"
#include "io/formats/geometry.h"
#include "io/writers/XdrMemWriter.h"

using hemelb::io::formats::geometry;

namespace {
unsigned int ValidateGeometrySize(int blockSize, const Index& blockCounts) {
  if (blockSize <= 0 || blockSize > std::numeric_limits<std::uint16_t>::max())
    throw GenerationErrorMessage(
        "Geometry block size is outside the supported range");

  std::uint64_t nBlocks = 1;
  for (unsigned int i = 0; i < 3; ++i) {
    if (blockCounts[i] <= 0 ||
        blockCounts[i] > std::numeric_limits<std::uint16_t>::max())
      throw GenerationErrorMessage(
          "Geometry block count is outside the supported range");
    nBlocks *= static_cast<std::uint64_t>(blockCounts[i]);
  }
  const auto headerBytes = nBlocks * geometry::HeaderRecordLength;
  if (headerBytes > std::numeric_limits<int>::max() - geometry::PreambleLength)
    throw GenerationErrorMessage(
        "Geometry header is too large for the file writer");

  const auto sitesPerBlock = std::uint64_t(blockSize) * blockSize * blockSize;
  const auto maxBlockBytes = sitesPerBlock * geometry::MaxFluidSiteRecordLength;
  if (maxBlockBytes > std::numeric_limits<unsigned int>::max())
    throw GenerationErrorMessage(
        "Geometry block is too large for the file writer");
  return static_cast<unsigned int>(maxBlockBytes);
}
}  // namespace

GeometryWriter::GeometryWriter(const std::string& OutputGeometryFile,
                               int BlockSize,
                               Index BlockCounts)
    : OutputGeometryFile(OutputGeometryFile),
      tempGeometryFile(OutputGeometryFile + ".tmp"),
      BlockSize(BlockSize) {
  const auto maxBlockBytes = ValidateGeometrySize(BlockSize, BlockCounts);
  this->BlockBufferPool = std::make_unique<BufferPool>(maxBlockBytes);

  for (unsigned int i = 0; i < 3; ++i) {
    this->BlockCounts[i] = BlockCounts[i];
  }

  std::array<char, geometry::PreambleLength> preamble{};
  {
    hemelb::io::XdrMemWriter encoder(preamble.data(), preamble.size());
    // General magic
    encoder << static_cast<unsigned int>(
        hemelb::io::formats::HemeLbMagicNumber);
    // Geometry magic
    encoder << static_cast<unsigned int>(
        hemelb::io::formats::geometry::MagicNumber);
    // Geometry file format version number
    encoder << static_cast<unsigned int>(
        hemelb::io::formats::geometry::VersionNumber);

    // Blocks in each dimension
    for (unsigned int i = 0; i < 3; ++i)
      encoder << this->BlockCounts[i];

    // Sites along 1 dimension of a block
    encoder << this->BlockSize;

    // padding
    encoder << 0U;
    if (encoder.getCurrentStreamPosition() != preamble.size())
      throw GenerationErrorMessage(
          "Geometry preamble has an unexpected length");
  }

  this->headerStart = geometry::PreambleLength;
  const auto nBlocks = std::uint64_t(this->BlockCounts[0]) *
                       this->BlockCounts[1] * this->BlockCounts[2];
  this->headerBufferLength =
      static_cast<unsigned int>(nBlocks * geometry::HeaderRecordLength);
  this->bodyStart = this->headerStart + this->headerBufferLength;
  this->headerBuffer = std::make_unique<char[]>(this->headerBufferLength);
  this->headerEncoder = std::make_unique<hemelb::io::XdrMemWriter>(
      this->headerBuffer.get(), this->headerBufferLength);

  std::FILE* headerFile = std::fopen(this->tempGeometryFile.c_str(), "wb");
  if (!headerFile)
    throw GenerationErrorMessage("Failed to create geometry file: " +
                                 this->OutputGeometryFile);
  const bool written =
      std::fwrite(preamble.data(), 1, preamble.size(), headerFile) ==
          preamble.size() &&
      std::fwrite(this->headerBuffer.get(), 1, this->headerBufferLength,
                  headerFile) == this->headerBufferLength;
  const bool closed = std::fclose(headerFile) == 0;
  if (!written || !closed) {
    std::remove(this->tempGeometryFile.c_str());
    throw GenerationErrorMessage(
        "Failed to write geometry preamble and header: " +
        this->OutputGeometryFile);
  }

  this->bodyFile.reset(std::fopen(this->tempGeometryFile.c_str(), "ab"));
  if (!this->bodyFile) {
    std::remove(this->tempGeometryFile.c_str());
    throw GenerationErrorMessage(
        "Failed to reopen geometry file for block data: " +
        this->OutputGeometryFile);
  }
}

GeometryWriter::~GeometryWriter() {
  this->bodyFile.reset();
  if (!this->committed && !this->tempGeometryFile.empty())
    std::remove(this->tempGeometryFile.c_str());
}

void GeometryWriter::Close() {
  if (!this->bodyFile)
    throw GenerationErrorMessage("Geometry file is already closed: " +
                                 this->OutputGeometryFile);
  // Close the geometry file
  if (std::fclose(this->bodyFile.release()) != 0)
    throw GenerationErrorMessage("Failed to close geometry block data: " +
                                 this->OutputGeometryFile);

  // Reopen it, write the header buffer, close it.
  std::FILE* cfg = std::fopen(this->tempGeometryFile.c_str(), "rb+");
  if (!cfg)
    throw GenerationErrorMessage("Failed to reopen geometry file for header: " +
                                 this->OutputGeometryFile);
  const bool written =
      std::fseek(cfg, this->headerStart, SEEK_SET) == 0 &&
      std::fwrite(this->headerBuffer.get(), 1, this->headerBufferLength, cfg) ==
          this->headerBufferLength;
  const bool closed = std::fclose(cfg) == 0;
  if (!written || !closed)
    throw GenerationErrorMessage("Failed to finish geometry header: " +
                                 this->OutputGeometryFile);

  if (std::rename(this->tempGeometryFile.c_str(),
                  this->OutputGeometryFile.c_str()) != 0)
    throw GenerationErrorMessage("Failed to publish geometry file: " +
                                 this->OutputGeometryFile);
  this->committed = true;
}

BlockWriter* GeometryWriter::StartNextBlock() {
  return new BlockWriter(this->BlockBufferPool.get());
}

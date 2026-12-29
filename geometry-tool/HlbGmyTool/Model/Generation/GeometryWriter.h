// This file is part of HemeLB and is Copyright (C)
// the HemeLB team and/or their institutions, as detailed in the
// file AUTHORS. This software is provided under the terms of the
// license in the file LICENSE.

#ifndef HEMELBSETUPTOOL_GEOMETRYWRITER_H
#define HEMELBSETUPTOOL_GEOMETRYWRITER_H

#include <cstdio>
#include <memory>
#include <string>

#include "Index.h"

#include "io/writers/XdrWriter.h"
using hemelb::io::XdrWriter;

class BlockWriter;
class BufferPool;

class GeometryWriter {
 public:
  GeometryWriter(const std::string& OutputGeometryFile,
                 int BlockSize,
                 Index BlockCounts);

  GeometryWriter(const GeometryWriter&) = delete;
  GeometryWriter& operator=(const GeometryWriter&) = delete;
  GeometryWriter(GeometryWriter&&) = delete;
  GeometryWriter& operator=(GeometryWriter&&) = delete;

  ~GeometryWriter();

  void Close();
  BlockWriter* StartNextBlock();

 protected:
  struct FileCloser {
    void operator()(std::FILE* fp) const {
      if (fp)
        std::fclose(fp);
    }
  };

  std::string OutputGeometryFile;
  std::string tempGeometryFile;
  bool committed = false;
  int BlockSize;
  Index BlockCounts;

  int headerStart = 0;
  unsigned int headerBufferLength = 0;
  std::unique_ptr<char[]> headerBuffer;
  std::unique_ptr<XdrWriter> headerEncoder;

  int bodyStart = 0;
  std::unique_ptr<std::FILE, FileCloser> bodyFile;
  std::unique_ptr<BufferPool> BlockBufferPool;
  friend class BlockWriter;
};

#endif  // HEMELBSETUPTOOL_GEOMETRYWRITER_H

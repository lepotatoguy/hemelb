#!/usr/bin/env python3
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.
"""Export fluid voxel faces as STL; this does not recover the original surface."""

from hlb.converters.GmyToStl import main

if __name__ == "__main__":
    main()

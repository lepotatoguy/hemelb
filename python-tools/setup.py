#!/usr/bin/env python
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

from setuptools import setup, Extension
import Cython.Build
import numpy as np

ext_modules = [
    Extension(
        "hlb.utils.xdr",
        ["hlb/utils/xdr.pyx", "hlb/utils/XdrSerialisation.c"],
        # .pxd files are found by cimport; Cython 3 rejects them as sources.
        depends=["hlb/utils/xdr.pxd", "hlb/utils/cxdr.pxd"],
    ),
    Extension(
        "hlb.parsers.geometry.BaseSite",
        ["hlb/parsers/geometry/BaseSite.pyx"],
        include_dirs=[
            np.get_include(),
        ],
    ),
]

setup(
    name="hlb",
    version="0.4.0",
    description="HemeLB tools",
    author="Rupert Nash",
    author_email="r.nash@epcc.ed.ac.uk",
    packages=[
        "hlb",
        "hlb.converters",
        "hlb.parsers",
        "hlb.parsers.geometry",
        "hlb.surfacegenerator",
        "hlb.utils",
    ],
    ext_modules=ext_modules,
    cmdclass={"build_ext": Cython.Build.build_ext},
    install_requires=[
        "numpy",
        "vtk",
    ],
    extras_require={
        "test": [
            "pytest",
            "pyyaml",
        ],
    },
    entry_points={
        "console_scripts": [
            "hlb-gmy-compress = hlb.parsers.geometry.compression:compress_main",
            "hlb-gmy-decompress = hlb.parsers.geometry.compression:decompress_main",
            "hlb-dump-extracted-properties = hlb.converters.ExtractedPropertyTextDump:main",
            "hlb-extracted-to-vtk = hlb.converters.ExtractedPropertyToVtk:main",
            "hlb-gmy-to-stl = hlb.converters.GmyToStl:main",
            "hlb-gmy-selfconsistent = hlb.parsers.geometry.self_consistency:main",
            "hlb-gmy-countsites = hlb.parsers.geometry.count_sites:main",
            "hlb-gmy-3to4 = hlb.converters.Gmy3to4:main",
        ],
    },
)

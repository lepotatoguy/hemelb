# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

import os
import sys

from skbuild import setup

if sys.platform == "darwin":
    # Python thinks it's so smart and sets the
    # MACOSX_DEPLOYMENT_TARGET environment variable that messes around
    # with what features of the compiler and C++ std lib are
    # available. Default to the current OS version unless already set.
    import platform

    release, versioninfo, machine = platform.mac_ver()
    os.environ.setdefault("MACOSX_DEPLOYMENT_TARGET", release)


setup(
    name="HlbGmyTool",
    version="1.2",
    author="Rupert Nash",
    author_email="r.nash@epcc.ed.ac.uk",
    packages=[
        "HlbGmyTool",
        "HlbGmyTool.Bindings",
        "HlbGmyTool.Util",
        "HlbGmyTool.Model",
        "HlbGmyTool.View",
        "HlbGmyTool.Controller",
        "HlbGmyTool.scripts",
    ],
    entry_points={
        "console_scripts": [
            "hlb-gmy-cli=HlbGmyTool.scripts.cli:main",
            "hlb-config2gmy=HlbGmyTool.scripts.config_to_geometry:main",
            "hlb-pro2pr2=HlbGmyTool.scripts.pro_to_pr2:main",
        ],
        "gui_scripts": [
            "hlb-gmy-gui=HlbGmyTool.scripts.gui:main[gui]",
        ],
    },
    # VMTK 1.5 is optional (a pure-VTK boundary capper is used when absent),
    # enabling Python 3.8+ (including 3.12/3.13) and native ARM64 builds.
    python_requires=">=3.8",
    install_requires=[
        "pyyaml",
        "numpy",
        "vtk ~= 9.0",
    ],
    extras_require={
        "gui": ["wxPython"],
    },
)

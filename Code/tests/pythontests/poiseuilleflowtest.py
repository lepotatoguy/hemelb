#!/usr/bin/env python3
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

"""Poiseuille flow regression test.

Generates a straight pipe from resources/poiseuille_flow_test.pr2 with
hlb-gmy-cli, runs HemeLB with a 0.5 mmHg pressure difference (stable LBGK
relaxation time tau ~= 0.586 and low Mach number), and compares both the
velocity profile and wall shear stress across the pipe with the analytical
Poiseuille solution.

Needs hemelb, hlb-gmy-cli (geometry tool) and the hlb Python tools. Set
HEMELB_EXECUTABLE to choose the hemelb binary (default: hemelb on PATH) and
MPIRUN_FLAGS for extra launcher flags (for example --oversubscribe).

Run with:  python3 poiseuilleflowtest.py
"""

import math
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

import yaml

from hlb.parsers.extraction import ExtractedProperty

try:
    import matplotlib

    matplotlib.use("Agg")  # write the plot to a file; no window needed
    from matplotlib import pyplot as plt
except ImportError:  # plotting is optional
    plt = None

RESOURCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")
PRESSURE_DIFF_MMHG = 0.5
TIME_STEP_S = 2e-4
TOTAL_STEPS = 2500


def prepare_inputs(directory):
    """Generate the geometry and XML, then set stable run length and outputs.

    The sample profile's default voxel size (0.167 mm) is unstable with the
    legacy 16 mmHg / 5e-6 s settings (tau ~= 0.502). Using 0.5 mmHg and
    dt = 2e-4 s gives tau ~= 0.586, low Mach number, and converged steady
    Poiseuille flow within 2500 timesteps.
    """
    for name in ("poiseuille_flow_test.pr2", "poiseuille_flow_test.stl"):
        shutil.copy(os.path.join(RESOURCES, name), directory)
    # The sample profile's iolets (radius 0.75 mm) are no wider than the pipe,
    # so they do not open its ends and no flow develops. Use 1.5 mm.
    profile = os.path.join(directory, "poiseuille_flow_test.pr2")
    with open(profile) as stream:
        state = yaml.safe_load(stream)
    for iolet in state["Iolets"]:
        iolet["Radius"] = 1.5
        if iolet.get("Type") == "Inlet":
            iolet["Pressure"]["x"] = PRESSURE_DIFF_MMHG
        elif iolet.get("Type") == "Outlet":
            iolet["Pressure"]["x"] = 0.0
    with open(profile, "w") as stream:
        yaml.safe_dump(state, stream)
    subprocess.run(
        ["hlb-gmy-cli", "poiseuille_flow_test.pr2"],
        cwd=directory,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    xml_path = os.path.join(directory, "poiseuille_flow_test.xml")
    tree = ET.parse(xml_path)
    root = tree.getroot()
    root.find("simulation/steps").set("value", str(TOTAL_STEPS))
    root.find("simulation/step_length").set("value", str(TIME_STEP_S))
    properties = ET.SubElement(root, "properties")
    for filename, field_type, field_name in (
        ("velocity_40mm_in.dat", "velocity", "velocity_40mm_in"),
        ("shear_stress_40mm_in.dat", "shearstress", "shear_stress_40mm_in"),
    ):
        output = ET.SubElement(
            properties, "propertyoutput", file=filename, period=str(TOTAL_STEPS)
        )
        line = ET.SubElement(output, "geometry", type="line")
        ET.SubElement(line, "point", value="(-0.75e-3,0.0,10e-3)", units="m")
        ET.SubElement(line, "point", value="(0.75e-3,0.0,10e-3)", units="m")
        ET.SubElement(output, "field", type=field_type, name=field_name)
    tree.write(xml_path)


class TestPoiseuilleFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.viscosity = 4e-3  # HemeLB's default dynamic viscosity (Pa s)
        cls.pressure_diff = PRESSURE_DIFF_MMHG * 133.3223874  # Pa
        cls.pipe_length = 6e-2  # 60mm in m

        hemelb = os.environ.get("HEMELB_EXECUTABLE") or shutil.which("hemelb")
        if hemelb is None:
            raise unittest.SkipTest("hemelb not found; set HEMELB_EXECUTABLE")

        cls.orig_cwd = os.getcwd()
        cls.temp_dir = tempfile.mkdtemp("_HemeLB_RegressionTest")
        try:
            shutil.copy(hemelb, os.path.join(cls.temp_dir, "hemelb"))
            prepare_inputs(cls.temp_dir)
            command = (
                ["mpirun"]
                + shlex.split(os.environ.get("MPIRUN_FLAGS", ""))
                + [
                    "-np",
                    "4",
                    os.path.join(cls.temp_dir, "hemelb"),
                    "-in",
                    "poiseuille_flow_test.xml",
                    "-out",
                    "results",
                ]
            )
            result = subprocess.run(
                command,
                cwd=cls.temp_dir,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"HemeLB run failed (exit {result.returncode}):\n{result.stdout}"
                )
        except Exception:
            shutil.rmtree(cls.temp_dir, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.orig_cwd)
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def _result_path(self, filename):
        return os.path.join(self.temp_dir, "results", "Extracted", filename)

    def test_output_files_created(self):
        self.assertTrue(os.path.isfile(self._result_path("velocity_40mm_in.dat")))
        self.assertTrue(os.path.isfile(self._result_path("shear_stress_40mm_in.dat")))

    def compute_analytical_velocity(self, radial_dist, radius):
        return (
            (1 / (4 * self.viscosity))
            * (self.pressure_diff / self.pipe_length)
            * max(0.0, pow(radius, 2) - pow(radial_dist, 2))
        )

    def compute_analytical_shear_stress(self, radial_dist):
        # For steady Poiseuille flow, tau(r) = (dP / (2 L)) * r.
        return 0.5 * (self.pressure_diff / self.pipe_length) * radial_dist

    def test_velocity_profile(self):
        filename = self._result_path("velocity_40mm_in.dat")
        propFile = ExtractedProperty(filename)
        self.assertEqual(list(propFile.times), [TOTAL_STEPS])

        for t in propFile.times:
            sites_along_line = propFile.GetByTimeStep(t)
            samples = sorted(
                (site.position[0], site.position[1], site.velocity_40mm_in[2])
                for site in sites_along_line
            )
            self.assertGreater(len(samples), 0)

            xs = [s[0] for s in samples]
            ys = [s[1] for s in samples]
            centre_x = 0.5 * (min(xs) + max(xs))
            centre_y = 0.5 * (min(ys) + max(ys))
            # With simple bounce-back, the wall sits half a lattice spacing
            # beyond the outermost fluid centres.
            radius = 0.5 * (max(xs) - min(xs)) + 0.5 * propFile.voxelSizeMetres

            analytical_solutions = [
                self.compute_analytical_velocity(
                    math.hypot(x - centre_x, y - centre_y), radius
                )
                for x, y, _ in samples
            ]
            computed_vels = [v for _, _, v in samples]
            self.assertGreater(max(computed_vels), 0.025)

            if plt is not None:
                plt.figure()
                plt.plot(xs, computed_vels, "o-", label="HemeLB")
                plt.plot(xs, analytical_solutions, "o-", label="Analytical")
                plt.xlabel("x coordinate (m)")
                plt.ylabel("Velocity along the z axis (m/s)")
                plt.legend()
                plt.savefig(
                    os.path.join(self.temp_dir, "poiseuille_velocity_profile.png")
                )
                plt.close()

            for analytical, (x_coord, _, computed) in zip(
                analytical_solutions, samples
            ):
                self.assertAlmostEqual(
                    analytical,
                    computed,
                    delta=2e-3,
                    msg=(
                        f"Velocity {computed} differs from analytical solution "
                        f"{analytical} at x={x_coord}"
                    ),
                )

    def test_shear_stress_profile(self):
        filename = self._result_path("shear_stress_40mm_in.dat")
        propFile = ExtractedProperty(filename)
        self.assertEqual(list(propFile.times), [TOTAL_STEPS])

        for t in propFile.times:
            sites_along_line = propFile.GetByTimeStep(t)
            samples = [
                (site.position[0], site.position[1], site.shear_stress_40mm_in)
                for site in sites_along_line
            ]
            xs = [s[0] for s in samples]
            ys = [s[1] for s in samples]
            centre_x = 0.5 * (min(xs) + max(xs))
            centre_y = 0.5 * (min(ys) + max(ys))

            # HemeLB reports wall shear stress on wall-adjacent sites and
            # NO_VALUE (+inf) on interior bulk fluid sites.
            wall_samples = [(x, y, tau) for x, y, tau in samples if math.isfinite(tau)]
            self.assertGreaterEqual(len(wall_samples), 2)
            for x_coord, y_coord, computed in wall_samples:
                radial_dist = math.hypot(x_coord - centre_x, y_coord - centre_y)
                analytical = self.compute_analytical_shear_stress(radial_dist)
                self.assertAlmostEqual(
                    analytical,
                    computed,
                    delta=0.05,
                    msg=(
                        f"Wall shear stress {computed} Pa differs from analytical "
                        f"{analytical} Pa at r={radial_dist}"
                    ),
                )


if __name__ == "__main__":
    unittest.main()

# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

# import numpy as np
import os.path
from xml.etree.ElementTree import Element, SubElement, ElementTree

# from .Profile import Profile, metre
from .Iolets import Inlet, Outlet
from .Vector import Vector


class XmlWriter(object):
    VERSION = 5
    STRESSTYPE = 1

    def __init__(self, profile):
        self.profile = profile
        return

    @staticmethod
    def indent(elem, level=0):
        i = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
            for elem in elem:
                XmlWriter.indent(elem, level + 1)
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i
        return

    def Write(self):
        root = Element("hemelbsettings", version=str(self.VERSION))
        self.DoSimulation(root)
        self.DoGeometry(root)
        self.DoIolets(root)
        self.DoVisualisation(root)
        self.DoInitialConditions(root)

        self.indent(root)
        ElementTree(root).write(
            self.profile.OutputXmlFile, encoding="US-ASCII", xml_declaration=True
        )

    def DoSimulation(self, root):
        sim = SubElement(root, "simulation")
        QuantityElement(sim, "step_length", self.profile.TimeStepSeconds, "s")
        QuantityElement(
            sim,
            "steps",
            round(self.profile.DurationSeconds / self.profile.TimeStepSeconds),
            "lattice",
        )
        ValueElement(sim, "stresstype", self.STRESSTYPE)
        QuantityElement(sim, "voxel_size", self.profile.VoxelSizeMetres, "m")
        QuantityElement(sim, "origin", self.profile.OriginMetres, "m")
        return

    def DoGeometry(self, root):
        geom = SubElement(root, "geometry")
        data = SubElement(geom, "datafile")
        data.set(
            "path",
            os.path.relpath(
                self.profile.OutputGeometryFile,
                os.path.split(self.profile.OutputXmlFile)[0],
            ),
        )
        return geom

    def DoInitialConditions(self, root):
        ic = SubElement(root, "initialconditions")
        pressure = SubElement(ic, "pressure")
        QuantityElement(pressure, "uniform", 0.0, "mmHg")
        return

    def DoProperties(self, root):
        SubElement(root, "properties")
        return

    def DoIolets(self, root):
        inlets = SubElement(root, "inlets")
        outlets = SubElement(root, "outlets")

        for io in self.profile.Iolets:
            if isinstance(io, Inlet):
                iolet = SubElement(inlets, "inlet")
            elif isinstance(io, Outlet):
                iolet = SubElement(outlets, "outlet")
            else:
                continue

            cond_type = getattr(io, "ConditionType", "pressure_cosine")
            period = float(self.profile.PulsePeriodSeconds)
            # Write whole numbers as before (value="1"), not as "1.0".
            period_value = int(period) if period.is_integer() else period
            radius_m = io.Radius * self.profile.StlFileUnit.SizeInMetres

            if cond_type == "pressure_cosine":
                condition = SubElement(
                    iolet, "condition", type="pressure", subtype="cosine"
                )
                QuantityElement(condition, "mean", io.Pressure.x, "mmHg")
                QuantityElement(condition, "amplitude", io.Pressure.y, "mmHg")
                QuantityElement(condition, "phase", io.Pressure.z, "rad")
                QuantityElement(condition, "period", period_value, "s")
            elif cond_type == "velocity_parabolic":
                condition = SubElement(
                    iolet, "condition", type="velocity", subtype="parabolic"
                )
                QuantityElement(condition, "radius", radius_m, "m")
                QuantityElement(condition, "maximum", io.MaxSpeed, "m/s")
            elif cond_type == "velocity_womersley":
                condition = SubElement(
                    iolet, "condition", type="velocity", subtype="womersley"
                )
                QuantityElement(condition, "radius", radius_m, "m")
                QuantityElement(
                    condition,
                    "pressure_gradient_amplitude",
                    io.PressureGradientAmplitude,
                    "mmHg/m",
                )
                QuantityElement(condition, "period", period_value, "s")
                QuantityElement(
                    condition,
                    "womersley_number",
                    io.WomersleyNumber,
                    "dimensionless",
                )
            else:
                raise ValueError("Unsupported iolet condition type: %r" % cond_type)

            QuantityElement(iolet, "normal", io.Normal, "dimensionless")

            # Scale the centre to metres
            centre = Vector()
            for dim in ("x", "y", "z"):
                setattr(
                    centre,
                    dim,
                    getattr(io.Centre, dim) * self.profile.StlFileUnit.SizeInMetres,
                )

            QuantityElement(iolet, "position", centre, "m")
            continue
        return

    def DoVisualisation(self, root):
        vis = SubElement(root, "visualisation")

        QuantityElement(vis, "centre", Vector(0.0, 0.0, 0.0), "m")

        orientation = SubElement(vis, "orientation")
        QuantityElement(orientation, "longitude", 45.0, "deg")
        QuantityElement(orientation, "latitude", 45.0, "deg")

        display = SubElement(vis, "display", zoom="1.0", brightness="0.03")

        range = SubElement(vis, "range")
        QuantityElement(range, "maxvelocity", 0.1, "m/s")
        QuantityElement(range, "maxstress", 0.1, "Pa")

        return

    pass


def ValueElement(parent, name, value):
    return SubElement(parent, name, value=str(value))


def QuantityElement(parent, name, value, units):
    return SubElement(parent, name, value=str(value), units=units)

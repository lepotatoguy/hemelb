# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

import numpy as np
import pytest

from HlbGmyTool.Model.Iolets import Inlet, Iolet
from HlbGmyTool.Model.Vector import Vector


def test_pressure_equation_formats_valid_values():
    inlet = Inlet()
    assert inlet.PressureEquation == "p = 0 + 0 cos(wt + 0 rad)"


def test_pressure_equation_shows_phase_in_radians():
    # HemeLB uses the phase in radians (XmlWriter writes units="rad"), so the
    # GUI must not label it in degrees.
    inlet = Inlet()
    inlet.Pressure.x, inlet.Pressure.y, inlet.Pressure.z = 80.0, 5.0, 1.5708
    assert inlet.PressureEquation == "p = 80 + 5 cos(wt + 1.5708 rad)"


def test_pressure_equation_preserves_small_pressures():
    inlet = Inlet()
    inlet.Pressure.x, inlet.Pressure.y, inlet.Pressure.z = 0.02, 0.005, 0.5
    assert inlet.PressureEquation == "p = 0.02 + 0.005 cos(wt + 0.5 rad)"


def test_pressure_equation_reports_invalid_values():
    inlet = Inlet()
    inlet.Pressure.x = "invalid"

    with pytest.raises(TypeError):
        _ = inlet.PressureEquation


def test_pressure_equation_does_not_hide_unexpected_failures():
    class BrokenPressure:
        @property
        def x(self):
            raise RuntimeError("pressure failed")

    inlet = Inlet()
    object.__setattr__(inlet, "Pressure", BrokenPressure())

    with pytest.raises(RuntimeError, match="pressure failed"):
        _ = inlet.PressureEquation


def test_intersection_uses_radius_squared():
    iolet = Iolet(
        Centre=Vector(0.0, 0.0, 0.0), Normal=Vector(0.0, 0.0, 1.0), Radius=2.0
    )

    t, point = iolet.IntersectWithLine(
        np.array([1.5, 0.0, -1.0]), np.array([1.5, 0.0, 1.0])
    )

    assert t == pytest.approx(0.5)
    assert point == pytest.approx(np.array([1.5, 0.0, 0.0]))


def test_intersection_rejects_hit_outside_segment():
    iolet = Iolet(
        Centre=Vector(0.0, 0.0, 0.0), Normal=Vector(0.0, 0.0, 1.0), Radius=2.0
    )

    t, point = iolet.IntersectWithLine(
        np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 2.0])
    )

    assert t == np.finfo(float).max
    assert point is None


def test_velocity_condition_equations_and_yaml_schema():
    default_inlet = Inlet()
    default_yaml = default_inlet.Yamlify()
    assert "ConditionType" not in default_yaml
    assert "MaxSpeed" not in default_yaml

    parabolic = Inlet(ConditionType="velocity_parabolic", MaxSpeed=0.25)
    assert parabolic.PressureEquation == "v_max = 0.25 m/s (parabolic)"
    parabolic_yaml = parabolic.Yamlify()
    assert parabolic_yaml["ConditionType"] == "velocity_parabolic"
    reloaded = Inlet()
    reloaded.LoadFrom(parabolic_yaml)
    assert reloaded.ConditionType == "velocity_parabolic"
    assert reloaded.MaxSpeed == pytest.approx(0.25)

    womersley = Inlet(
        ConditionType="velocity_womersley",
        PressureGradientAmplitude=12.5,
        WomersleyNumber=3.2,
    )
    assert womersley.PressureEquation == "dP/dx = 12.5 mmHg/m, alpha = 3.2"
    womersley_yaml = womersley.Yamlify()
    assert womersley_yaml["ConditionType"] == "velocity_womersley"
    reloaded_w = Inlet()
    reloaded_w.LoadFrom(womersley_yaml)
    assert reloaded_w.PressureGradientAmplitude == pytest.approx(12.5)
    assert reloaded_w.WomersleyNumber == pytest.approx(3.2)

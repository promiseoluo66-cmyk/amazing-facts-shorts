"""RED contract tests for deterministic 2D skeletal joint transforms."""
import importlib

import pytest


def _module():
    name = "scripts.stickman.character_svg.transforms"
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(
            f"RED: expected joint-transform module {name!r} is not implemented "
            f"(missing module: {exc.name})",
            pytrace=False,
        )


@pytest.mark.parametrize(
    ("point", "pivot", "degrees", "expected"),
    [
        ((10.0, 0.0), (0.0, 0.0), 90.0, (0.0, 10.0)),
        ((0.0, 10.0), (0.0, 0.0), -90.0, (10.0, 0.0)),
        ((15.0, 10.0), (10.0, 10.0), 180.0, (5.0, 10.0)),
        ((12.0, 14.0), (12.0, 14.0), 37.0, (12.0, 14.0)),
    ],
)
def test_joint_rotation_keeps_the_pivot_fixed(point, pivot, degrees, expected):
    transforms = _module()
    actual = transforms.rotate_point(point, pivot, degrees)

    assert actual == pytest.approx(expected, abs=1e-7)


def test_rotation_matrix_maps_a_point_around_its_joint_anchor():
    transforms = _module()
    matrix = transforms.rotation_matrix(90.0, pivot=(10.0, 20.0))

    assert len(matrix) == 6
    a, b, c, d, e, f = matrix
    x, y = 20.0, 20.0
    assert (a * x + c * y + e, b * x + d * y + f) == pytest.approx((10.0, 30.0))


def test_invalid_non_finite_joint_angles_are_rejected():
    transforms = _module()

    with pytest.raises(ValueError, match="finite"):
        transforms.rotation_matrix(float("nan"), pivot=(0.0, 0.0))

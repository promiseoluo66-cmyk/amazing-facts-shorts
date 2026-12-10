"""RED contract tests for deterministic 2D skeletal joint transforms."""
import importlib
import unittest


class SVGTransformTests(unittest.TestCase):
    def load_module(self):
        name = "scripts.stickman.character_svg.transforms"
        try:
            return importlib.import_module(name)
        except ModuleNotFoundError as exc:
            self.fail(
                f"RED: expected joint-transform module {name!r} is not implemented "
                f"(missing module: {exc.name})"
            )

    def test_joint_rotation_keeps_the_pivot_fixed(self):
        transforms = self.load_module()
        cases = (
            ((10.0, 0.0), (0.0, 0.0), 90.0, (0.0, 10.0)),
            ((0.0, 10.0), (0.0, 0.0), -90.0, (10.0, 0.0)),
            ((15.0, 10.0), (10.0, 10.0), 180.0, (5.0, 10.0)),
            ((12.0, 14.0), (12.0, 14.0), 37.0, (12.0, 14.0)),
        )
        for point, pivot, degrees, expected in cases:
            with self.subTest(point=point, degrees=degrees):
                actual = transforms.rotate_point(point, pivot, degrees)
                self.assertAlmostEqual(actual[0], expected[0], places=7)
                self.assertAlmostEqual(actual[1], expected[1], places=7)

    def test_rotation_matrix_maps_a_point_around_its_joint_anchor(self):
        transforms = self.load_module()
        matrix = transforms.rotation_matrix(90.0, pivot=(10.0, 20.0))
        self.assertEqual(len(matrix), 6)
        a, b, c, d, e, f = matrix
        x, y = 20.0, 20.0
        self.assertAlmostEqual(a * x + c * y + e, 10.0, places=7)
        self.assertAlmostEqual(b * x + d * y + f, 30.0, places=7)

    def test_invalid_non_finite_joint_angles_are_rejected(self):
        transforms = self.load_module()
        with self.assertRaisesRegex(ValueError, "finite"):
            transforms.rotation_matrix(float("nan"), pivot=(0.0, 0.0))


if __name__ == "__main__":
    unittest.main()

"""Contract tests for the visual-only Stickman Engine JSON Schema."""
import unittest

from scripts.stickman.schema import SCHEMA_VERSION, load_scene_schema

try:
    from jsonschema import Draft202012Validator
except ImportError:  # The schema loader and structural tests remain stdlib-only.
    Draft202012Validator = None


def valid_document():
    return {
        "schema_version": 1,
        "source_script_sha256": "a" * 64,
        "scenes": [
            {
                "script_scene_index": index,
                "background": "paper",
                "layout": "center",
                "camera": "static",
                "motion": "none",
                "characters": [
                    {
                        "pose": "explaining",
                        "expression": "curious",
                        "action": "idle",
                        "interaction_target": None,
                        "layer": 20,
                        "x": 0.5,
                        "y": 0.65,
                        "scale": 1.0,
                        "facing": "right",
                    }
                ],
                "props": [
                    {"id": "prop_0", "kind": "heart", "x": 0.7, "y": 0.4, "scale": 0.8, "color": "accent", "layer": 10}
                ],
                "connectors": [],
            }
            for index in range(7)
        ],
    }


class StickmanSceneSchemaTests(unittest.TestCase):
    def setUp(self):
        self.schema = load_scene_schema()

    def test_schema_uses_draft_2020_12_and_version_one(self):
        self.assertEqual(self.schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(self.schema["properties"]["schema_version"]["const"], SCHEMA_VERSION)

    def test_root_and_nested_objects_reject_unknown_properties(self):
        self.assertIs(self.schema["additionalProperties"], False)
        for name in ("scene", "character", "prop", "connector"):
            self.assertIs(self.schema["$defs"][name]["additionalProperties"], False)

    def test_scene_count_and_visual_resource_limits_are_bounded(self):
        scenes = self.schema["properties"]["scenes"]
        self.assertEqual((scenes["minItems"], scenes["maxItems"]), (7, 9))
        scene = self.schema["$defs"]["scene"]["properties"]
        self.assertEqual(scene["characters"]["maxItems"], 3)
        self.assertEqual(scene["props"]["maxItems"], 8)
        self.assertEqual(scene["connectors"]["maxItems"], 8)

    def test_story_action_vocabulary_is_bounded_and_documented(self):
        actions = self.schema["$defs"]["character"]["properties"]["action"]["enum"]
        self.assertEqual(actions, [
            "idle", "walk", "wave", "point", "hold", "touch", "present",
            "sit", "stand", "run", "swim", "crouch", "climb", "celebrate",
            "think", "lie", "shrug",
        ])

    def test_model_output_has_no_free_form_text_or_executable_fields(self):
        scene_properties = self.schema["$defs"]["scene"]["properties"]
        self.assertNotIn("narration", self.schema["properties"])
        self.assertNotIn("caption", scene_properties)
        self.assertNotIn("text", scene_properties)
        self.assertNotIn("url", scene_properties)
        self.assertNotIn("code", scene_properties)
        self.assertNotIn("svg", scene_properties)

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_schema_is_valid_and_accepts_a_valid_scene_plan(self):
        Draft202012Validator.check_schema(self.schema)
        errors = list(Draft202012Validator(self.schema).iter_errors(valid_document()))
        self.assertEqual(errors, [])

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_schema_rejects_unapproved_text_and_unknown_visual_instructions(self):
        validator = Draft202012Validator(self.schema)
        extra_root_field = valid_document()
        extra_root_field["narration"] = "Model-authored narration"
        self.assertTrue(list(validator.iter_errors(extra_root_field)))

        extra_scene_field = valid_document()
        extra_scene_field["scenes"][0]["caption"] = "Invented claim"
        self.assertTrue(list(validator.iter_errors(extra_scene_field)))

        unknown_prop = valid_document()
        unknown_prop["scenes"][0]["props"][0]["kind"] = "arbitrary_external_asset"
        self.assertTrue(list(validator.iter_errors(unknown_prop)))

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_schema_rejects_out_of_range_coordinates_and_oversized_scene_lists(self):
        validator = Draft202012Validator(self.schema)
        bad_coordinate = valid_document()
        bad_coordinate["scenes"][0]["characters"][0]["x"] = 1.2
        self.assertTrue(list(validator.iter_errors(bad_coordinate)))

        too_many_scenes = valid_document()
        too_many_scenes["scenes"].extend(
            dict(too_many_scenes["scenes"][-1]) for _ in range(3)
        )
        self.assertEqual(len(too_many_scenes["scenes"]), 10)
        self.assertTrue(list(validator.iter_errors(too_many_scenes)))


    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_every_schema_field_is_declared_and_requiredness_is_explicit(self):
        expected = {
            "root": ({"schema_version", "source_script_sha256", "scenes"},
                     {"schema_version", "source_script_sha256", "scenes"}),
            "scene": ({"script_scene_index", "background", "layout", "camera", "motion",
                       "characters", "props", "connectors"},
                      {"script_scene_index", "background", "layout", "camera", "motion",
                       "characters", "props", "connectors"}),
            "character": ({"pose", "expression", "x", "y", "scale", "facing", "action",
                           "interaction_target", "layer"},
                          {"pose", "expression", "x", "y", "scale", "facing", "action",
                           "interaction_target", "layer"}),
            "prop": ({"kind", "x", "y", "scale", "rotation", "color", "id", "layer"},
                     {"kind", "x", "y", "scale", "id", "layer"}),
            "connector": ({"kind", "from_x", "from_y", "to_x", "to_y", "color", "layer"},
                          {"kind", "from_x", "from_y", "to_x", "to_y", "color", "layer"}),
        }
        actual = {
            "root": self.schema["properties"],
            **{name: self.schema["$defs"][name]["properties"]
               for name in ("scene", "character", "prop", "connector")},
        }
        documents = valid_document()
        documents["scenes"][0]["connectors"] = [{
            "kind": "arrow", "from_x": 0.2, "from_y": 0.3,
            "to_x": 0.7, "to_y": 0.8, "color": "accent", "layer": 15,
        }]
        samples = {
            "root": documents,
            "scene": documents["scenes"][0],
            "character": documents["scenes"][0]["characters"][0],
            "prop": documents["scenes"][0]["props"][0],
            "connector": documents["scenes"][0]["connectors"][0],
        }
        validator = Draft202012Validator(self.schema)
        for name, (fields, required) in expected.items():
            with self.subTest(object=name):
                self.assertEqual(set(actual[name]), fields)
                schema_required = (
                    set(self.schema.get("required", [])) if name == "root"
                    else set(self.schema["$defs"][name].get("required", []))
                )
                self.assertEqual(schema_required, required)
                self.assertTrue(required.issubset(samples[name]))
                for field in required:
                    broken = __import__("copy").deepcopy(documents)
                    target = {
                        "root": broken,
                        "scene": broken["scenes"][0],
                        "character": broken["scenes"][0]["characters"][0],
                        "prop": broken["scenes"][0]["props"][0],
                        "connector": broken["scenes"][0]["connectors"][0],
                    }[name]
                    del target[field]
                    self.assertTrue(list(validator.iter_errors(broken)),
                                    "%s.%s unexpectedly accepted when missing" % (name, field))

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_every_enum_field_accepts_all_allowlisted_values_and_rejects_unknown_values(self):
        import copy

        document = valid_document()
        document["scenes"][0]["connectors"] = [{
            "kind": "arrow", "from_x": 0.2, "from_y": 0.3,
            "to_x": 0.7, "to_y": 0.8, "color": "accent", "layer": 15,
        }]
        validator = Draft202012Validator(self.schema)
        cases = [
            ("scene", document["scenes"][0]),
            ("character", document["scenes"][0]["characters"][0]),
            ("prop", document["scenes"][0]["props"][0]),
            ("connector", document["scenes"][0]["connectors"][0]),
        ]
        for object_name, sample in cases:
            properties = self.schema["$defs"][object_name]["properties"]
            for field, definition in properties.items():
                if "enum" not in definition:
                    continue
                for value in definition["enum"]:
                    candidate = copy.deepcopy(document)
                    target = {
                        "scene": candidate["scenes"][0],
                        "character": candidate["scenes"][0]["characters"][0],
                        "prop": candidate["scenes"][0]["props"][0],
                        "connector": candidate["scenes"][0]["connectors"][0],
                    }[object_name]
                    target[field] = value
                    self.assertEqual(list(validator.iter_errors(candidate)), [],
                                     "%s.%s rejected allowed value %r" % (object_name, field, value))
                candidate = copy.deepcopy(document)
                target = {
                    "scene": candidate["scenes"][0],
                    "character": candidate["scenes"][0]["characters"][0],
                    "prop": candidate["scenes"][0]["props"][0],
                    "connector": candidate["scenes"][0]["connectors"][0],
                }[object_name]
                target[field] = "__not_allowlisted__"
                self.assertTrue(list(validator.iter_errors(candidate)),
                                "%s.%s accepted an unknown enum value" % (object_name, field))

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_all_coordinate_endpoints_and_interaction_ids_enforce_their_contracts(self):
        import copy

        document = valid_document()
        document["scenes"][0]["connectors"] = [{
            "kind": "arrow", "from_x": 0.2, "from_y": 0.3,
            "to_x": 0.7, "to_y": 0.8, "color": "accent", "layer": 15,
        }]
        validator = Draft202012Validator(self.schema)
        coordinate_targets = [
            ("character", "x"), ("character", "y"),
            ("prop", "x"), ("prop", "y"),
            ("connector", "from_x"), ("connector", "from_y"),
            ("connector", "to_x"), ("connector", "to_y"),
        ]
        for object_name, field in coordinate_targets:
            for value in (0, 1):
                candidate = copy.deepcopy(document)
                target = {
                    "character": candidate["scenes"][0]["characters"][0],
                    "prop": candidate["scenes"][0]["props"][0],
                    "connector": candidate["scenes"][0]["connectors"][0],
                }[object_name]
                target[field] = value
                self.assertEqual(list(validator.iter_errors(candidate)), [],
                                 "%s.%s rejected boundary %s" % (object_name, field, value))
            for value in (-0.001, 1.001):
                candidate = copy.deepcopy(document)
                target = {
                    "character": candidate["scenes"][0]["characters"][0],
                    "prop": candidate["scenes"][0]["props"][0],
                    "connector": candidate["scenes"][0]["connectors"][0],
                }[object_name]
                target[field] = value
                self.assertTrue(list(validator.iter_errors(candidate)),
                                "%s.%s accepted out-of-range value %s" % (object_name, field, value))

        for target_value in [None] + ["prop_%d" % index for index in range(8)]:
            candidate = copy.deepcopy(document)
            candidate["scenes"][0]["characters"][0]["interaction_target"] = target_value
            self.assertEqual(list(validator.iter_errors(candidate)), [])
        for target_value in ("prop_8", "prop_x", "", 0):
            candidate = copy.deepcopy(document)
            candidate["scenes"][0]["characters"][0]["interaction_target"] = target_value
            self.assertTrue(list(validator.iter_errors(candidate)))

        for prop_id in ("prop_%d" % index for index in range(8)):
            candidate = copy.deepcopy(document)
            candidate["scenes"][0]["props"][0]["id"] = prop_id
            self.assertEqual(list(validator.iter_errors(candidate)), [])
        candidate = copy.deepcopy(document)
        candidate["scenes"][0]["props"][0]["id"] = "prop_8"
        self.assertTrue(list(validator.iter_errors(candidate)))


    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_all_numeric_limits_and_script_digest_pattern_are_enforced(self):
        import copy

        document = valid_document()
        document["scenes"][0]["connectors"] = [{
            "kind": "arrow", "from_x": 0.2, "from_y": 0.3,
            "to_x": 0.7, "to_y": 0.8, "color": "accent", "layer": 15,
        }]
        validator = Draft202012Validator(self.schema)
        cases = [
            (("scenes", 0, "script_scene_index"), 0, 8, -1, 9),
            (("scenes", 0, "characters", 0, "scale"), 0.35, 1.5, 0.349, 1.501),
            (("scenes", 0, "characters", 0, "layer"), 0, 100, -1, 101),
            (("scenes", 0, "props", 0, "scale"), 0.2, 2, 0.199, 2.001),
            (("scenes", 0, "props", 0, "rotation"), -180, 180, -181, 181),
            (("scenes", 0, "props", 0, "layer"), 0, 100, -1, 101),
            (("scenes", 0, "connectors", 0, "layer"), 0, 100, -1, 101),
        ]
        for path, minimum, maximum, below, above in cases:
            for value in (minimum, maximum):
                candidate = copy.deepcopy(document)
                target = candidate
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = value
                self.assertEqual(list(validator.iter_errors(candidate)), [],
                                 "%s rejected inclusive bound %s" % (path, value))
            for value in (below, above):
                candidate = copy.deepcopy(document)
                target = candidate
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = value
                self.assertTrue(list(validator.iter_errors(candidate)),
                                "%s accepted out-of-range value %s" % (path, value))

        for digest in ("a" * 64, "0" * 64):
            candidate = copy.deepcopy(document)
            candidate["source_script_sha256"] = digest
            self.assertEqual(list(validator.iter_errors(candidate)), [])
        for digest in ("A" * 64, "g" * 64, "a" * 63, "a" * 65, ""):
            candidate = copy.deepcopy(document)
            candidate["source_script_sha256"] = digest
            self.assertTrue(list(validator.iter_errors(candidate)))

    @unittest.skipUnless(Draft202012Validator is not None, "jsonschema package is not installed in this environment")
    def test_each_scene_resource_collection_enforces_its_maximum(self):
        import copy

        validator = Draft202012Validator(self.schema)
        limits = (("characters", 3), ("props", 8), ("connectors", 8))
        for collection, maximum in limits:
            candidate = copy.deepcopy(valid_document())
            sample = candidate["scenes"][0][collection][0] if candidate["scenes"][0][collection] else None
            if sample is None:
                sample = {
                    "characters": {"pose": "standing", "expression": "neutral", "x": 0.5,
                                   "y": 0.6, "scale": 1.0, "facing": "right", "action": "idle",
                                   "interaction_target": None, "layer": 1},
                    "props": {"kind": "heart", "x": 0.5, "y": 0.5, "scale": 1.0,
                              "id": "prop_0", "layer": 1},
                    "connectors": {"kind": "line", "from_x": 0.1, "from_y": 0.1,
                                   "to_x": 0.9, "to_y": 0.9, "color": "accent", "layer": 1},
                }[collection]
            candidate["scenes"][0][collection] = [copy.deepcopy(sample) for _ in range(maximum)]
            self.assertEqual(list(validator.iter_errors(candidate)), [],
                             "%s rejected its maximum permitted count" % collection)
            candidate["scenes"][0][collection].append(copy.deepcopy(sample))
            self.assertTrue(list(validator.iter_errors(candidate)),
                            "%s accepted more than its maximum permitted count" % collection)


if __name__ == "__main__":
    unittest.main()

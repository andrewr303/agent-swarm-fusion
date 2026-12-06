"""Model selection is role-based, bounded to the provider and offline-testable."""
import unittest
from unittest.mock import patch

from fusion_swarm import model_routing


class ModelRoutingTests(unittest.TestCase):
    def test_role_tiers_select_only_configured_harness_models(self):
        models = ["azure/claude-opus-9", "opencode/claude-opus-6", "opencode/claude-opus-7",
                  "opencode/claude-sonnet-7", "opencode/claude-haiku-7", "opencode/claude-opus-8-image"]
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(model_routing.choose(models, "premium", "opencode"), "opencode/claude-opus-7")
            self.assertEqual(model_routing.choose(models, "worker", "opencode"), "opencode/claude-sonnet-7")
            self.assertEqual(model_routing.choose(models, "economy", "opencode"), "opencode/claude-haiku-7")

    def test_explicit_model_and_per_mode_override_avoid_auto_probe(self):
        with patch.dict("os.environ", {"FUSION_OPENCODE_MODEL": "generic",
                                      "FUSION_HEAVY_OPENCODE_MODEL": "custom"}, clear=True), \
                patch.object(model_routing.discovery, "discover") as discover:
            self.assertEqual(model_routing.resolve("opencode", mode="heavy", model="chosen").model, "chosen")
            self.assertEqual(model_routing.resolve("opencode", mode="heavy", model="auto").model, "custom")
            self.assertEqual(model_routing.resolve("opencode", mode="flow").model, "generic")
            discover.assert_not_called()

    def test_help_and_stale_catalogs_cannot_pick_guessed_models(self):
        for evidence in ({"dispatchable": False}, {"dispatchable": True, "stale": True},
                         {"dispatchable": True, "is_curated": True}):
            with self.subTest(evidence=evidence), patch.dict("os.environ", {}, clear=True), \
                    patch.object(model_routing.discovery, "cached", return_value={"models": ["grok-99"], **evidence}):
                self.assertEqual(model_routing.resolve("grok", probe=False).model, "")

    def test_formation_and_economy_role_precedence(self):
        self.assertEqual(model_routing.tier_for("worker", "council"), "premium")
        self.assertEqual(model_routing.tier_for("collector", "council"), "economy")
        self.assertEqual(model_routing.tier_for("worker", "heavy"), "worker")


if __name__ == "__main__":
    unittest.main()

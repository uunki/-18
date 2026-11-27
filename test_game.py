import unittest
from rpg.models import Character
from rpg.game import Battle

class BattleTests(unittest.TestCase):
    def setUp(self):
        self.hero = Character("test-hero", "Test Hero", rarity=4)
        self.enemy = Character("test-enemy", "Test Enemy", rarity=1)
        self.battle = Battle(self.hero, self.enemy)

    def test_initial_health_is_full(self):
        state = self.battle.snapshot()
        self.assertEqual(state["hero_hp"], state["hero_max_hp"])
        self.assertEqual(state["enemy_hp"], state["enemy_max_hp"])

    def test_attack_reduces_enemy_health(self):
        before = self.battle.snapshot()["enemy_hp"]
        self.battle.act("attack")
        self.assertLess(self.battle.snapshot()["enemy_hp"], before)

    def test_potion_restores_health(self):
        state = self.battle.snapshot()
        state["hero_hp"] -= 20
        before = state["hero_hp"]
        self.battle.act("potion")
        self.assertGreater(self.battle.snapshot()["hero_hp"], before)

    def test_save_snapshot_contains_history(self):
        self.battle.act("defend")
        self.assertTrue(self.battle.snapshot()["history"])

if __name__ == "__main__":
    unittest.main()

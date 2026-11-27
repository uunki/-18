import random

class Battle:
    """Turn-based battle rules and state, independent from the GUI."""
    def __init__(self, hero, enemy=None, state=None):
        self.hero_template = hero
        self.enemy_template = enemy
        hs = hero.battle_stats()
        es = (enemy.battle_stats() if enemy else {"max_hp": 105, "attack": 17, "defense": 6, "potions": 0})
        self.state = state or {
            "hero_name": hero.name,
            "enemy_name": enemy.name if enemy else "Training Slime",
            "hero_max_hp": hs["max_hp"], "hero_hp": hs["max_hp"],
            "hero_attack": hs["attack"], "hero_defense": hs["defense"], "potions": 2,
            "enemy_max_hp": es["max_hp"], "enemy_hp": es["max_hp"],
            "enemy_attack": es["attack"], "enemy_defense": es["defense"],
            "turn": 1, "finished": False, "result": "", "history": ["The battle begins!"]
        }

    def act(self, action):
        s = self.state
        if s["finished"]:
            return "The battle has already ended."
        if action == "attack":
            damage = max(1, s["hero_attack"] + random.randint(-3, 4) - s["enemy_defense"])
            s["enemy_hp"] = max(0, s["enemy_hp"] - damage)
            message = f'{s["hero_name"]} attacks and deals {damage} damage.'
        elif action == "defend":
            s["hero_defense"] += 5
            message = f'{s["hero_name"]} takes a defensive stance (+5 defense for the next enemy attack).'
        elif action == "potion":
            if s["potions"] <= 0:
                return "No healing potions left."
            healed = min(35, s["hero_max_hp"] - s["hero_hp"])
            if healed <= 0:
                return "Health is already full."
            s["hero_hp"] += healed
            s["potions"] -= 1
            message = f'{s["hero_name"]} restores {healed} HP.'
        else:
            return "Unknown action."
        s["history"].append(f'Turn {s["turn"]}: {message}')
        if s["enemy_hp"] <= 0:
            s["finished"], s["result"] = True, "Victory"
            s["history"].append("Victory! The enemy has been defeated.")
            return message
        enemy_damage = max(1, s["enemy_attack"] + random.randint(-2, 3) - s["hero_defense"])
        s["hero_hp"] = max(0, s["hero_hp"] - enemy_damage)
        s["history"].append(f'{s["enemy_name"]} strikes back for {enemy_damage} damage.')
        # Defense bonus lasts for only one enemy response.
        if action == "defend":
            s["hero_defense"] = max(0, s["hero_defense"] - 5)
        if s["hero_hp"] <= 0:
            s["finished"], s["result"] = True, "Defeat"
            s["history"].append("Defeat. Your character has fallen.")
        s["turn"] += 1
        return message

    def snapshot(self):
        return self.state

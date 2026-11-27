from dataclasses import dataclass, asdict
from typing import Optional

@dataclass
class Character:
    id: str
    name: str
    element: str = "Unknown"
    weapon: str = "Unknown"
    nation: str = "Unknown"
    rarity: int = 4
    description: str = ""
    portrait: str = ""
    custom: bool = False

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        allowed = {k: data[k] for k in cls.__dataclass_fields__ if k in data}
        return cls(**allowed)

    def battle_stats(self):
        # RPG balance: rarity is clamped to avoid extreme values.
        stars = max(1, min(int(self.rarity or 4), 5))
        return {
            "max_hp": 90 + stars * 12,
            "attack": 12 + stars * 3,
            "defense": 4 + stars * 2,
            "potions": 2
        }

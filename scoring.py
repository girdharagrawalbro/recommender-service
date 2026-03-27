import math
import time

ACTION_WEIGHTS = {
    "view": 1.0,
    "like": 3.0,
    "save": 5.0,
    "share": 4.0,
    "comment": 3.5,
    "search": 2.0,
    "follow": 4.5,
}

def get_action_weight(action: str) -> float:
    return ACTION_WEIGHTS.get(action, 1.0)

def time_decay(timestamp: float, half_life_hours: float = 72.0) -> float:
    """
    Exponential decay:
    after 72 hours, score becomes ~50%
    """
    now = time.time()
    age_hours = max((now - timestamp) / 3600, 0)
    decay = math.exp(-math.log(2) * age_hours / half_life_hours)
    return decay

def weighted_event_score(action: str, timestamp: float) -> float:
    return get_action_weight(action) * time_decay(timestamp)
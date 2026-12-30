"""From per-task scores to on-chain weights.

Each task gives a miner ``delta = score - baseline``: what it got right beyond the free content-order tagger
the validator runs on the same file. Deltas feed an exponential moving average per hotkey (a new hotkey on a
UID starts from zero). Weights are the positive averages raised to a power, so the best reading path earns
more than a crowd of near copies, then normalised. When no miner beats the baseline the weight goes to the
owner UID and is burned, so emissions never pay for free-tool output.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ALPHA = 0.08  # EMA step per task
POWER = 2.0  # sharpening
MIN_TASKS = 5  # a miner needs this many scored tasks before it can earn


@dataclass
class MinerState:
    hotkey: str
    ema: float = 0.0
    tasks: int = 0
    last_score: float = 0.0
    last_baseline: float = 0.0
    last_latency: float = 0.0
    failures: int = 0
    strategy: str = ""
    history: list = field(default_factory=list)  # recent (block, score, baseline)

    def as_dict(self) -> dict:
        return {"hotkey": self.hotkey, "ema": round(self.ema, 5), "tasks": self.tasks,
                "last_score": round(self.last_score, 4), "last_baseline": round(self.last_baseline, 4),
                "last_latency": round(self.last_latency, 3), "failures": self.failures, "strategy": self.strategy,
                "history": self.history[-40:]}


class Book:
    def __init__(self) -> None:
        self.miners: dict[int, MinerState] = {}

    def get(self, uid: int, hotkey: str) -> MinerState:
        st = self.miners.get(uid)
        if st is None or st.hotkey != hotkey:
            st = MinerState(hotkey)
            self.miners[uid] = st
        return st

    def update(self, uid: int, hotkey: str, score: float, baseline: float, latency: float, block: int,
               strategy: str = "") -> MinerState:
        st = self.get(uid, hotkey)
        delta = score - baseline
        st.ema = (1 - ALPHA) * st.ema + ALPHA * delta
        st.tasks += 1
        st.last_score, st.last_baseline, st.last_latency = score, baseline, latency
        if strategy:
            st.strategy = strategy[:40]
        if score == 0.0:
            st.failures += 1
        st.history.append([block, round(score, 4), round(baseline, 4)])
        del st.history[:-40]
        return st

    def weights(self, owner_uid: int, live_uids: set[int]) -> dict[int, float]:
        raw = {uid: max(0.0, st.ema) ** POWER for uid, st in self.miners.items()
               if uid in live_uids and st.tasks >= MIN_TASKS and uid != owner_uid}
        total = sum(raw.values())
        if total <= 0:
            return {owner_uid: 1.0}
        return {uid: v / total for uid, v in raw.items() if v > 0}

    def to_json(self) -> dict:
        return {str(uid): st.as_dict() for uid, st in self.miners.items()}

    @classmethod
    def from_json(cls, data: dict) -> Book:
        b = cls()
        for uid, d in (data or {}).items():
            try:
                st = MinerState(str(d["hotkey"]), float(d.get("ema", 0.0)), int(d.get("tasks", 0)),
                                float(d.get("last_score", 0.0)), float(d.get("last_baseline", 0.0)),
                                float(d.get("last_latency", 0.0)), int(d.get("failures", 0)),
                                str(d.get("strategy", ""))[:40], list(d.get("history", []))[-40:])
                b.miners[int(uid)] = st
            except (KeyError, TypeError, ValueError):
                continue
        return b

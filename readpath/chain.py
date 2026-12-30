"""The few chain reads and writes the subnet needs, on the bittensor 11 SDK."""

from __future__ import annotations

from dataclasses import dataclass

from .protocol import ip_to_str


@dataclass
class Peer:
    uid: int
    hotkey: str
    coldkey: str
    stake: float
    validator_permit: bool
    ip: str | None
    port: int
    incentive: float
    last_update: int


@dataclass
class Snapshot:
    netuid: int
    block: int
    peers: list[Peer]
    owner_hotkey: str | None

    def by_hotkey(self, hotkey: str) -> Peer | None:
        return next((p for p in self.peers if p.hotkey == hotkey), None)

    def validators(self, min_stake: float = 0.0) -> set[str]:
        return {p.hotkey for p in self.peers if p.validator_permit and p.stake >= min_stake}


def _f(v) -> float:
    """A plain number from a float, an int or a unit-tagged Balance (TAO or a subnet's alpha)."""
    if isinstance(v, (int, float)):
        return float(v)
    rao = getattr(v, "rao", None)
    if isinstance(rao, int):
        return rao / 1e9
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def snapshot(sub, netuid: int) -> Snapshot:
    import bittensor as bt

    block = int(sub.query(bt.storage.System.Number, []))
    peers = []
    for n in sub.neurons.all(netuid=netuid):
        raw = n.raw or {}
        ax = raw.get("axon_info") or {}
        ip = ip_to_str(ax.get("ip", 0), ax.get("ip_type", 0)) if ax.get("ip") else None
        peers.append(Peer(uid=int(n.uid), hotkey=str(n.hotkey), coldkey=str(n.coldkey), stake=_f(n.total_stake),
                          validator_permit=bool(n.validator_permit), ip=ip, port=int(ax.get("port", 0) or 0),
                          incentive=_f(raw.get("incentive", 0.0)), last_update=int(n.last_update or 0)))
    owner = None
    try:
        owner = str(sub.query(bt.storage.SubtensorModule.SubnetOwnerHotkey, [netuid]))
    except Exception:
        owner = None
    return Snapshot(netuid, block, peers, owner)


def serve_axon(sub, wallet, netuid: int, ip: str, port: int):
    import ipaddress

    import bittensor as bt

    version = 6 if ipaddress.ip_address(ip).version == 6 else 4
    return sub.execute(bt.ServeAxon(netuid=netuid, ip=ip, port=port, protocol=version), wallet)


def set_weights(netuid: int, weights: dict[int, float], wallet_name: str, hotkey: str, network: str):
    import bittensor as bt

    return bt.set_weights(netuid, weights, wallet=wallet_name, hotkey=hotkey, network=network)

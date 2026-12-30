# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""Bring an owned testnet subnet to a working Readpath network. Safe to run again: each step checks first.

    python scripts/testnet_setup.py --netuid N --wallet <coldkey wallet> --validator <hotkey> \
        --miner <hotkey> --miner <hotkey> ... [--stake 0.3] [--site https://...] [--yes]

Steps: subnet identity, commit-reveal weights on, start call, register each miner hotkey by burn and stake the
validator hotkey when it has no validator permit. Without --yes every step is planned (fee and effects) only.
"""

from __future__ import annotations

import argparse
import json

import bittensor as bt

from readpath import chain


def run(sub, intent, wallet, yes: bool, label: str) -> dict:
    plan = sub.plan(intent, wallet)
    row = {"step": label, "ok": bool(getattr(plan, "ok", True)), "fee": str(getattr(plan, "fee", ""))}
    if yes and row["ok"]:
        res = sub.execute(intent, wallet)
        row["submitted"] = True
        row["success"] = bool(getattr(res, "success", False))
        err = getattr(res, "error", None)
        if err is not None:
            row["error"] = str(getattr(err, "code", err))
    print(json.dumps(row))
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netuid", type=int, required=True)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--validator", required=True)
    ap.add_argument("--miner", action="append", default=[])
    ap.add_argument("--stake", type=float, default=0.3)
    ap.add_argument("--site", default="")
    ap.add_argument("--repo", default="https://github.com/zkdobby/readpath")
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()

    sub = bt.Subtensor(args.network)
    cold = bt.Wallet(name=args.wallet, hotkey=args.validator)
    snap = chain.snapshot(sub, args.netuid)
    print(json.dumps({"netuid": args.netuid, "block": snap.block, "neurons": len(snap.peers),
                      "owner_hotkey": snap.owner_hotkey}))

    run(sub, bt.SetSubnetIdentity(
        netuid=args.netuid, subnet_name="Readpath", github_repo=args.repo,
        subnet_contact="zkasuran@gmail.com", subnet_url=args.site,
        description="Miners tag PDFs so screen readers read them right. Validators score the reading path."),
        cold, args.yes, "identity")
    run(sub, bt.SetHyperparameter(netuid=args.netuid, name="commit_reveal_weights_enabled", value=True),
        cold, args.yes, "commit_reveal_weights_enabled")
    run(sub, bt.StartCall(netuid=args.netuid), cold, args.yes, "start_call")

    have = {p.hotkey for p in snap.peers}
    for hk in args.miner:
        w = bt.Wallet(name=args.wallet, hotkey=hk)
        ss58 = w.hotkey.ss58_address
        if ss58 in have:
            print(json.dumps({"step": f"register {hk}", "skip": "already registered"}))
            continue
        run(sub, bt.BurnedRegister(netuid=args.netuid, hotkey_ss58=ss58), cold, args.yes, f"register {hk}")

    val = snap.by_hotkey(cold.hotkey.ss58_address)
    if val is None or not val.validator_permit:
        run(sub, bt.AddStake(hotkey_ss58=cold.hotkey.ss58_address, netuid=args.netuid, amount_tao=args.stake),
            cold, args.yes, f"stake {args.stake} TAO on the validator")
    else:
        print(json.dumps({"step": "stake", "skip": "validator already has a permit", "stake": val.stake}))


if __name__ == "__main__":
    main()

# Run Readpath

Readpath runs on the bittensor 11 SDK (`bittensor==11.3.18`). Validators and miners talk over hotkey-signed
HTTP (`btauth/1`, the SDK's replacement for axon and dendrite), so a miner is a small web server.

## Install

```sh
git clone https://github.com/zkdobby/readpath && cd readpath
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
./verify.sh            # lint, tests, web build and audit; prints ALL GREEN
```

## Run a miner

```sh
btcli subnets register --netuid <NETUID> -w <wallet> -H <hotkey> --network test
python -m neurons.miner --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \
    --port 8901 --strategy plus --serve --external-ip <your public IPv4 or IPv6>
```

The miner listens on `0.0.0.0` by default. Pass `--bind ::` to listen on IPv6 when you publish an IPv6 address.

`--serve` publishes `ip:port` on chain once. The miner answers `POST /v1/remediate` only for requests signed by
a hotkey that holds a validator permit on the subnet and addressed to its own hotkey. `GET /health` reports the
strategy and how many requests it served. `--strategy` picks a reference tagger: `naive` (content order, earns
nothing), `layout` (columns, lists, joins) or `plus` (adds artifacts, ruled tables with header scope and chart
alt text). A competitive miner replaces the tagger with its own.

## Run a validator

```sh
python -m neurons.validator --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \
    --state state/validator --sample 8 --interval 60 --weights-every 120
```

Each round builds one task per sampled miner from a secret seed in `state/validator/secret.bin` (created with
mode 600 on first run), scores the answers in a sandbox and writes `state/validator/book.json`. Weights go on
chain every `--weights-every` blocks through `bt.set_weights`, which uses commit-reveal when the subnet enables it.

## Try it without a chain

```sh
python -m neurons.miner --wallet w --hotkey m1 --port 8911 --bind 127.0.0.1 --strategy naive --allow <validator ss58>
python -m neurons.miner --wallet w --hotkey m2 --port 8913 --bind 127.0.0.1 --strategy plus --allow <validator ss58>
python -m neurons.validator --wallet w --hotkey v --state /tmp/rp --interval 0 --rounds 10 \
    --target 1,<m1 ss58>,http://127.0.0.1:8911 --target 2,<m2 ss58>,http://127.0.0.1:8913
```

## Run the gateway and the web app

```sh
READPATH_MODE=local uvicorn gateway.app:app --port 8787      # reference miners in process
cd web && VITE_API_BASE=http://127.0.0.1:8787 npm run dev     # app at http://localhost:5173/app/
```

With `READPATH_MODE=subnet` and the validator's wallet, state and netuid in `READPATH_WALLET`, `READPATH_HOTKEY`,
`READPATH_STATE` and `READPATH_NETUID`, the gateway sends files to the top three miners by moving average instead.

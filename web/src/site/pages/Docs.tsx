// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useLayoutEffect, useState } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { REPO_URL } from "../../shared/config";
import { Container } from "../../shared/Container";
import { PathLine } from "../../shared/PathLine";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { DocsCode } from "./DocsCode";
import "./Docs.css";

const sections = {
  api: "API", protocol: "Protocol", miner: "Miner", validator: "Validator", gateway: "Gateway", scoring: "Scoring",
};

function Contents() {
  const [active, setActive] = useState("api");
  useLayoutEffect(() => {
    const headings = Object.keys(sections).map(id => document.getElementById(id)!);
    // The browser can resolve an incoming fragment before React mounts its target.
    const target = headings.find(h => `#${h.id}` === location.hash);
    if (target) {
      target.focus({ preventScroll: true });
      target.scrollIntoView();
    }

    const root = document.documentElement;
    let line = 0;
    function track() {
      const atEnd = window.scrollY + window.innerHeight >= root.scrollHeight - 1;
      const current = atEnd ? headings.at(-1) : headings.findLast(h => h.getBoundingClientRect().top <= line);
      setActive(current?.id ?? "api");
    }
    function resize() {
      line = parseFloat(getComputedStyle(root).scrollPaddingTop) + 32;
      track();
    }
    resize();
    window.addEventListener("resize", resize);
    window.addEventListener("scroll", track, { passive: true });
    return () => {
      window.removeEventListener("resize", resize);
      window.removeEventListener("scroll", track);
    };
  }, []);

  return (
    <nav className="docs-nav" aria-label="On this page">
      <strong>On this page</strong>
      {Object.entries(sections).map(([id, label]) => (
        <a key={id} href={`#${id}`} aria-current={active === id ? "location" : undefined}>{label}</a>
      ))}
    </nav>
  );
}

const routes = [
  ["GET /api/health", <code>{"{ok, version, mode, netuid}"}</code>],
  ["GET /api/samples", <code>{"{samples: [{id, title, kind, pages, columns}]}"}</code>],
  ["GET /api/samples/{id}", <code>{"{id, title, pages, job, page_urls, before: Reading}"}</code>],
  ["POST /api/samples/{id}/remediate", <><code>RemediateResult</code> with <code>score</code> and <code>baseline</code></>],
  ["POST /api/remediate", <><code>RemediateResult</code> with page confidence instead of a score</>],
  ["GET /api/jobs/{job}/pages/{n}.png", "Page image at 1.5x scale (PNG)"],
  ["GET /api/jobs/{job}/tagged.pdf", "The chosen tagged PDF"],
  ["GET /api/subnet", <><code>SubnetState</code> with miners, weights and recent scored tasks</>],
  ["GET /api/tasks/{task_id}", <><code>TaskDetail</code> with both readings for a scored task</>],
] as const;

function Api() {
  return (
    <Section>
      <h2 id="api" tabIndex={-1}>Gateway API</h2>
      <p>Send the PDF bytes as <code>application/pdf</code> to <code>POST /api/remediate</code> (up to 8 MB).
        When <code>status</code> is <code>done</code>, compare <code>before</code> with <code>after</code> and
        download the result from <code>tagged_url</code>.</p>
      <Card className="docs-table">
        <table aria-label="Gateway routes">
          <thead><tr><th scope="col">Route</th><th scope="col">Returns</th></tr></thead>
          <tbody>{routes.map(([route, result]) => (
            <tr key={route}>
              <th scope="row"><code><b>{route.split(" ")[0]}</b> {route.split(" ")[1]}</code></th>
              <td>{result}</td>
            </tr>
          ))}</tbody>
        </table>
      </Card>
      <p>Responses use JSON except for PNG and PDF downloads. Each <code>Reading</code> lists
        the <code>utterances</code> in spoken order. Map their <code>boxes</code> to <code>page_sizes[n]</code> in
        PDF points from the bottom left.</p>
      <p>Check <code>source</code>: <code>reference</code> means the gateway ran reference miners.
        With <code>subnet</code> the testnet miners answered.</p>
    </Section>
  );
}

function Protocol() {
  return (
    <Section>
      <h2 id="protocol" tabIndex={-1}>Miner wire protocol</h2>
      <p>Validators send JSON to <code>POST /v1/remediate</code> on the miner. Sign the exact request bytes
        for the receiving hotkey with the Bittensor SDK (<code>btauth/1</code>). The miner checks the signature,
        the receiver and the validator permit before tagging.</p>
      <h3>Signed request headers</h3>
      <ul className="docs-headers">
        <li><code>X-Bittensor-Hotkey</code> Validator hotkey</li>
        <li><code>X-Bittensor-Receiver</code> Miner hotkey</li>
        <li><code>X-Bittensor-Nonce</code> Fresh nonce for this request</li>
        <li><code>X-Bittensor-Crypto</code> Signature scheme (sr25519)</li>
        <li><code>X-Bittensor-Signature</code> Validator signature</li>
      </ul>
      <p>Keep each PDF within <strong>8 MB</strong> and <strong>40 pages</strong>. The validator sets
        a <strong>25 s deadline</strong>. Replace the placeholders below with the full base64 strings.
        Echo the same <code>task_id</code> in the response.</p>
      <DocsCode label="Request JSON" text={JSON.stringify({
        spec: 1, task_id: "budget_01", pdf_b64: "<base64 PDF>", lang: "en-US", deadline_ms: 25000,
      }, null, 2)} />
      <DocsCode label="Response JSON" text={JSON.stringify({
        spec: 1, task_id: "budget_01", tagged_pdf_b64: "<base64 tagged PDF>", strategy: "readpath-plus",
      }, null, 2)} />
    </Section>
  );
}

function RunGuides() {
  return (
    <>
      <Section>
        <h2 id="miner" tabIndex={-1}>Run a miner</h2>
        <p><a href="#gateway">Install Readpath</a> first. Replace the angle brackets and their contents with
          your testnet subnet ID, wallet name, hotkey name and public IP address. Register the hotkey with
          the Bittensor CLI and start the server.</p>
        <DocsCode label="Testnet miner" text={String.raw`btcli subnets register --netuid <NETUID> -w <wallet> -H <hotkey> --network test
python -m neurons.miner --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \
    --port 8901 --strategy plus --serve --external-ip <your public IPv4 or IPv6>`} />
        <p><code>--serve</code> publishes the address and port on chain. Check <code>GET /health</code> on
          the miner for its strategy and request count. The <code>plus</code> strategy tags table headers,
          skips running headers and describes charts. Replace the tagger to compete.</p>
      </Section>
      <Section>
        <h2 id="validator" tabIndex={-1}>Run a validator</h2>
        <p>After <a href="#gateway">installation</a>, set the wallet, hotkey and subnet ID for a testnet
          validator with a permit. Each round creates a different PDF for each sampled miner.</p>
        <DocsCode label="Testnet validator" text={String.raw`python -m neurons.validator --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \
    --state state/validator --sample 8 --interval 60 --weights-every 120`} />
        <p>The validator scores replies in a sandbox and writes <code>state/validator/book.json</code>.
          This command sets weights every 120 blocks through <code>bt.set_weights</code>.</p>
      </Section>
      <Section>
        <h2 id="gateway" tabIndex={-1}>Run the gateway and web app</h2>
        <p>Install Readpath with Python 3.12 and <code>uv</code>. The project pins <code>bittensor==11.3.18</code>.</p>
        <DocsCode label="Install Readpath" text={`git clone ${REPO_URL} && cd readpath
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
./verify.sh            # lint, tests, web build and audit; prints ALL GREEN`} />
        <p>Use the project’s <code>.venv</code> for Python commands. Open two terminals at the repository root.
          Start the gateway with the three reference miners in the first terminal.</p>
        <DocsCode label="Terminal 1 · Gateway" text="READPATH_MODE=local uvicorn gateway.app:app --port 8787      # reference miners in process" />
        <p>Start the web app in the second terminal. Open <code>http://localhost:5173/app/</code> and choose a sample PDF.</p>
        <DocsCode label="Terminal 2 · Web app" text="cd web && VITE_API_BASE=http://127.0.0.1:8787 npm run dev     # app at http://localhost:5173/app/" />
        <p>To reach the top three miners by moving average, set <code>READPATH_MODE=subnet</code> and supply
          the validator’s <code>READPATH_WALLET</code>, <code>READPATH_HOTKEY</code>, <code>READPATH_STATE</code> and <code>READPATH_NETUID</code>.</p>
      </Section>
    </>
  );
}

function Scoring() {
  return (
    <Section>
      <h2 id="scoring" tabIndex={-1}>Scoring</h2>
      <p>The validator keeps the answer key when it builds each PDF. It checks page geometry,
        text operators and rendered pixels before comparing the spoken reading to the key.
        A file that fails these checks scores zero.</p>
      <p>Order carries the most weight (0.35), followed by roles (0.20) and grouping (0.15).
        Tables and syntax count for 0.10 each. Artifacts and alt text count for 0.05 each.
        The validator redistributes the weight of missing parts.</p>
      <p>Each hotkey earns <code>score - baseline</code> against content order on that PDF. After five scored
        tasks a miner can earn weight. The validator squares positive moving averages and normalises them.</p>
      <Button href="/scoring/" variant="secondary">Explore the scoring rules</Button>
    </Section>
  );
}

export function Docs() {
  return (
    <Container className="docs">
      <Section className="docs-intro">
        <Reveal>
          <strong>Developer docs</strong>
          <h1>Tag PDFs from your app</h1>
          <p>Send a PDF to Readpath and get a tagged file with the reading order a screen reader will follow.</p>
          <div className="docs-actions">
            <Button href="#gateway">Run locally</Button>
            <Button href={REPO_URL} variant="secondary">View repository</Button>
          </div>
        </Reveal>
        <div className="docs-paths" aria-hidden="true">
          {(["Content order", "Reading order"] as const).map((label, i) => (
            <Reveal key={label} index={i + 1}>
              <Card>
                <PathLine viewBox="0 0 120 88" duration={i ? 1.6 : 1} points={i
                  ? [[6, 8], [6, 80], [66, 8], [66, 80]]
                  : [[6, 8], [66, 8], [6, 32], [66, 32], [6, 56], [66, 56], [6, 80], [66, 80]]} />
                {label}
              </Card>
            </Reveal>
          ))}
        </div>
      </Section>
      <div className="docs-layout">
        <Contents />
        <div><Api /><Protocol /><RunGuides /><Scoring /></div>
      </div>
    </Container>
  );
}

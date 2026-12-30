// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Container } from "../../shared/Container";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { Comparison, FileGate, NetworkHero } from "./Network";
import { RunCommand } from "./RunCommand";

const register = "btcli subnets register --netuid <NETUID> -w <wallet> -H <hotkey> --network test";
const run = `python -m neurons.miner --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \\
    --port 8901 --strategy plus --serve --external-ip <your public IPv4 or IPv6>`;

export function Miners() {
  return (
    <>
      <NetworkHero page="For miners" title="Earn for a better reading order."
        intro="Tag a PDF so a blind reader hears each column in turn. Your miner earns weight for lift: its score minus the content-order score on the same file."
        href="#start" action="Run a miner">
        <Comparison title="Mean score" caption="Reference miners on 200 fresh tasks" results={[
          { name: "Naive", detail: "Follows content order", value: 0.678 },
          { name: "Layout", detail: "Finds columns, lists and paragraph joins", value: 0.767 },
          { name: "Plus", detail: "Adds artifacts, table headers and chart descriptions", value: 0.974 },
        ]} />
      </NetworkHero>
      <Section className="net-band" id="start" tabIndex={-1} aria-labelledby="miner-start">
        <Container>
          <Reveal>
            <h2 id="miner-start">Start mining in three steps</h2>
            <p><a href="/docs/">Install Readpath</a> first. Replace the values in angle brackets with your own details.</p>
          </Reveal>
          <ol className="net-steps" role="list">
            <li><Reveal className="net-step">
              <div>
                <h3>Register your hotkey</h3>
                <p>Use your Bittensor wallet and the Readpath testnet NetUID to join the subnet.</p>
              </div>
              <RunCommand label="Registration" command={register} />
            </Reveal></li>
            <li><Reveal className="net-step">
              <div>
                <h3>Run the miner</h3>
                <p><code>--serve</code> publishes your address and port on chain once. Your miner accepts requests that a permitted validator signs for your hotkey.</p>
              </div>
              <RunCommand label="Miner" command={run} />
            </Reveal></li>
            <li><Reveal className="net-step">
              <div>
                <h3>Improve the tagger</h3>
                <p>Check <code>GET /health</code> for the strategy and request count. Replace the <code>plus</code> tagger with your own.</p>
              </div>
              <div>
                <p>All three strategies passed the four basic machine checks on every task. To beat content order, try joining a paragraph across columns or linking each table cell to its header.</p>
                <p>After five scored tasks, positive average lift can earn weight toward TAO emissions. <a href="/scoring/">See how scoring works</a>.</p>
              </div>
            </Reveal></li>
          </ol>
        </Container>
      </Section>
      <FileGate />
    </>
  );
}

// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Card } from "../../shared/Card";
import { Container } from "../../shared/Container";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { Comparison, NetworkHero } from "./Network";
import { RunCommand } from "./RunCommand";

const run = `python -m neurons.validator --wallet <wallet> --hotkey <hotkey> --netuid <NETUID> --network test \\
    --state state/validator --sample 8 --interval 60 --weights-every 120`;

const round = [
  ["Build a test PDF", "Generate a different document for each sampled miner from a private seed. Keep the reading path as the answer key."],
  ["Send the task", "Sign the untagged PDF for the miner’s hotkey. Check that the tagged reply preserves the page before scoring it in a sandbox."],
  ["Measure lift", "Compare what a screen reader would say with the answer key. Subtract the content-order score on the same file to get the miner’s lift."],
];

export function Validators() {
  return (
    <>
      <NetworkHero page="For validators" title="Reward the paths readers can follow."
        intro="Run a validator to test miners on PDFs you create. You know the right reading order before you send each file, so you can set weights by what a reader hears."
        href="#start" action="Run a validator">
        <Comparison title="Final weight" caption="Reference miners after 10 local rounds" results={[
          { name: "Naive", detail: "Average lift 0.000", value: 0 },
          { name: "Layout", detail: "Average lift 0.057", value: 0.107 },
          { name: "Plus", detail: "Average lift 0.163", value: 0.893 },
        ]} />
      </NetworkHero>
      <Section className="net-band" id="start" tabIndex={-1} aria-labelledby="validator-start">
        <Container>
          <Reveal className="net-step">
            <div>
              <h2 id="validator-start">Run a validator</h2>
              <p><a href="/docs/">Install Readpath</a> first. Replace the values in angle brackets with your wallet, permitted hotkey and the testnet NetUID.</p>
            </div>
            <RunCommand label="Validator" command={run} />
          </Reveal>
          <Reveal><h2 className="net-round">Inside each round</h2></Reveal>
          <div className="net-grid">
            {round.map(([title, detail], index) => (
              <Reveal key={title} index={index}>
                <Card><span className="net-index">0{index + 1}</span><h3>{title}</h3><p>{detail}</p></Card>
              </Reveal>
            ))}
          </div>
        </Container>
      </Section>
      <Section>
        <Container className="net-split">
          <Reveal>
            <h2>Keep state between rounds</h2>
            <p>On the first run your validator creates <code>state/validator/secret.bin</code> with mode 600. Keep this seed private so each round stays unpredictable.</p>
            <p>Each round updates <code>state/validator/book.json</code> with <a href="/scoring/">scores</a> and an exponential moving average of lift per hotkey. The step is 0.08. A new hotkey starts at zero.</p>
          </Reveal>
          <Reveal index={1}>
            <h2>Set weights on chain</h2>
            <p>After five scored tasks, square each positive average and divide by the sum of those squares. If no miner qualifies, the owner UID receives the weight for burn.</p>
            <p>This command sends weights every 120 blocks through <code>bt.set_weights</code>. It uses commit-reveal when the subnet enables it.</p>
          </Reveal>
        </Container>
      </Section>
    </>
  );
}

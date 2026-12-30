// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { Chip } from "../../shared/Chip";
import { Container } from "../../shared/Container";
import { FIX_URL } from "../../shared/navigation";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { useEntrance } from "../../shared/useEntrance";
import "./How.css";

type Step = [title: string, detail: string];

const customerSteps: Step[] = [
  ["Upload your PDF", "Choose a file up to 8 MB. Readpath sends it straight to the tagging services, called miners. Validators never score your upload."],
  ["Miners add the reading path", "The top three miners each tag a copy. Tags tell a screen reader which column comes next, where a list starts and which headers belong to each table cell."],
  ["The page keeps its look", "Readpath compares the text, page dimensions and pixels with your original. Only copies that look the same and preserve the text pass this check."],
  ["Download the tagged copy", "You get the file from the highest-ranked miner that passed. Compare the original and tagged transcripts to hear what changed."],
  ["Review flagged pages", "Readpath compares the miners’ reading paths page by page. It flags pages with agreement below 0.85 so you know where to check before publishing."],
];

const networkSteps: Step[] = [
  ["Write the answer key first", "A validator creates a fresh document such as a county budget. It knows how each paragraph flows and which figures belong under each heading."],
  ["Draw the page out of order", "The validator can draw a line from the left column followed by one from the right. The page looks right but a screen reader following that order jumps between columns."],
  ["Compare what a reader hears", "A miner tags the test PDF. The validator checks that the page still looks the same, then scores the reading order, structure and descriptions against the key."],
  ["Reward better reading paths", "The validator subtracts the score for following the PDF’s drawing order, called content order. Only the improvement over that baseline counts toward rewards."],
];

// Both pages have the same blocks. Only their spoken order changes.
function ColumnExample({ tagged }: { tagged: boolean }) {
  const ref = useRef<SVGSVGElement>(null);
  const { instant, visible } = useEntrance(ref);
  const blocks = tagged ? [[40, 32], [40, 104], [120, 32], [120, 104]] : [[40, 32], [120, 32], [40, 104], [120, 104]];
  const path = `M${blocks.join(" L")}`;
  const transition = { duration: instant ? 0 : 1.1, delay: instant || !tagged ? 0 : 1.1, ease: "easeInOut" } as const;

  return (
    <figure>
      <svg ref={ref} viewBox="0 0 160 136" fill="none" aria-hidden="true">
        {blocks.map(([x, y], i) => (
          <path key={i} transform={`translate(${x} ${y})`} d="M-26 -16 h40 M-26 -8 h52 M-26 0 h48 M-26 8 h52 M-26 16 h34"
            stroke="var(--edge)" strokeWidth="4" strokeLinecap="round" />
        ))}
        <g stroke="var(--path)" strokeLinecap="round" strokeLinejoin="round">
          <motion.path d={path} strokeWidth="3" initial={false} animate={{ pathLength: visible ? 1 : 0 }}
            transition={transition} />
          <motion.path d={path} strokeWidth="9" initial={false}
            animate={{ pathLength: 0, pathSpacing: 2, pathOffset: visible ? 1 : 0 }} transition={transition} />
        </g>
        {blocks.map(([x, y], i) => (
          <g key={i} transform={`translate(${x} ${y})`}>
            <circle r="11" fill={tagged ? "var(--acc)" : "var(--ink)"} />
            <text textAnchor="middle" y="5" fill={tagged ? "var(--acc-ink)" : "var(--panel)"}>{i + 1}</text>
          </g>
        ))}
      </svg>
      <figcaption>
        <strong>{tagged ? "After tagging" : "Before tagging"}</strong>
        {tagged ? "Down each column" : "Across both columns"}
      </figcaption>
    </figure>
  );
}

function Steps({ items }: { items: Step[] }) {
  return (
    <ol className="how-steps" role="list">
      {items.map(([title, detail], index) => (
        <li key={title}>
          <Reveal className="how-step" index={index}>
            <span aria-hidden="true">{index + 1}</span>
            <div>
              <h3>{title}</h3>
              <p>{detail}</p>
            </div>
          </Reveal>
        </li>
      ))}
    </ol>
  );
}

export function How() {
  return (
    <>
      <Section className="how-intro">
        <Container className="how-grid">
          <Reveal>
            <Chip tone="accent">How it works</Chip>
            <h1>Same layout.<br />Clear reading order.</h1>
            <p>Give blind readers a PDF they can follow from one column to the next without losing their place.</p>
            <Button href={FIX_URL}>Fix a PDF</Button>
          </Reveal>
          <Card className="how-example">
            <ColumnExample tagged={false} />
            <ColumnExample tagged />
          </Card>
        </Container>
      </Section>
      <Section aria-labelledby="your-file">
        <Container className="how-grid">
          <Reveal className="how-summary">
            <h2 id="your-file">From upload to review</h2>
            <p>Your file goes through tagging and a visual check. You decide when it’s ready to publish.</p>
            <Button href="/pricing/" variant="secondary">See launch plans</Button>
          </Reveal>
          <Steps items={customerSteps} />
        </Container>
      </Section>
      <Section className="how-network" aria-labelledby="network-learning">
        <Container className="how-grid">
          <Reveal className="how-summary">
            <h2 id="network-learning">How the network learns</h2>
            <p>Validators rank miners on test documents they build themselves. Those rankings decide which miners tag your PDF.</p>
            <Button href="/scoring/" variant="secondary">Explore scoring</Button>
          </Reveal>
          <Steps items={networkSteps} />
        </Container>
      </Section>
    </>
  );
}

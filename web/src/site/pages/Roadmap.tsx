// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef } from "react";
import { Card } from "../../shared/Card";
import { Chip } from "../../shared/Chip";
import { Container } from "../../shared/Container";
import { PathLine } from "../../shared/PathLine";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { FIX_URL } from "../../shared/navigation";
import { useEntrance } from "../../shared/useEntrance";
import { NetworkHero } from "./Network";
import "./Roadmap.css";

const milestones = [
  {
    title: "Compare reading paths",
    detail: <>Try a sample tagged by three <a href="/miners/">reference miners</a>. See how a <a href="/validators/">validator</a> uses test PDFs to score their work.</>,
  },
  {
    title: "Test layouts from real documents",
    detail: "We plan to retypeset the structures of real documents with seeded layouts. Validators will know the right order even when a paragraph crosses a page break.",
  },
  {
    title: "Read scans in more languages",
    detail: "We plan to use optical character recognition (OCR) to recover words from scanned pages and expand reading support to more languages.",
  },
  {
    title: "Check quality during tagging",
    detail: "We plan to send customer files alongside test PDFs with known answers. These canary tasks will let validators measure quality during customer work.",
  },
  {
    title: "Pay by the page",
    detail: "We plan to let teams pay per page in USDC and register the subnet on Bittensor mainnet with Bitstarter.",
  },
];

function Milestone({ item, index }: { item: typeof milestones[number]; index: number }) {
  const ref = useRef<HTMLLIElement>(null);
  const { instant, visible } = useEntrance(ref);
  return (
    <li ref={ref}>
      <motion.span className="net-rail" aria-hidden="true" initial={false} animate={{ scaleY: visible ? 1 : 0 }}
        transition={{ duration: instant ? 0 : 0.6, ease: "easeInOut" }} />
      <Reveal index={index}>
        <Card>
          <div>
            <Chip tone={index === 0 ? "accent" : "neutral"}>{index === 0 ? "Now" : "Planned"}</Chip>
            <h3>{item.title}</h3>
          </div>
          <p>{item.detail}</p>
        </Card>
      </Reveal>
    </li>
  );
}

const points = [[12, 20], [12, 64], [92, 20], [92, 64]] as const;

function ReadingPreview() {
  return (
    <Card>
      <figure>
        <figcaption className="net-caption"><strong>One column at a time</strong> A reader finishes the left column before moving to the right.</figcaption>
        <div className="net-preview" aria-hidden="true">
          {points.map(([x, y], i) => (
            <span key={i} style={{ left: `${x / 160 * 100}%`, top: `${y}%` }}>{i + 1}</span>
          ))}
          <PathLine viewBox="0 0 160 100" points={points} duration={1.6} />
        </div>
      </figure>
    </Card>
  );
}

export function Roadmap() {
  return (
    <>
      <NetworkHero page="Roadmap" title="Bring more PDFs within reach."
        intro="Try a two-column PDF today. Next we want blind readers to follow scanned pages and read documents in more languages."
        action="Fix a PDF" href={FIX_URL}>
        <ReadingPreview />
      </NetworkHero>
      <Section className="net-band">
        <Container>
          <Reveal><h2>What you can try now and what’s next</h2></Reveal>
          <ol className="net-timeline" role="list">
            {milestones.map((item, index) => <Milestone key={item.title} item={item} index={index} />)}
          </ol>
        </Container>
      </Section>
    </>
  );
}

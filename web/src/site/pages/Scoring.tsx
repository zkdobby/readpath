// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef } from "react";
import { Card } from "../../shared/Card";
import { Container } from "../../shared/Container";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { useEntrance } from "../../shared/useEntrance";
import { FileGate, NetworkHero } from "./Network";
import "./Scoring.css";

const parts = [
  {
    id: "order", name: "Order", percent: 35, color: "var(--acc)",
    detail: "The scorer checks which lines come before others and which sit next to each other, then penalises repeated lines.",
    ink: "M12 8h15M12 16h11M12 24h15M12 32h9M42 8h15M42 16h11M42 24h15M42 32h9",
    gold: "M6 8v24L36 8v24m-4-4 4 4 4-4",
  },
  {
    id: "roles", name: "Roles", percent: 20, color: "var(--path)",
    detail: "Each line should announce its heading level or its role as a paragraph, list item, header cell, data cell or figure.",
    ink: "M6 6v12M17 6v12M6 12h11M27 9h30M27 15h20M16 26h39M16 33h31",
    gold: "M6 26h3M6 33h3",
  },
  {
    id: "grouping", name: "Grouping", percent: 15, color: "var(--ink)",
    detail: "B-cubed F1 measures whether the lines of each paragraph or cell stay together without picking up unrelated lines.",
    ink: "M14 7h43M14 13h39M14 19h28M14 27h43M14 33h34",
    gold: "M8 5H5v16h3M8 25H5v10h3",
  },
  {
    id: "tables", name: "Tables", percent: 10, color: "var(--muted)",
    detail: "Cells must belong to the right table and row, with each header applying to the correct column or row.",
    ink: "M6 6h50v28H6zM6 15h50M6 24h50M23 6v28M40 6v28",
    gold: "M11 10h7M28 10h7M45 10h6M11 20h7M11 29h7",
  },
  {
    id: "artifacts", name: "Artifacts", percent: 5, color: "color-mix(in srgb, var(--acc) 55%, var(--panel))",
    detail: "Mark running headers and page numbers as artifacts so the screen reader skips them.",
    ink: "M10 6h34M10 15h41M10 21h36M10 27h41M48 35h4",
    gold: "M5 6h45M44 35h12",
  },
  {
    id: "alt", name: "Alt text", percent: 5, color: "color-mix(in srgb, var(--path) 60%, var(--ink))",
    detail: "A chart description should name its title, the largest bar and that bar’s value.",
    ink: "M7 33h49M12 28V17h8v11M42 28V22h8v6",
    gold: "M27 28V6h8v22",
  },
  {
    id: "syntax", name: "Syntax", percent: 10, color: "color-mix(in srgb, var(--acc) 55%, var(--ink))",
    detail: "PDF/UA basics include a marked document, language, displayed title, consistent ParentTree, tags for all content and alt text for figures.",
    ink: "M30 5v10M12 24v-9h36v9M30 15v9M7 24h10v9H7zM25 24h10v9H25zM43 24h10v9H43z",
    gold: "M24 5h12",
  },
];

const defences = [
  ["Start fresh each round", "A private seed generates a fresh task for each miner in each round."],
  ["Preserve the original page", "The validator compares the text operators and rendered pixels with the original."],
  ["Keep graphics intact", "The pixel check catches visual changes even when the words match."],
  ["Reward improvements", "Matching the free tagger on the same file earns zero lift."],
  ["Recognise the right order", "One task in eight already follows reading order. It rewards a miner that knows when to leave the order alone."],
  ["Match the spoken words", "If ActualText differs from the content it covers, those lines drop out of the reading path."],
  ["Count each line once", "Repeating a line to cover both orders lowers the order score."],
  ["Give each miner its own PDF", "Every miner gets a different document, so another miner’s answer fits a different page."],
  ["Split weight across copies", "Identical copies split weight under the squared weighting rule. Each hotkey incurs a registration burn."],
  ["Protect independent scores", "Validators keep tasks private and use commit-reveal through bt.set_weights when the subnet enables it."],
  ["Isolate each PDF", "The parser checks file sizes and handles cycles in the tag tree. A separate sandbox process caps time and memory."],
  ["Treat every file alike", "The gateway saves customer files in the same way as test documents before sending them to miners."],
];

function ScoreBar() {
  const ref = useRef<HTMLDivElement>(null);
  const { instant, visible } = useEntrance(ref);
  return (
    <Card>
      <figure>
        <figcaption className="net-caption"><strong>Share of the score</strong></figcaption>
        <div ref={ref} className="net-stack" aria-hidden="true">
          {parts.map(({ id, percent, color }, i) => (
            <motion.span key={id} style={{ width: `${percent}%`, background: color }} initial={false}
              animate={{ scaleX: visible ? 1 : 0 }}
              transition={instant ? { duration: 0 } : { duration: 0.36, delay: i * 0.09, ease: "easeOut" }} />
          ))}
        </div>
        <ul className="net-legend" role="list">
          {parts.map(({ id, color, name, percent }) => (
            <li key={id}>
              <a href={`#${id}`}><span style={{ background: color }} />{name} <strong>{percent}%</strong></a>
            </li>
          ))}
        </ul>
        <p>If a document has no tables, for example, the other parts split that share in proportion to their weights.</p>
      </figure>
    </Card>
  );
}

export function Scoring() {
  return (
    <>
      <NetworkHero page="Scoring" title="Score what a reader hears."
        intro="A budget should read down one column before the next. The validator writes the budget first, then compares the tagged reading with its own answer key."
        action="See all parts" href="#parts">
        <ScoreBar />
      </NetworkHero>
      <Section id="parts" className="net-band" tabIndex={-1} aria-labelledby="score-parts">
        <Container>
          <Reveal><h2 id="score-parts">Seven parts of a reading path</h2></Reveal>
          <div className="net-grid net-parts">
            {parts.map(({ id, name, percent, detail, ink, gold }, i) => (
              <Reveal key={id} index={i % 4}>
                <Card id={id} tabIndex={-1}>
                  <svg viewBox="0 0 64 40" aria-hidden="true" fill="none" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d={ink} stroke="var(--acc)" /><path d={gold} stroke="var(--path)" />
                  </svg>
                  <h3>{name} <span>{percent}%</span></h3>
                  <p>{detail}</p>
                </Card>
              </Reveal>
            ))}
          </div>
        </Container>
      </Section>
      <FileGate />
      <Section className="net-band">
        <Container>
          <Reveal><h2>How validators keep scoring fair</h2></Reveal>
          <div className="net-grid">
            {defences.map(([attack, defence], i) => (
              <Reveal key={attack} index={i % 3}>
                <Card><h3>{attack}</h3><p>{defence}</p></Card>
              </Reveal>
            ))}
          </div>
        </Container>
      </Section>
    </>
  );
}

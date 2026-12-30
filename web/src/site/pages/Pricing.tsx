// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { AnimatePresence, motion } from "motion/react";
import { useId, useState } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { Chip } from "../../shared/Chip";
import { CONTACT_URL } from "../../shared/config";
import { Container } from "../../shared/Container";
import { FIX_URL } from "../../shared/navigation";
import { PathLine } from "../../shared/PathLine";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { useReducedMotion } from "../../shared/useMedia";
import "./Pricing.css";

const launchRate = "0.40 USD";
const plans = [
  { name: "Pay as you go", rate: launchRate, detail: "Tag a single document such as a public notice or a course guide.", perPage: true },
  { name: "Agency", rate: "Volume plan", detail: "Plan for a backlog of public records or a steady flow of meeting packets." },
  { name: "Vendor API", rate: "Custom pricing", detail: "Add tagging and page review to the tools you use for client PDFs." },
];

const benefits = [
  { name: "Tagged PDF", detail: "Keep the original layout and give screen readers a path through the page." },
  { name: "Reading transcript", detail: "Compare what a reader hears before and after tagging." },
  { name: "Flagged pages", detail: "Go straight to pages where the tagging services disagree." },
];

const questions = [
  {
    question: "What is a reading path?",
    answer: "It’s the order a screen reader follows through a PDF. On a page with two columns, a clear path finishes the first column before moving to the second. Tags also tell the reader when it reaches a heading, list or table.",
  },
  {
    question: "What does the score mean?",
    answer: "On a sample PDF, the score measures how closely the reading path and tags match an answer key. A score of 1 means a perfect match. Your own PDF has no answer key, so Readpath compares the miners’ results and flags pages for review instead.",
  },
  {
    question: "What happens to my file?",
    answer: "The gateway sends your PDF to miners for tagging. It keeps your file in memory for the download session without storing it on disk. New jobs replace older ones in memory.",
  },
];

function Question({ question, answer }: { question: string; answer: string }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const reduced = useReducedMotion();
  const hidden = { opacity: 0, y: -6 };

  return (
    <div className="pricing-question">
      <h3>
        <button type="button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
          {question}
          <svg viewBox="0 0 24 24" aria-hidden="true" width="24" height="24">
            <path d="m5 9 7 7 7-7" stroke="currentColor" strokeWidth="2" fill="none" />
          </svg>
        </button>
      </h3>
      <div id={id} aria-hidden={!open}>
        <AnimatePresence initial={false}>
          {open && <motion.p initial={reduced ? false : hidden} animate={{ opacity: 1, y: 0 }}
            exit={reduced ? undefined : hidden} transition={{ duration: reduced ? 0 : 0.18 }}>
            {answer}
          </motion.p>}
        </AnimatePresence>
      </div>
    </div>
  );
}

export function Pricing() {
  return (
    <>
      <Section className="pricing-plans">
        <Container>
          <Reveal>
            <div className="pricing-label">
              <Chip tone="accent">Pricing at launch</Chip>
              <PathLine viewBox="0 0 100 24" points={[[2, 12], [26, 12], [34, 4], [62, 4], [46, 20], [74, 20], [82, 12], [98, 12]]} />
            </div>
            <h1>Choose a plan for your PDFs</h1>
            <p>Get a tagged PDF you can review before you publish, from {launchRate} a page at launch.</p>
          </Reveal>
          <div className="pricing-grid">
            {plans.map(({ name, rate, detail, perPage }, index) => (
              <Reveal index={index} key={name}>
                <Card className="pricing-plan">
                  <h2>{name}</h2>
                  <p className="pricing-rate">{perPage && "From "}<strong>{rate}</strong>{perPage && " a page"}</p>
                  <p>{detail}</p>
                  {perPage ? <Button href={FIX_URL}>Fix a PDF</Button> : (
                    <Button variant="secondary" href={CONTACT_URL}>
                      Contact us<span className="rp-sr-only"> about the {name} plan</span>
                    </Button>
                  )}
                </Card>
              </Reveal>
            ))}
          </div>
          <Reveal className="pricing-compare">
            <h2>Cost per page</h2>
            <p>Readpath at launch<br /><strong>From {launchRate}</strong></p>
            <p>Simple page in a vendor survey<br /><strong>About 4.70 USD</strong></p>
          </Reveal>
        </Container>
      </Section>
      <Section aria-labelledby="included">
        <Container>
          <Reveal><h2 id="included">Every plan includes</h2></Reveal>
          <div className="pricing-grid">
            {benefits.map(({ name, detail }, index) => (
              <Reveal key={name} index={index} className="pricing-benefit">
                <PathLine points={[[3, 12], [10, 19], [24, 4]]} viewBox="0 0 28 24" duration={0.45} />
                <div><h3>{name}</h3><p>{detail}</p></div>
              </Reveal>
            ))}
          </div>
        </Container>
      </Section>
      <Section className="pricing-faq" aria-labelledby="faq">
        <Container className="pricing-faq-grid">
          <Reveal><h2 id="faq">Frequently asked questions</h2></Reveal>
          <Reveal>
            {questions.map(item => <Question key={item.question} {...item} />)}
          </Reveal>
        </Container>
      </Section>
    </>
  );
}

// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef, type ReactNode } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { Chip } from "../../shared/Chip";
import { Container } from "../../shared/Container";
import { PathLine } from "../../shared/PathLine";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { Stat } from "../../shared/Stat";
import { APP_PATH, NETUID, NETWORK } from "../../shared/config";
import { useEntrance } from "../../shared/useEntrance";
import "./Network.css";

interface HeroProps {
  page: string;
  title: string;
  intro: string;
  action: string;
  href: string;
  children: ReactNode;
}

export function NetworkHero({ page, title, intro, action, href, children }: HeroProps) {
  return (
    <Section>
      <Container className="net-split">
        <Reveal>
          <div className="net-kicker">
            {page}
            <PathLine viewBox="0 0 64 16" points={[[2, 4], [42, 4], [22, 12], [62, 12]]} />
            <Chip tone="accent">{NETWORK}{NETUID !== null && ` · NetUID ${NETUID}`}</Chip>
          </div>
          <h1>{title}</h1>
          <p className="net-intro">{intro}</p>
          <div className="net-actions">
            <Button href={href}>{action}</Button>
            <Button href={`${APP_PATH}#/subnet`} variant="secondary">View subnet</Button>
          </div>
        </Reveal>
        <Reveal index={1}>{children}</Reveal>
      </Container>
    </Section>
  );
}

interface Result { name: string; detail: string; value: number }

export function Comparison({ title, caption, results }: { title: string; caption: string; results: Result[] }) {
  const ref = useRef<HTMLDListElement>(null);
  const { instant, visible } = useEntrance(ref);
  return (
    <Card>
      <figure>
        <figcaption className="net-caption"><strong>{title}</strong> {caption}</figcaption>
        <dl ref={ref} className="net-results">
          {results.map(({ name, detail, value }, i) => (
            <div key={name}>
              <dt><strong>{name}</strong> {detail}</dt>
              <dd>
                <Stat value={value} decimals={3} label={<span className="rp-sr-only">{title}</span>} />
                <span aria-hidden="true" className="net-track">
                  <motion.span style={{ width: `${value * 100}%` }} initial={false}
                    animate={{ scaleX: visible ? 1 : 0 }}
                    transition={instant ? { duration: 0 } : { duration: 0.7, delay: i * 0.08, ease: "easeOut" }} />
                </span>
              </dd>
            </div>
          ))}
        </dl>
      </figure>
    </Card>
  );
}

export function FileGate() {
  return (
    <Section id="gate">
      <Container>
        <Reveal>
          <h2>Keep the page intact</h2>
          <p>Add structure without changing what a sighted reader sees. A file that fails any gate check scores zero.</p>
        </Reveal>
        <Reveal index={1}>
          <Card className="net-gate">
            <table>
              <caption className="rp-sr-only">File gate checks before scoring</caption>
              <thead><tr><th scope="col">Gate check</th><th scope="col">What the validator accepts</th></tr></thead>
              <tbody>
                <tr><th scope="row">Pages</th><td>The same page count and page boxes as the original.</td></tr>
                <tr><th scope="row">Text</th><td>Every original text operator with the same position, font, size and bytes. No additions or deletions.</td></tr>
                <tr><th scope="row">Pixels</th><td>At 36 dpi, at most 0.2% of pixels may differ by more than 32 levels.</td></tr>
                <tr><th scope="row">Parsing</th><td>The file must parse within the sandbox memory cap, deadline and ceilings in <code>readpath/limits.py</code>.</td></tr>
              </tbody>
            </table>
          </Card>
        </Reveal>
      </Container>
    </Section>
  );
}

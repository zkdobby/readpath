// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { animate, motion, useInView, useMotionValue, useTransform, type AnimationPlaybackControls, type MotionValue } from "motion/react";
import { useLayoutEffect, useRef, useState } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { Chip } from "../../shared/Chip";
import { APP_PATH } from "../../shared/config";
import { Container } from "../../shared/Container";
import { FIX_URL } from "../../shared/navigation";
import { PathLine } from "../../shared/PathLine";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { Stat } from "../../shared/Stat";
import { useReducedMotion } from "../../shared/useMedia";
import "./Home.css";

function Arrow() {
  return <svg className="home-arrow" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M3 12h18m-7-7 7 7-7 7" />
  </svg>;
}

type Point = [number, number];

// Interpolate the cursor at the same fraction of the polyline as the drawn stroke.
function track(points: Point[]) {
  let length = 0;
  const distances = points.map(([x, y], i) => {
    const prev = points[i - 1];
    if (prev) length += Math.hypot(x - prev[0], y - prev[1]);
    return length;
  });
  return {
    d: `M${points.join(" L")}`,
    stops: distances.map(distance => distance / length),
    x: points.map(([x]) => x),
    y: points.map(([, y]) => y),
  };
}

const rows = [62, 120, 178];
const across = track(rows.flatMap((y): Point[] => [[36, y], [264, y]]));
const down = track([[36, 62], [36, 212], [232, 212], [232, 62], [264, 62], [264, 212]]);

function Marker({ index, order }: { index: number; order: MotionValue<number> }) {
  const x = useTransform(order, [0, 1], [36 + (index % 2) * 228, 36 + Math.floor(index / 3) * 228]);
  const y = useTransform(order, [0, 1], [rows[Math.floor(index / 2)]!, rows[index % 3]!]);
  return (
    <motion.g style={{ x, y }}>
      <circle r="14" />
      <text textAnchor="middle" y="6">{index + 1}</text>
    </motion.g>
  );
}

function BudgetDemo() {
  const sheet = useRef<HTMLElement>(null);
  const noObserver = typeof IntersectionObserver === "undefined";
  const visible = useInView(sheet, { margin: "-64px 0px 0px 0px", once: noObserver, initial: noObserver });
  const instant = useReducedMotion() || noObserver;
  const [paused, setPaused] = useState(false);
  const [reading, setReading] = useState(false);
  const correct = instant || reading;
  const route = correct ? down : across;
  const animation = useRef<AnimationPlaybackControls | null>(null);
  const progress = useMotionValue(instant ? 1 : 0);
  const x = useTransform(progress, route.stops, route.x);
  const y = useTransform(progress, route.stops, route.y);
  const order = useTransform(progress, [0, 0.12], correct ? [0, 1] : [1, 0]);
  const light = useTransform(progress, [0.9, 1], [0, 1]);

  useLayoutEffect(() => {
    progress.jump(instant ? 1 : 0);
    if (instant) return;
    const draw = animate(progress, [0, 1, 1], {
      autoplay: false, ease: "linear", duration: reading ? 7 : 5, times: [0, reading ? 0.6 : 0.8, 1],
      onComplete: () => setReading(!reading),
    });
    animation.current = draw;
    return () => { draw.stop(); animation.current = null; };
  }, [instant, progress, reading]);

  useLayoutEffect(() => {
    if (visible && !paused) animation.current?.play();
    else animation.current?.pause();
  }, [instant, reading, visible, paused]);

  return (
    <figure ref={sheet} className="home-sheet" data-order={correct ? "reading" : "content"}>
      <figcaption className="rp-sr-only">
        County budget example. Content order mixes the library and parks columns. The reading path finishes
        the library column before parks and announces the table headers.
      </figcaption>
      <div className="home-paper" aria-hidden="true">
        <div className="home-paper-title">
          <svg width="28" height="28" viewBox="0 0 28 28">
            <path d="M2 10h24L14 3zM5 13v8m6-8v8m6-8v8m6-8v8M2 25h24" />
          </svg>
          County budget
          <span>{correct ? "Reading path" : "Content order"}</span>
        </div>
        <svg className="home-budget" viewBox="0 0 480 306">
          {["Libraries", "Parks"].map((name, column) => (
            <g key={name} transform={`translate(${36 + column * 228} 0)`}>
              <text y="31">{name}</text>
              {rows.map((y, i) => <g key={y} transform={`translate(24 ${y})`}>
                <rect y="-4" width={i === 1 ? 122 : 148} height="8" rx="4" />
                <rect y="12" width={i === column ? 108 : 156} height="8" rx="4" />
              </g>)}
            </g>
          ))}
          <rect x="20" y="230" width="440" height="62" rx="7" fill="var(--panel-2)" />
          {["Service", "Proposed", "Approved"].map((header, i) => (
            <g key={header} transform={`translate(${20 + i * 148} 230)`}>
              {correct && <motion.rect className="home-cell" width="144" height="35" rx="6" style={{ opacity: light }} />}
              <text x="72" y="24" textAnchor="middle">{header}</text>
              <rect x="22" y="44" width="100" height="8" rx="4" />
            </g>
          ))}
          <path d={route.d} className="home-guide" />
          <motion.path d={route.d} className="home-trace" style={{ pathLength: progress }} />
          {[0, 1, 2, 3, 4, 5].map(index => <Marker key={index} index={index} order={order} />)}
          <motion.g className="home-cursor" style={{ x, y }}>
            <circle r="19" /><circle r="23" />
          </motion.g>
        </svg>
      </div>
      <div className="home-demo-bar">
        <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
          <path d="M2 12v4m5-9v14m5-18v22m5-15v8m5-11v14m5-9v4" />
        </svg>
        <span aria-hidden="true">{correct ? "One column at a time" : "Columns run together"}</span>
        {!instant && <Button variant="ghost" className="rp-icon" onClick={() => setPaused(!paused)}
          aria-label={paused ? "Resume animation" : "Pause animation"}>
          <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true" fill="currentColor">
            <path d={paused ? "M4 2l11 7-11 7z" : "M4 2h3v14H4zM11 2h3v14h-3z"} />
          </svg>
        </Button>}
      </div>
    </figure>
  );
}

function Hero() {
  return (
    <Section data-testid="hero" className="home-hero">
      <Container className="home-split">
        <Reveal>
          <h1>Make any PDF <span>read right</span> for blind readers.</h1>
          <p>Readpath miners tag your PDF so a screen reader follows each column in order and announces headings, table headers and chart descriptions.</p>
          <div className="home-actions">
            <Button href={FIX_URL}>Fix a PDF <Arrow /></Button>
            <Button variant="secondary" href={`${APP_PATH}#/subnet`}>See the live subnet</Button>
          </div>
        </Reveal>
        <Reveal index={1}><BudgetDemo /></Reveal>
      </Container>
    </Section>
  );
}

function ListeningExample() {
  return (
    <Section className="home-band">
      <Container className="home-split">
        <Reveal>
          <h2>Four checks say it’s fine. <span>Listen to it.</span></h2>
          <p>A screen reader can still jump between columns in the middle of a sentence.</p>
          <a className="home-link" href={FIX_URL}>Listen to a sample <Arrow /></a>
        </Reveal>
        <Reveal index={1}>
          <Card className="home-example">
            <ul aria-label="Machine checks passed">
              {["Tagged", "Marked", "Language", "Title"].map(check => (
                <li key={check}>
                  <Chip tone="accent">
                    <svg className="home-arrow" width="16" height="16" viewBox="0 0 20 20" aria-hidden="true">
                      <path d="M3 10l5 5 9-10" />
                    </svg>
                    {check}
                  </Chip>
                </li>
              ))}
            </ul>
            <dl>
              <dt>Before</dt>
              <dd>The library <mark>The park</mark> opens early. <mark>closes at dusk.</mark></dd>
              <dt>After</dt>
              <dd>The library opens early. <mark>The park closes at dusk.</mark></dd>
            </dl>
          </Card>
        </Reveal>
      </Container>
    </Section>
  );
}

const steps = [
  { title: "Upload a PDF", href: FIX_URL, text: "Choose a file or try a sample budget." },
  { title: "Miners tag it", href: "/how/", text: "Miners add reading order and structure while keeping the page looking the same." },
  { title: "Download and review", href: FIX_URL, text: "Get the tagged PDF and see which pages need a closer look." },
];

function BuyerSteps() {
  return (
    <Section>
      <Container>
        <Reveal><h2>Get a readable PDF in three steps</h2></Reveal>
        <ol className="home-steps">
          {steps.map(({ title, href, text }, i) => (
            <li key={title}>
              <Reveal index={i}>
                <div className="home-step" aria-hidden="true">
                  <span>{i + 1}</span>
                  {i < steps.length - 1 && <PathLine viewBox="0 0 240 24" points={[[0, 12], [96, 12], [108, 3], [132, 3], [144, 12], [240, 12]]} />}
                </div>
                <h3><a href={href}>{title}</a></h3>
                <p>{text}</p>
              </Reveal>
            </li>
          ))}
        </ol>
      </Container>
    </Section>
  );
}

function Proof() {
  return (
    <Section className="home-proof">
      <Container>
        <Reveal>
          <h2>Which tagger reads in order?</h2>
          <p>Both taggers passed all four checks on 200 fresh tasks. The <a href="/scoring/">reading path score</a> shows how closely each reading matched the answer key.</p>
        </Reveal>
        <div className="home-stats">
          <Reveal><Stat value={0.974} decimals={3} label="Average score for the reference plus miner" /></Reveal>
          <Reveal index={1}><Stat value={0.678} decimals={3} label="Average score for content order" /></Reveal>
          <Reveal index={2}><Stat value={200} suffix=" of 200" label="Tasks that passed all four checks for each tagger" /></Reveal>
        </div>
      </Container>
    </Section>
  );
}

function WhyNow() {
  const section = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    // The browser can resolve a link from another page before React mounts its target.
    if (location.hash === "#why") {
      section.current?.focus({ preventScroll: true });
      section.current?.scrollIntoView();
    }
  }, []);

  return (
    <Section id="why" ref={section} tabIndex={-1} aria-labelledby="home-why-title">
      <Container className="home-split">
        <Reveal>
          <h2 id="home-why-title">Why now</h2>
          <p>State and local governments face ADA Title II web accessibility deadlines based on population.</p>
          <dl className="home-dates">
            <dt><time dateTime="2027-04-26">26 April 2027</time></dt>
            <dd>50,000 people or more</dd>
            <dt><time dateTime="2028-04-26">26 April 2028</time></dt>
            <dd>Fewer than 50,000 people</dd>
          </dl>
          <small>Source: US Federal Register 2026-07663</small>
        </Reveal>
        <Reveal index={1}>
          <Card className="home-study">
            <Stat value={19.1} decimals={1} suffix="%" label="of government PDFs passed four basic machine checks." />
            <small>Source: accessibility.build, a 2026 study of 3,348 government PDFs</small>
          </Card>
        </Reveal>
      </Container>
    </Section>
  );
}

const roles = [
  { name: "For miners", href: "/miners/", text: "Tag PDFs and earn TAO for improving on content order.",
    points: [[2, 4], [2, 28], [36, 28], [36, 4], [64, 4], [64, 28], [98, 28]] },
  { name: "For validators", href: "/validators/", text: "Build test PDFs with a known reading path, score the results and set miner weights.",
    points: [[2, 16], [22, 16], [34, 28], [58, 4], [74, 4], [86, 16], [98, 16]] },
] as const;

function Network() {
  return (
    <Section className="home-band">
      <Container>
        <Reveal>
          <h2>Two sides of the network</h2>
          <p>The Readpath <a href={`${APP_PATH}#/subnet`}>Bittensor subnet</a> rewards miners for what a screen reader will say.</p>
        </Reveal>
        <div className="home-split home-roles">
          {roles.map(({ name, href, text, points }, i) => (
            <Reveal index={i} key={name}>
              <Card>
                <PathLine viewBox="0 0 100 32" points={points} />
                <h3><a href={href}>{name} <Arrow /></a></h3>
                <p>{text}</p>
              </Card>
            </Reveal>
          ))}
        </div>
      </Container>
    </Section>
  );
}

export function Home() {
  return (
    <div className="home">
      <Hero />
      <ListeningExample />
      <BuyerSteps />
      <Proof />
      <WhyNow />
      <Network />
      <Section>
        <Container>
          <Reveal className="home-close">
            <h2>Hear your PDF in order.</h2>
            <div className="home-actions">
              <Button href={FIX_URL}>Fix a PDF <Arrow /></Button>
              <Button href="/pricing/" variant="secondary">See pricing</Button>
            </div>
          </Reveal>
        </Container>
      </Section>
    </div>
  );
}

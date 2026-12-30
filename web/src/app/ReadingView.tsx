// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { resolveUrl } from "../shared/api";
import { Button } from "../shared/Button";
import { Chip } from "../shared/Chip";
import type { Reading, Utterance } from "../shared/types";
import { useEntrance } from "../shared/useEntrance";
import { useReducedMotion } from "../shared/useMedia";
import { buildPath } from "./readingPath";
import { speakReading } from "./speech";
import "./ReadingView.css";

type Side = "before" | "after";

function roleLabel(line: Utterance) {
  if (line.role === "P") return "Paragraph";
  // Use the gateway's own announcement, including the heading level or header scope.
  if (line.spoken?.endsWith(`: ${line.text}`)) return line.spoken.slice(0, -line.text.length - 2);
  return line.role;
}

interface PageProps {
  reading: Reading;
  side: Side;
  page: number;
  url?: string;
  active: number | null;
  zoom: boolean;
  showPath: boolean;
}

function PathPage({ reading, side, page, url, active, zoom, showPath }: PageProps) {
  const svg = useRef<SVGSVGElement>(null);
  const viewport = useRef<HTMLDivElement>(null);
  const { instant, visible } = useEntrance(svg);
  const [missing, setMissing] = useState(false);
  const size = reading.page_sizes[page];
  // A fixed SVG width keeps the markers legible on different paper sizes.
  const width = 918;
  const height = size && size[0] > 0 && size[1] > 0 ? width * size[1] / size[0] : 0;
  const path = useMemo(() => size && buildPath(reading.utterances, page, size, [width, height]),
    [reading, page, size, height]);
  const cursor = path?.points.find(point => point.index === active);
  useEffect(() => {
    const box = viewport.current;
    if (!box || !cursor) return;
    // Follow speech inside the zoom pane without moving keyboard focus or scrolling the site.
    box.scrollLeft = cursor.x / width * box.scrollWidth - box.clientWidth / 2;
    box.scrollTop = cursor.y / height * box.scrollHeight - box.clientHeight / 2;
  }, [cursor, height, zoom]);

  if (!url || !path || !height || !Number.isFinite(height) || missing) {
    return <p className="fix-no-preview">Read the transcript for page {page + 1}. Its image is unavailable.</p>;
  }
  const duration = instant ? 0 : 2.4;
  return (
    <div className="fix-viewport" ref={viewport} tabIndex={0} role="region" aria-label={`Page ${page + 1} preview`}
      style={{ aspectRatio: `${width} / ${height}` }}>
      <div className={zoom ? "fix-sheet fix-zoom" : "fix-sheet"}>
        <img src={resolveUrl(url)} alt={showPath ? `Page ${page + 1} with numbered stops in ${side === "before" ? "original" : "tagged"} reading order` : `Page ${page + 1}. Transcript follows.`}
          onError={() => setMissing(true)} />
        <svg ref={svg} viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" aria-hidden="true"
          data-testid={`reading-path-${side}`} className="fix-overlay" visibility={showPath ? "visible" : "hidden"}>
          {path.d && <motion.path d={path.d} fill="none" stroke="var(--path)" strokeWidth="3"
            strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke"
            initial={false} animate={{ pathLength: visible ? 1 : 0 }} transition={{ duration, ease: "linear" }} />}
          {path.points.map(({ index, x, y, distance }) => (
            <g key={index} transform={`translate(${x} ${y})`} className="fix-marker" data-visible={visible}
              style={{ animationDelay: `${duration * distance / (path.distance || 1)}s` }}>
              <circle r={index < 99 ? 10 : 13} />
              <text y="0.35em">{index + 1}</text>
            </g>
          ))}
          {cursor && <g transform={`translate(${cursor.x} ${cursor.y})`} className="fix-cursor">
            <circle r="23" /><text y="0.35em">{cursor.index + 1}</text>
          </g>}
        </svg>
      </div>
    </div>
  );
}

export function ReadingView({ before, after, urls }: { before: Reading; after?: Reading | null; urls: string[] }) {
  const [side, setSide] = useState<Side>(after ? "after" : "before");
  const [page, setPage] = useState(0);
  const [zoom, setZoom] = useState(false);
  const [showPath, setShowPath] = useState(true);
  const [playing, setPlaying] = useState(false);
  const [active, setActive] = useState<number | null>(null);
  const [voiceError, setVoiceError] = useState(false);
  const cancel = useRef<() => void>(null);
  const list = useRef<HTMLOListElement>(null);
  const reduced = useReducedMotion();
  const reading = side === "after" && after ? after : before;
  const lines = reading.utterances;
  const canSpeak = typeof window.speechSynthesis?.speak === "function" &&
    typeof window.speechSynthesis.cancel === "function" && typeof SpeechSynthesisUtterance === "function";

  useEffect(() => () => cancel.current?.(), []);
  useEffect(() => {
    const box = list.current;
    const item = box?.querySelector<HTMLElement>("[aria-current]");
    if (!box || !item) return;
    if (item.offsetTop < box.scrollTop || item.offsetTop + item.offsetHeight > box.scrollTop + box.clientHeight) {
      box.scrollTop = item.offsetTop - 8;
    }
  }, [active]);

  function stop() {
    cancel.current?.();
    setPlaying(false);
    setActive(null);
  }

  function play() {
    setPlaying(true);
    setVoiceError(false);
    cancel.current = speakReading(window.speechSynthesis, lines, index => {
      setActive(index);
      setPage(lines[index]!.page);
    }, failed => {
      setVoiceError(failed);
      setPlaying(false);
      setActive(null);
    });
  }

  return (
    <div className="fix-reading">
      <div className="fix-tools">
        {after ? <div className="fix-switch" role="group" aria-label="Compare readings">
          {(["before", "after"] as const).map(value => (
            <Button key={value} variant={side === value ? "primary" : "ghost"} aria-pressed={side === value}
              onClick={() => { if (value !== side) { stop(); setSide(value); } }}>
              {value === "before" ? "Before" : "After"}
            </Button>
          ))}
        </div> : <strong>Before tagging</strong>}
        {reading.page_sizes.length > 1 && <label>Page <select value={page} onChange={e => {
          stop(); setPage(Number(e.currentTarget.value));
        }}>
          {reading.page_sizes.map((_, i) => <option key={i} value={i}>{i + 1}</option>)}
        </select></label>}
        <Button variant="ghost" className="fix-path-control" onClick={() => setShowPath(!showPath)}>
          {showPath ? "Hide path" : "Show path"}
        </Button>
        <Button variant="ghost" className="fix-zoom-control" aria-label={zoom ? "Fit page" : "Zoom in"}
          title={zoom ? "Fit page" : "Zoom in"} onClick={() => setZoom(!zoom)}>
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" strokeWidth="2" fill="none">
            <circle cx="10" cy="10" r="8" /><path d="M16 16L22 22M6 10H14" />{!zoom && <path d="M10 6V14" />}
          </svg>
          <span>{zoom ? "Fit page" : "Zoom in"}</span>
        </Button>
        {canSpeak && lines.length > 0 && <Button variant="secondary" onClick={playing ? stop : play}
          aria-label={playing ? "Stop reading" : `Read aloud ${side} tagging`}>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="currentColor">
            <path d={playing ? "M2 2H14V14H2Z" : "M3 1L15 8L3 15Z"} />
          </svg>
          {playing ? "Stop" : "Read aloud"}
        </Button>}
      </div>
      {(!canSpeak || voiceError) && <p role="status">Read aloud is unavailable in this browser. Follow the numbered transcript instead.</p>}
      <motion.div className="fix-comparison" key={`${side}-${page}`} initial={reduced ? false : { opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }} transition={{ duration: reduced ? 0 : 0.25 }}>
        <PathPage reading={reading} side={side} page={page} url={urls[page]} active={active} zoom={zoom} showPath={showPath} />
        <div className="fix-transcript">
          <h3 id="fix-transcript-title">What a screen reader says</h3>
          <ol ref={list} tabIndex={0} aria-labelledby="fix-transcript-title" data-testid={`reading-${side}`}>
            {lines.map((line, index) => line.page === page && (
              <li key={index} value={index + 1} aria-current={active === index ? "step" : undefined}>
                <span className="fix-number" aria-hidden="true">{index + 1}</span>
                <div>{line.role !== "Text" && <Chip tone="accent">{roleLabel(line)}</Chip>} {line.text}</div>
              </li>
            ))}
          </ol>
          {!lines.some(line => line.page === page) && <p>No spoken text on this page.</p>}
        </div>
      </motion.div>
    </div>
  );
}

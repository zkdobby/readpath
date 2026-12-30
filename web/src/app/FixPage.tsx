// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useEffect, useRef, useState } from "react";
import * as api from "../shared/api";
import { Button } from "../shared/Button";
import { Card } from "../shared/Card";
import { Container } from "../shared/Container";
import { ErrorState } from "../shared/ErrorState";
import { Section } from "../shared/Section";
import { Skeleton } from "../shared/Skeleton";
import type { RemediateResult, SampleDetail, SampleSummary } from "../shared/types";
import { ReadingView } from "./ReadingView";
import { Results } from "./Results";
import "./FixPage.css";

type Catalog = api.Loaded<{ samples: SampleSummary[] }>;
type Selection = { title: string; id: string; file?: never } | { title: string; file: File; id?: never };

function recordedLabel(loaded: api.Loaded<object>) {
  if (loaded.source !== "recorded") return null;
  const { data } = loaded;
  const date = "recorded_at" in data && typeof data.recorded_at === "string" ? data.recorded_at.slice(0, 10) : null;
  return `recorded from the gateway${date ? ` on ${date}` : ""}`;
}

function errorMessage(error: unknown) {
  if (error instanceof api.ApiError) {
    if (error.status === 429) return "The gateway is busy. Try again in a few minutes.";
    if (error.status === 422) return "The gateway could not read this PDF. Try an unlocked PDF with selectable text.";
    if (error.status === 413) return "This PDF is too large. Choose a file up to 8 MB.";
  }
  return "The gateway is unreachable. Try again or choose a sample.";
}

function Picker({ catalog, selection, onSelect }: {
  catalog: Catalog; selection: Selection | null; onSelect: (next: Selection) => void;
}) {
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const request = useRef(0);
  const recorded = catalog.source === "recorded";

  async function chooseFile(files: FileList) {
    const id = ++request.current;
    const file = files[0];
    setError("");
    if (!file || files.length !== 1) return setError("Choose one PDF at a time.");
    if (file.size > api.MAX_UPLOAD_BYTES) return setError("This PDF is too large. Choose a file up to 8 MB.");
    try {
      const signature = await file.slice(0, 5).text();
      if (id !== request.current) return;
      if (signature !== "%PDF-") return setError("This file is not a PDF. Choose a PDF to continue.");
      if (recorded) return setError("Uploads need the live gateway. Choose a recorded sample to try Readpath.");
      onSelect({ title: file.name, file });
    } catch {
      if (id === request.current) setError("This file could not be opened. Choose another PDF.");
    }
  }

  return (
    <>
      <div className="fix-intro">
        <div>
          <h1>Fix a PDF</h1>
          <p>{recorded ? "Choose a sample PDF." : "Choose a sample or add your own PDF."} Hear the reading order before and after tagging.</p>
        </div>
        <label className="fix-upload" data-dragging={dragging}
          onDragOver={event => { event.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={event => { event.preventDefault(); setDragging(false); void chooseFile(event.dataTransfer.files); }}>
          <svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 16V3m-6 6 6-6 6 6M3 15v5h18v-5" />
          </svg>
          <span><strong>Choose a PDF or drop it here</strong>
            <small>Up to 8 MB{recorded && ". Uploads need the live gateway."}</small>
          </span>
          <input className="rp-sr-only" type="file" accept="application/pdf,.pdf" data-testid="upload-input"
            onChange={event => {
              if (event.currentTarget.files?.length) void chooseFile(event.currentTarget.files);
              event.currentTarget.value = "";
            }} />
        </label>
      </div>
      {error && <p role="alert" className="fix-notice">{error}</p>}
      <div role="group" aria-label="Sample PDFs" className="fix-samples" data-testid="sample-picker">
        {catalog.data.samples.map(sample => (
          <button type="button" className="fix-sample" key={sample.id} data-testid={`sample-${sample.id}`}
            aria-pressed={selection?.id === sample.id} onClick={() => {
              request.current++;
              setError("");
              onSelect(sample);
            }}>
            <span><b>{sample.kind}</b> · {sample.columns} {sample.columns === 1 ? "column" : "columns"}</span>
            <span className="fix-sample-title">{sample.title}</span>
          </button>
        ))}
      </div>
    </>
  );
}

function Workspace({ selection, catalog }: { selection: Selection; catalog: Catalog }) {
  const [sample, setSample] = useState<api.Loaded<SampleDetail> | null>(null);
  const [result, setResult] = useState<api.Loaded<RemediateResult> | null>(null);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const [retry, setRetry] = useState(0);
  const action = useRef<HTMLDivElement>(null);
  const preview = result?.data ?? sample?.data;
  const tagged = result?.data.status === "done" && result.data.after;
  const recording = recordedLabel(result ?? sample ?? catalog);

  useEffect(() => {
    if (!selection.id) return;
    let current = true;
    api.getSample(selection.id).then(value => {
      if (current) setSample(value);
    }).catch(reason => { if (current) setError(errorMessage(reason)); });
    return () => { current = false; };
  }, [selection.id, retry]);

  useEffect(() => {
    // The action changes from a button to a download link. Keep keyboard users at the result.
    if (result && document.activeElement === document.body) action.current?.focus();
  }, [result]);

  async function run() {
    setWorking(true);
    setError("");
    setResult(null);
    try {
      const loaded = selection.file ? await api.remediateFile(selection.file) : await api.remediateSample(selection.id);
      setResult(loaded);
      if (!loaded.data.after) setError("No miner returned a matching PDF. Try again or choose another file.");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setWorking(false);
    }
  }

  return (
    <>
      <Card className="fix-workspace">
        <div className="fix-title" tabIndex={-1} ref={action}>
          <div>
            <h2>{selection.title}</h2>
            {recording && <small>{recording}</small>}
          </div>
          {tagged && result?.data.tagged_url ? (
            <Button data-testid="download-tagged" download="readpath-tagged.pdf" href={api.resolveUrl(result.data.tagged_url)}>
              Download tagged PDF
            </Button>
          ) : (
            <Button disabled={working || (!selection.file && !sample)} data-testid="run-remediate" onClick={run}>
              Make it readable
            </Button>
          )}
        </div>
        <div className="rp-sr-only" role="status">
          {tagged ? "Tagged PDF ready. Compare the readings or download the PDF." : preview && !working ?
            `Original reading ready for ${selection.title}.` : ""}
        </div>
        {error && <div role="alert" className="fix-notice">
          {error} {!sample && selection.id && <Button variant="secondary" onClick={() => {
            setError(""); setRetry(retry + 1);
          }}>Try again</Button>}
        </div>}
        {working ? <div className="fix-progress">
          <strong>{recording ? "Loading the recorded miner responses…" : "Miners are tagging the PDF…"}</strong>
          <Skeleton lines={5} label={recording ? "Loading recorded readings" : "Miners are tagging the PDF"} />
        </div> : preview ? (
          <ReadingView before={preview.before} after={result?.data.after} urls={preview.page_urls} />
        ) : selection.file ? <p>Choose Make it readable to send this PDF to the gateway and its miners.</p>
          : !error && <Skeleton label="Loading the original reading" lines={5} />}
      </Card>
      {result && <Results result={result.data} />}
    </>
  );
}

export function FixPage() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let current = true;
    api.getSamples().then(value => {
      if (!current) return;
      setCatalog(value);
      setSelection(value.data.samples[0] ?? null);
    }).catch(() => { if (current) setFailed(true); });
    return () => { current = false; };
  }, [retry]);

  return (
    <Section>
      <Container className="fix-page">
        {catalog ? <>
          <Picker catalog={catalog} selection={selection} onSelect={next => {
            setSelection(next); setVersion(value => value + 1);
          }} />
          {selection && <Workspace key={version} selection={selection} catalog={catalog} />}
        </> : <>
          <h1>Fix a PDF</h1>
          {failed ? <ErrorState title="We could not load the samples" onRetry={() => {
            setFailed(false); setRetry(retry + 1);
          }}>Check your connection and try again.</ErrorState> : <Skeleton label="Loading sample PDFs" />}
        </>}
      </Container>
    </Section>
  );
}

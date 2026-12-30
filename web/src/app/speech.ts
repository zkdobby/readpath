// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { Utterance } from "../shared/types";

/** Keep only one line in the browser queue. A cancelled line can still send events. */
export function speakReading(
  synth: Pick<SpeechSynthesis, "speak" | "cancel">,
  lines: Pick<Utterance, "spoken" | "text">[],
  onStart: (index: number) => void,
  onFinish: (failed: boolean) => void,
) {
  let current: SpeechSynthesisUtterance | null = null;
  function next(index: number) {
    const line = lines[index];
    if (!line) {
      current = null;
      onFinish(false);
      return;
    }
    try {
      const speech = new SpeechSynthesisUtterance(line.spoken || line.text);
      current = speech;
      speech.onstart = () => { if (current === speech) onStart(index); };
      speech.onend = () => { if (current === speech) next(index + 1); };
      speech.onerror = () => {
        if (current !== speech) return;
        current = null;
        onFinish(true);
      };
      synth.speak(speech);
    } catch {
      current = null;
      onFinish(true);
    }
  }
  next(0);
  return () => {
    if (!current) return;
    current = null;
    synth.cancel();
  };
}

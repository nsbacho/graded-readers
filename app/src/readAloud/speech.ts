// Read-aloud with the browser's Web Speech API (free, offline on most devices, no server).
//
// Each sentence is its own utterance: sentence highlighting then works on every browser,
// and Chrome's habit of cutting off long utterances can't bite. Word highlighting comes
// from "boundary" events, which many voices fire but some don't (e.g. Chrome's online
// Google voices); without them the reader just keeps the sentence highlighted.

import type { ReadAloudEvents, ReadAloudSource } from "./types";

/** Slower than normal speech, for young readers. 1 is the browser default. */
export const CHILD_RATE = 0.8;

// macOS ships joke voices with en-US tags; never pick these.
const NOVELTY =
  /albert|bad news|bahh|bells|boing|bubbles|cellos|deranged|good news|hysterical|jester|junior|organ|superstar|trinoids|whisper|wobble|zarvox|ralph|fred|kathy/i;
// Voices that sound natural, best first, where the browser offers them.
const PREFERRED = [/samantha/i, /aria|jenny|ava/i, /google us english/i, /natural/i];

/** Pick the best American English voice, or null to let the browser choose. */
export function pickVoice(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | null {
  const usable = voices.filter((v) => !NOVELTY.test(v.name));
  const us = usable.filter((v) => v.lang.replace("_", "-").toLowerCase() === "en-us");
  const pool = us.length ? us : usable.filter((v) => v.lang.toLowerCase().startsWith("en"));
  if (!pool.length) return null;
  const score = (v: SpeechSynthesisVoice) => {
    const p = PREFERRED.findIndex((re) => re.test(v.name));
    // Local voices fire word boundaries more reliably, so they win ties.
    return (p === -1 ? PREFERRED.length : p) * 2 + (v.localService ? 0 : 1);
  };
  return [...pool].sort((a, b) => score(a) - score(b))[0];
}

export class SpeechSource implements ReadAloudSource {
  private synth = typeof window !== "undefined" ? window.speechSynthesis : undefined;
  /** Bumped on every play/stop, so events from a cancelled run are ignored. */
  private run = 0;

  constructor() {
    // Chrome loads its voice list late; asking once starts the load so it's ready by the first tap.
    this.synth?.getVoices();
  }

  get available(): boolean {
    return !!this.synth && typeof SpeechSynthesisUtterance !== "undefined";
  }

  play(sentences: string[], events: ReadAloudEvents): void {
    const synth = this.synth;
    if (!synth) return events.onEnd();
    this.stop();
    const run = this.run;
    const live = () => run === this.run;
    const voice = pickVoice(synth.getVoices());

    const speak = (i: number) => {
      if (!live()) return;
      if (i >= sentences.length) {
        this.run++;
        return events.onEnd();
      }
      const u = new SpeechSynthesisUtterance(sentences[i]);
      u.lang = "en-US";
      if (voice) u.voice = voice;
      u.rate = CHILD_RATE;
      u.onstart = () => live() && events.onSentence(i);
      u.onboundary = (e) => {
        if (live() && (e.name === undefined || e.name === "word")) events.onWord(i, e.charIndex);
      };
      u.onend = () => speak(i + 1);
      u.onerror = (e) => {
        // "interrupted"/"canceled" come from our own stop(); anything else ends the run.
        if (live()) {
          this.run++;
          events.onEnd();
        }
        if (e.error !== "interrupted" && e.error !== "canceled") console.warn("Read-aloud failed:", e.error);
      };
      events.onSentence(i); // some browsers fire onstart late or not at all
      synth.speak(u);
    };
    speak(0);
  }

  stop(): void {
    this.run++;
    this.synth?.cancel();
  }
}

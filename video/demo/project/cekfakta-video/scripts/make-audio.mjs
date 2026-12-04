// Generates the instrumental track and all sound effects. No dependencies.
// Usage: npm run audio
//
// Music: 120 BPM, 4/4, A minor (Am, F, C, G). A kick and a bass note land on every beat,
// and the pads and plucks "duck" on each kick so the bass pumps. This matches BEATS in src/beats.ts.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SR = 44100;
const BPM = 120;
const BEAT = 60 / BPM; // 0.5 s
const BARS = 64; // 256 beats, matches TOTAL_BEATS
const DUR = BARS * 4 * BEAT; // 128 s
const N = Math.floor(DUR * SR);

let seed = 1337;
const rnd = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return (seed / 4294967296) * 2 - 1;
};

const TAU = Math.PI * 2;
const WAVES = {
  sine: (p) => Math.sin(p),
  tri: (p) => (2 / Math.PI) * Math.asin(Math.sin(p)),
  bass: (p) => Math.tanh(1.6 * (Math.sin(p) + 0.45 * Math.sin(2 * p) + 0.2 * Math.sin(3 * p))),
};
const panGains = (pan) => {
  const a = ((pan + 1) * Math.PI) / 4;
  return [Math.cos(a), Math.sin(a)];
};

function voice(bus, startSec, durSec, freq, gain, o = {}) {
  const {wave = 'sine', attack = 0.01, release = 0.08, decay = 0, pan = 0, detune = 0} = o;
  const s0 = Math.floor(startSec * SR);
  const len = Math.floor(durSec * SR);
  const [gl, gr] = panGains(pan);
  const w = WAVES[wave];
  for (let i = 0; i < len; i++) {
    const idx = s0 + i;
    if (idx >= N) break;
    const t = i / SR;
    const env =
      Math.min(1, t / attack) *
      (t > durSec - release ? Math.max(0, (durSec - t) / release) : 1) *
      Math.exp(-decay * t);
    let x = w(TAU * freq * t);
    if (detune) x = 0.5 * (x + w(TAU * freq * (1 + detune) * t));
    x *= env * gain;
    bus[0][idx] += x * gl;
    bus[1][idx] += x * gr;
  }
}

function kick(bus, startSec, gain = 0.95) {
  const s0 = Math.floor(startSec * SR);
  const len = Math.floor(0.4 * SR);
  for (let i = 0; i < len; i++) {
    const idx = s0 + i;
    if (idx >= N) break;
    const t = i / SR;
    const phase = TAU * (46 * t + (125 / 36) * (1 - Math.exp(-36 * t)));
    const x = (Math.sin(phase) * Math.exp(-t * 9) + (t < 0.004 ? 0.4 : 0)) * gain;
    bus[0][idx] += x;
    bus[1][idx] += x;
  }
}

function noiseHit(bus, startSec, durSec, gain, decay, pan = 0) {
  const s0 = Math.floor(startSec * SR);
  const len = Math.floor(durSec * SR);
  const [gl, gr] = panGains(pan);
  let prev = 0;
  for (let i = 0; i < len; i++) {
    const idx = s0 + i;
    if (idx >= N) break;
    const t = i / SR;
    const n = rnd();
    const hp = n - prev; // crude high-pass
    prev = n;
    const x = hp * Math.exp(-t * decay) * gain;
    bus[0][idx] += x * gl;
    bus[1][idx] += x * gr;
  }
}

const CHORDS = [
  {pad: [220.0, 261.63, 329.63], arp: [440.0, 523.25, 659.25], root: 55.0, fifth: 82.41}, // Am
  {pad: [174.61, 220.0, 261.63], arp: [349.23, 440.0, 523.25], root: 43.65, fifth: 65.41}, // F
  {pad: [261.63, 329.63, 392.0], arp: [523.25, 659.25, 783.99], root: 65.41, fifth: 98.0}, // C
  {pad: [196.0, 246.94, 293.66], arp: [392.0, 493.88, 587.33], root: 49.0, fifth: 73.42}, // G
];
const ARP_PATTERN = [0, 1, 2, 1, 2, 1, 0, 1];

function makeMusic() {
  const tonal = [new Float32Array(N), new Float32Array(N)];
  const drums = [new Float32Array(N), new Float32Array(N)];

  for (let bar = 0; bar < BARS; bar++) {
    const t0 = bar * 4 * BEAT;
    const ch = CHORDS[bar % 4];
    const last = bar === BARS - 1;

    // Pad on every bar
    for (const f of ch.pad) {
      voice(tonal, t0, 4 * BEAT + 0.4, f, 0.07, {wave: 'sine', attack: 0.35, release: 0.5, detune: 0.004});
    }
    // Plucks from bar 2
    if (bar >= 2 && !last) {
      for (let s = 0; s < 8; s++) {
        const f = ch.arp[ARP_PATTERN[s]];
        voice(tonal, t0 + s * BEAT / 2, 0.42, f, 0.06, {wave: 'tri', attack: 0.004, release: 0.1, decay: 7, pan: s % 2 ? 0.45 : -0.45});
      }
    }
    // Bass from bar 2
    if (bar >= 2 && !last) {
      const pattern = [
        [0, ch.root, 0.42],
        [2, ch.root, 0.2],
        [3, ch.root * 2, 0.2],
        [5, ch.root, 0.2],
        [6, ch.fifth, 0.4],
      ];
      for (const [step, f, d] of pattern) {
        voice(tonal, t0 + (step * BEAT) / 2, d, f, 0.34, {wave: 'bass', attack: 0.006, release: 0.05});
      }
    }
    // Kick on every beat from bar 1
    if (bar >= 1) {
      for (let b = 0; b < 4; b++) {
        if (last && b > 0) break;
        kick(drums, t0 + b * BEAT);
      }
    }
    // Clap on beats 2 and 4, hats on off-beats, from bar 4
    if (bar >= 4 && bar < BARS - 2) {
      for (const b of [1, 3]) {
        noiseHit(drums, t0 + b * BEAT, 0.18, 0.4, 24);
        noiseHit(drums, t0 + b * BEAT + 0.012, 0.12, 0.25, 30);
      }
      for (let s = 0; s < 4; s++) {
        noiseHit(drums, t0 + s * BEAT + BEAT / 2, 0.06, 0.16, 110, s % 2 ? 0.3 : -0.3);
      }
    }
  }

  // Sidechain: pads, plucks and bass duck on every beat
  const beatSamples = Math.round(SR * BEAT);
  const out = [new Float32Array(N), new Float32Array(N)];
  for (let i = 0; i < N; i++) {
    const inBeat = (i % beatSamples) / SR;
    const duck = i >= 4 * beatSamples ? 1 - 0.6 * Math.exp(-inBeat / 0.1) : 1;
    out[0][i] = tonal[0][i] * duck + drums[0][i];
    out[1][i] = tonal[1][i] * duck + drums[1][i];
  }

  // Master: normalise and fade
  let peak = 0;
  for (let i = 0; i < N; i++) peak = Math.max(peak, Math.abs(out[0][i]), Math.abs(out[1][i]));
  const g = 0.88 / (peak || 1);
  const fadeIn = Math.floor(0.4 * SR);
  const fadeOut = Math.floor(3 * SR);
  for (let i = 0; i < N; i++) {
    const f = Math.min(1, i / fadeIn) * Math.min(1, (N - i) / fadeOut);
    out[0][i] *= g * f;
    out[1][i] *= g * f;
  }
  return out;
}

function writeWav(file, channels) {
  const n = channels[0].length;
  const nch = channels.length;
  const buf = Buffer.alloc(44 + n * nch * 2);
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + n * nch * 2, 4);
  buf.write('WAVEfmt ', 8);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(nch, 22);
  buf.writeUInt32LE(SR, 24);
  buf.writeUInt32LE(SR * nch * 2, 28);
  buf.writeUInt16LE(nch * 2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36);
  buf.writeUInt32LE(n * nch * 2, 40);
  let o = 44;
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < nch; c++) {
      const v = Math.max(-1, Math.min(1, channels[c][i]));
      buf.writeInt16LE(Math.round(v * 32767), o);
      o += 2;
    }
  }
  fs.mkdirSync(path.dirname(file), {recursive: true});
  fs.writeFileSync(file, buf);
}

// ---------- Sound effects (mono) ----------
const mono = (sec, fn) => {
  const n = Math.floor(sec * SR);
  const a = new Float32Array(n);
  for (let i = 0; i < n; i++) a[i] = fn(i / SR, i);
  return a;
};
const normalise = (a, peak = 0.8) => {
  let m = 0;
  for (const v of a) m = Math.max(m, Math.abs(v));
  const g = peak / (m || 1);
  for (let i = 0; i < a.length; i++) a[i] *= g;
  return a;
};
const addAt = (target, src, startSec, gain = 1) => {
  const s0 = Math.floor(startSec * SR);
  for (let i = 0; i < src.length && s0 + i < target.length; i++) target[s0 + i] += src[i] * gain;
};

const sfx = {};

sfx.typing = (() => {
  const a = new Float32Array(Math.floor(2.0 * SR));
  let t0 = 0.02;
  while (t0 < 1.9) {
    const g = 0.5 + 0.5 * Math.abs(rnd());
    let prev = 0;
    const click = mono(0.03, (t) => {
      const n = rnd();
      const hp = n - prev;
      prev = n;
      return (hp * 0.5 * Math.exp(-t * 220) + Math.sin(TAU * 1400 * t) * 0.25 * Math.exp(-t * 260)) * g;
    });
    addAt(a, click, t0);
    t0 += 0.045 + Math.abs(rnd()) * 0.07;
  }
  return a;
})();

sfx.send = mono(0.3, (t) => {
  const f = 520 + 700 * Math.min(1, t / 0.2);
  return Math.sin(TAU * f * t) * Math.exp(-t * 9) * Math.min(1, t / 0.005);
});

sfx.receive = (() => {
  const a = new Float32Array(Math.floor(0.7 * SR));
  addAt(a, mono(0.6, (t) => Math.sin(TAU * 880 * t) * Math.exp(-t * 8)), 0);
  addAt(a, mono(0.6, (t) => Math.sin(TAU * 1318.5 * t) * Math.exp(-t * 8)), 0.09);
  return a;
})();

sfx.pop = mono(0.14, (t) => Math.sin(TAU * (300 + 450 * Math.exp(-t * 40)) * t) * Math.exp(-t * 32) * Math.min(1, t / 0.002));

sfx.notify = (() => {
  const a = new Float32Array(Math.floor(0.35 * SR));
  addAt(a, mono(0.2, (t) => Math.sin(TAU * 988 * t) * Math.exp(-t * 18)), 0);
  addAt(a, mono(0.2, (t) => Math.sin(TAU * 1318.5 * t) * Math.exp(-t * 18)), 0.07);
  return a;
})();

sfx.whoosh = (() => {
  let lp = 0;
  const dur = 0.6;
  return mono(dur, (t) => {
    const k = Math.sin((t / dur) * Math.PI);
    const coef = 0.02 + 0.5 * k * k;
    lp += coef * (rnd() - lp);
    return lp * k * 2.5;
  });
})();

sfx.stamp = (() => {
  const a = new Float32Array(Math.floor(0.5 * SR));
  addAt(a, mono(0.5, (t) => Math.sin(TAU * (40 + 60 * Math.exp(-t * 30)) * t) * Math.exp(-t * 9)), 0, 1);
  let prev = 0;
  addAt(a, mono(0.06, (t) => {
    const n = rnd();
    const hp = n - prev;
    prev = n;
    return hp * Math.exp(-t * 60) * 0.5;
  }), 0, 1);
  return a;
})();

sfx.meter = (() => {
  const a = new Float32Array(Math.floor(1.0 * SR));
  for (let i = 0; i < 12; i++) {
    const f = 600 + i * 75;
    addAt(a, mono(0.05, (t) => Math.sin(TAU * f * t) * Math.exp(-t * 70)), i * 0.075);
  }
  return a;
})();

sfx.chime = (() => {
  const a = new Float32Array(Math.floor(1.3 * SR));
  [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
    addAt(a, mono(1.0, (t) => Math.sin(TAU * f * t) * Math.exp(-t * 6)), i * 0.12, 0.8);
  });
  return a;
})();

sfx.buzz = mono(0.35, (t) => {
  const p1 = (110 * t) % 1;
  const p2 = (117 * t) % 1;
  return ((p1 * 2 - 1) + (p2 * 2 - 1)) * 0.5 * Math.exp(-t * 6) * Math.min(1, t / 0.005);
});

sfx.card = (() => {
  let lp = 0;
  const a = mono(0.3, (t) => {
    lp += (0.03 + 0.3 * Math.min(1, t / 0.12)) * (rnd() - lp);
    return lp * Math.exp(-t * 12) * 2;
  });
  addAt(a, mono(0.15, (t) => Math.sin(TAU * (260 + 300 * Math.exp(-t * 30)) * t) * Math.exp(-t * 28)), 0.04, 0.6);
  return a;
})();

// ---------- Write everything ----------
console.log('Rendering music (128 s)...');
writeWav(path.join(ROOT, 'public/audio/music.wav'), makeMusic());
for (const [name, data] of Object.entries(sfx)) {
  writeWav(path.join(ROOT, `public/sfx/${name}.wav`), [normalise(data)]);
}
console.log('Done: public/audio/music.wav and', Object.keys(sfx).length, 'sound effects in public/sfx/');

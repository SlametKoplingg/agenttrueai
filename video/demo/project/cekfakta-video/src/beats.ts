import {createContext, useContext} from 'react';
import {useCurrentFrame} from 'remotion';

/**
 * BEAT GRID
 * The music made by `npm run audio` is 120 BPM in 4/4, with a kick and a bass note on every beat.
 * One beat = 15 frames at 30fps. Every scene starts on a beat, and every transition is centred
 * on a beat, so the wipes land on the bass.
 *
 * If you swap in your own track, replace BEATS with the frame of each kick/bass hit.
 * Example: a hit at 2.4 seconds is frame Math.round(2.4 * 30) = 72.
 * The array needs at least TOTAL_BEATS + 1 entries (257).
 */
export const FPS = 30;
export const BPM = 120;
export const FRAMES_PER_BEAT = (FPS * 60) / BPM;

/** Length of each scene in beats: opening, problem, demo 1, demo 2, how it works, why it matters, closing. */
export const SCENE_BEATS = [16, 24, 52, 48, 48, 44, 24] as const;
export const TOTAL_BEATS = SCENE_BEATS.reduce((a, b) => a + b, 0); // 256 beats

export const BEATS: number[] = Array.from({length: TOTAL_BEATS + 1}, (_, i) =>
  Math.round(i * FRAMES_PER_BEAT)
);

export const SCENE_STARTS: number[] = (() => {
  let beat = 0;
  return SCENE_BEATS.map((n) => {
    const start = BEATS[beat];
    beat += n;
    return start;
  });
})();

export const TOTAL_FRAMES = BEATS[TOTAL_BEATS]; // 3840 frames = 2:08

export const SCENE_FRAMES: number[] = SCENE_STARTS.map((start, i) =>
  (i + 1 < SCENE_STARTS.length ? SCENE_STARTS[i + 1] : TOTAL_FRAMES) - start
);

/** 1 right on a beat, fading to 0 before the next one. */
export const pulseAt = (absoluteFrame: number, decay = 9): number => {
  let last = 0;
  for (let i = 0; i < BEATS.length; i++) {
    if (BEATS[i] <= absoluteFrame) last = BEATS[i];
    else break;
  }
  const since = absoluteFrame - last;
  const x = Math.max(0, 1 - since / decay);
  return x * x;
};

export const SceneStartContext = createContext(0);

/** Bass pulse for use inside a scene (handles the scene's offset for you). */
export const usePulse = (decay = 9): number => {
  const frame = useCurrentFrame();
  const start = useContext(SceneStartContext);
  return pulseAt(frame + start, decay);
};

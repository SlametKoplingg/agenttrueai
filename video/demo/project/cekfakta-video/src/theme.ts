import {Easing, interpolate} from 'remotion';

// Fonts are bundled locally in public/fonts/ (downloaded from Google Fonts,
// same families the design uses) — the VM proxy breaks SSL to fonts.gstatic.com
// inside headless Chrome, so @remotion/google-fonts cannot load them at render
// time. The @font-face rules live in src/Composition.tsx.
export const FF_DISPLAY = `'Bricolage Grotesque', system-ui, sans-serif`;
export const FF_SERIF = `'Newsreader', Georgia, serif`;

export const C = {
  cream: '#F5EFE3',
  paper: '#FAF6EC',
  paperDeep: '#EFE6D3',
  ink: '#2B2622',
  inkSoft: '#6B5F54',
  line: '#D9CDB6',
  teal: '#3F7F78',
  tealSoft: '#DCE9E4',
  terracotta: '#B5553A',
  terracottaSoft: '#F1D9CC',
  ochre: '#A8741A',
  ochreSoft: '#F3E5C2',
  taupe: '#7E7365',
  taupeSoft: '#E6DFD2',
};

export type Verdict = 'TRUE' | 'FALSE' | 'MISLEADING' | 'UNVERIFIABLE';

export const VERDICT: Record<Verdict, {fg: string; soft: string; hint: string}> = {
  TRUE: {fg: C.teal, soft: C.tealSoft, hint: 'The evidence supports the claim.'},
  FALSE: {fg: C.terracotta, soft: C.terracottaSoft, hint: 'The evidence says the claim is wrong.'},
  MISLEADING: {fg: C.ochre, soft: C.ochreSoft, hint: 'Partly right, but missing context.'},
  UNVERIFIABLE: {fg: C.taupe, soft: C.taupeSoft, hint: 'Not enough reliable evidence.'},
};

export const EASE_OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const EASE_IO = Easing.inOut(Easing.cubic);

/** 0 to 1 progress between `start` and `start + dur`. */
export const prog = (
  frame: number,
  start: number,
  dur: number,
  easing: (t: number) => number = EASE_OUT
): number =>
  interpolate(frame, [start, start + dur], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing,
  });

export const fmt = (n: number): string =>
  Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');

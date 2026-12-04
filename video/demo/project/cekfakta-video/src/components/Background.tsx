import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C} from '../theme';
import {usePulse} from '../beats';

const NOISE = `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.35  0 0 0 0 0.28  0 0 0 0 0.2  0 0 0 0.09 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")`;

type Blob = {x: number; y: number; r: number; c: string};

const BLOBS: Blob[][] = [
  [
    {x: 1500, y: 260, r: 560, c: C.tealSoft},
    {x: 160, y: 980, r: 480, c: C.terracottaSoft},
  ],
  [
    {x: 380, y: 160, r: 520, c: C.ochreSoft},
    {x: 1700, y: 960, r: 560, c: C.tealSoft},
  ],
  [
    {x: 1650, y: 120, r: 520, c: C.terracottaSoft},
    {x: 260, y: 900, r: 560, c: C.tealSoft},
  ],
  [
    {x: 300, y: 300, r: 560, c: C.tealSoft},
    {x: 1600, y: 900, r: 520, c: C.ochreSoft},
  ],
];

export const Background: React.FC<{variant?: number}> = ({variant = 0}) => {
  const pulse = usePulse(10);
  const blobs = BLOBS[variant % BLOBS.length];
  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, ${C.paper} 0%, ${C.cream} 100%)`}}>
      {blobs.map((b, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: b.x - b.r,
            top: b.y - b.r,
            width: b.r * 2,
            height: b.r * 2,
            borderRadius: '50%',
            background: `radial-gradient(circle, ${b.c} 0%, ${b.c}00 70%)`,
            transform: `scale(${1 + 0.035 * pulse})`,
          }}
        />
      ))}
      <AbsoluteFill style={{backgroundImage: NOISE, opacity: 0.7}} />
    </AbsoluteFill>
  );
};

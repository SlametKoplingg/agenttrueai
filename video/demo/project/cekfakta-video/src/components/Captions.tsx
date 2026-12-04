import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, FF_DISPLAY, prog} from '../theme';

export type CaptionItem = {at: number; step?: number; title: string; sub: string};

/** Stacked captions: each one fades in at `at` and out when the next one starts. */
export const Captions: React.FC<{items: CaptionItem[]; width: number; height?: number}> = ({
  items,
  width,
  height = 380,
}) => {
  const frame = useCurrentFrame();
  return (
    <div style={{position: 'relative', width, height, fontFamily: FF_DISPLAY}}>
      {items.map((it, i) => {
        const next = items[i + 1]?.at;
        const inP = prog(frame, it.at, 16);
        const outP = next === undefined ? 0 : prog(frame, next - 10, 10);
        const opacity = inP * (1 - outP);
        if (opacity <= 0.001) return null;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: 0,
              top: 0,
              width,
              opacity,
              transform: `translateY(${(1 - inP) * 32 - outP * 24}px)`,
            }}
          >
            {it.step !== undefined && (
              <div
                style={{
                  width: 64,
                  height: 64,
                  borderRadius: 32,
                  border: `3px solid ${C.teal}`,
                  color: C.teal,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 34,
                  fontWeight: 700,
                  marginBottom: 24,
                }}
              >
                {it.step}
              </div>
            )}
            <div style={{fontSize: 68, fontWeight: 800, lineHeight: 1.02, letterSpacing: -2, color: C.ink}}>
              {it.title}
            </div>
            <div style={{fontSize: 34, lineHeight: 1.35, color: C.inkSoft, marginTop: 20}}>{it.sub}</div>
          </div>
        );
      })}
    </div>
  );
};

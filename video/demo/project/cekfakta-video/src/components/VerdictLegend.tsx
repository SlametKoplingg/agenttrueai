import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, FF_DISPLAY, VERDICT, Verdict, prog} from '../theme';

const ORDER: Verdict[] = ['TRUE', 'FALSE', 'MISLEADING', 'UNVERIFIABLE'];

/** The four verdicts with plain-English meanings. `active` lights up from `activeFrom`. */
export const VerdictLegend: React.FC<{at: number; active?: Verdict; activeFrom?: number; width?: number}> = ({
  at,
  active,
  activeFrom = 0,
  width = 480,
}) => {
  const frame = useCurrentFrame();
  return (
    <div style={{width, fontFamily: FF_DISPLAY, display: 'flex', flexDirection: 'column', gap: 8}}>
      {ORDER.map((v, i) => {
        const p = prog(frame, at + i * 8, 14);
        const on = active === v && frame >= activeFrom;
        return (
          <div
            key={v}
            style={{
              opacity: p,
              transform: `translateX(${(1 - p) * -30}px) scale(${on ? 1.03 : 1})`,
              transformOrigin: 'left center',
              padding: '10px 16px',
              borderRadius: 16,
              background: on ? VERDICT[v].soft : 'transparent',
              border: `2px solid ${on ? VERDICT[v].fg : 'transparent'}`,
            }}
          >
            <span
              style={{
                display: 'inline-block',
                background: VERDICT[v].fg,
                color: C.paper,
                fontSize: 24,
                fontWeight: 800,
                letterSpacing: 1.5,
                padding: '3px 14px',
                borderRadius: 10,
              }}
            >
              {v}
            </span>
            <div style={{fontSize: 25, color: C.inkSoft, marginTop: 6}}>{VERDICT[v].hint}</div>
          </div>
        );
      })}
    </div>
  );
};

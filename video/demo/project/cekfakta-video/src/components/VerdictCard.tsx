import React from 'react';
import {Easing, interpolate} from 'remotion';
import {C, EASE_IO, FF_DISPLAY, FF_SERIF, VERDICT, prog} from '../theme';
import {CardData} from '../data';
import {LinkIcon} from './Icons';

export type CardHighlight = 'confidence' | 'quotes' | null;

/**
 * The verdict card. `t` is frames since the card appeared:
 * stamp at t=30, confidence bar at t=45, quotes at t=105 and t=165.
 */
export const VerdictCard: React.FC<{data: CardData; t: number; highlight?: CardHighlight}> = ({
  data,
  t,
  highlight = null,
}) => {
  const v = VERDICT[data.verdict];
  const stampP = prog(t, 30, 12, Easing.out(Easing.back(2.2)));
  const stampScale = interpolate(stampP, [0, 1], [1.8, 1]);
  const stampOpacity = prog(t, 30, 5);
  const confP = prog(t, 45, 45, EASE_IO);
  const ring = (on: boolean): React.CSSProperties => ({
    padding: 12,
    margin: -12,
    borderRadius: 18,
    boxShadow: on ? `0 0 0 5px ${C.teal}66` : '0 0 0 0 transparent',
    background: on ? `${C.teal}12` : 'transparent',
  });

  return (
    <div
      style={{
        position: 'relative',
        width: 860,
        padding: '30px 36px 34px 48px',
        background: C.paper,
        border: `2px solid ${C.line}`,
        borderRadius: 26,
        overflow: 'hidden',
        fontFamily: FF_DISPLAY,
        boxShadow: '0 10px 30px rgba(90,60,30,0.10)',
      }}
    >
      <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: 14, background: v.fg}} />

      <div style={{fontSize: 30, fontWeight: 600, color: C.ink, lineHeight: 1.2}}>“{data.claim}”</div>

      <div style={ring(highlight === 'confidence')}>
        <div style={{marginTop: 22, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end'}}>
          <div
            style={{
              opacity: stampOpacity,
              transform: `rotate(-4deg) scale(${stampScale})`,
              transformOrigin: 'left center',
              background: v.fg,
              color: C.paper,
              fontSize: 44,
              fontWeight: 800,
              letterSpacing: 2,
              padding: '6px 26px',
              borderRadius: 14,
              boxShadow: `0 0 0 4px ${C.paper}, 0 0 0 7px ${v.fg}`,
            }}
          >
            {data.verdict}
          </div>
          <div style={{textAlign: 'right'}}>
            <div style={{fontSize: 22, color: C.inkSoft}}>Confidence</div>
            <div style={{fontSize: 56, fontWeight: 800, color: v.fg, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>
              {(data.confidence * confP).toFixed(2)}
            </div>
          </div>
        </div>
        <div style={{marginTop: 16, height: 16, borderRadius: 8, background: C.line, overflow: 'hidden'}}>
          <div style={{width: `${data.confidence * 100 * confP}%`, height: '100%', background: v.fg, borderRadius: 8}} />
        </div>
      </div>

      <div style={{...ring(highlight === 'quotes'), marginTop: 36}}>
        {data.quotes.map((q, i) => {
          const p = prog(t, 105 + i * 60, 14);
          return (
            <div
              key={i}
              style={{
                opacity: p,
                transform: `translateY(${(1 - p) * 20}px)`,
                borderLeft: `5px solid ${v.fg}`,
                paddingLeft: 20,
                marginTop: i === 0 ? 0 : 20,
              }}
            >
              <div style={{fontFamily: FF_SERIF, fontStyle: 'italic', fontSize: 29, lineHeight: 1.3, color: C.ink}}>
                “{q.text}”
              </div>
              <div style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 8}}>
                <LinkIcon size={24} color={C.teal} />
                <span style={{fontSize: 23, color: C.teal, textDecoration: 'underline'}}>{q.source}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

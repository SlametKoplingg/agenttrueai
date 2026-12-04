import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {C, FF_DISPLAY, prog} from '../theme';
import {CardData} from '../data';
import {CheckIcon, PlaneIcon} from './Icons';
import {CardHighlight, VerdictCard} from './VerdictCard';

export type Timeline = {
  typeStart: number; // user starts typing
  typeEnd: number; // user finishes typing
  sendAt: number; // message sent
  thinkAt: number; // bot starts "typing"
  cardAt: number; // verdict card slides in
};

export const TelegramWindow: React.FC<{
  claim: string;
  data: CardData;
  tl: Timeline;
  highlight?: CardHighlight;
  time?: string;
  height?: number;
}> = ({claim, data, tl, highlight = null, time = '09:41', height = 900}) => {
  const frame = useCurrentFrame();
  const enter = prog(frame, 0, 24);

  const typedFrac = interpolate(frame, [tl.typeStart, tl.typeEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const sent = frame >= tl.sendAt;
  const inputText = sent ? '' : claim.slice(0, Math.floor(claim.length * typedFrac));
  const caret = !sent && frame >= tl.typeStart - 15 && Math.floor(frame / 8) % 2 === 0;
  const userP = prog(frame, tl.sendAt, 14);
  const thinking = frame >= tl.thinkAt && frame < tl.cardAt;
  const cardP = prog(frame, tl.cardAt, 18);
  const sendPulse = 1 + 0.3 * Math.max(0, 1 - Math.abs(frame - tl.sendAt) / 7);

  return (
    <div
      style={{
        width: 1200,
        height,
        borderRadius: 36,
        background: C.paper,
        border: `2px solid ${C.line}`,
        boxShadow: '0 50px 90px rgba(90,60,30,0.18)',
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'column',
        fontFamily: FF_DISPLAY,
        opacity: enter,
        transform: `translateY(${(1 - enter) * 50}px)`,
      }}
    >
      {/* Header */}
      <div
        style={{
          height: 96,
          padding: '0 36px',
          display: 'flex',
          alignItems: 'center',
          gap: 22,
          borderBottom: `2px solid ${C.line}`,
          flexShrink: 0,
        }}
      >
        <div
          style={{
            width: 62,
            height: 62,
            borderRadius: 31,
            background: C.teal,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <CheckIcon size={36} color={C.paper} stroke={3} />
        </div>
        <div>
          <div style={{fontSize: 32, fontWeight: 700, color: C.ink, lineHeight: 1.1}}>agenttrueai</div>
          <div style={{fontSize: 22, color: thinking ? C.teal : C.inkSoft}}>
            {thinking ? 'typing...' : '@agenttrueai_bot'}
          </div>
        </div>
      </div>

      {/* Chat */}
      <div
        style={{
          flex: 1,
          background: C.paperDeep,
          padding: '28px 36px',
          display: 'flex',
          flexDirection: 'column',
          gap: 20,
          overflow: 'hidden',
        }}
      >
        {sent && (
          <div
            style={{
              alignSelf: 'flex-end',
              maxWidth: 760,
              background: C.teal,
              color: C.paper,
              fontSize: 32,
              padding: '16px 26px',
              borderRadius: '26px 26px 6px 26px',
              opacity: userP,
              transform: `translateY(${(1 - userP) * 160}px) scale(${0.9 + 0.1 * userP})`,
              transformOrigin: 'right bottom',
            }}
          >
            {claim}
            <span style={{fontSize: 18, opacity: 0.75, marginLeft: 14}}>{time}</span>
          </div>
        )}

        {thinking && (
          <div
            style={{
              alignSelf: 'flex-start',
              background: C.paper,
              border: `2px solid ${C.line}`,
              borderRadius: '26px 26px 26px 6px',
              padding: '24px 32px',
              display: 'flex',
              gap: 12,
            }}
          >
            {[0, 1, 2].map((i) => (
              <div
                key={i}
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: 7,
                  background: C.inkSoft,
                  opacity: 0.3 + 0.7 * Math.max(0, Math.sin((frame - i * 4) / 5)),
                }}
              />
            ))}
          </div>
        )}

        {frame >= tl.cardAt && (
          <div
            style={{
              alignSelf: 'flex-start',
              opacity: cardP,
              transform: `translateY(${(1 - cardP) * 60}px) scale(${0.96 + 0.04 * cardP})`,
              transformOrigin: 'left top',
            }}
          >
            <VerdictCard data={data} t={frame - tl.cardAt} highlight={highlight} />
          </div>
        )}
      </div>

      {/* Input bar */}
      <div
        style={{
          height: 100,
          padding: '0 28px',
          display: 'flex',
          alignItems: 'center',
          gap: 18,
          borderTop: `2px solid ${C.line}`,
          flexShrink: 0,
        }}
      >
        <div
          style={{
            flex: 1,
            height: 64,
            borderRadius: 32,
            background: C.paperDeep,
            padding: '0 28px',
            display: 'flex',
            alignItems: 'center',
            fontSize: 30,
            color: C.ink,
            whiteSpace: 'nowrap',
            overflow: 'hidden',
          }}
        >
          {inputText.length === 0 && !caret ? (
            <span style={{color: C.inkSoft, opacity: 0.7}}>Message</span>
          ) : (
            <>
              {inputText}
              <span style={{color: C.teal, opacity: caret ? 1 : 0}}>|</span>
            </>
          )}
        </div>
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: 32,
            background: C.teal,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transform: `scale(${sendPulse})`,
          }}
        >
          <PlaneIcon size={32} color={C.paper} />
        </div>
      </div>
    </div>
  );
};

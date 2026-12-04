import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {Sfx} from '../components/Sfx';
import {Voiceover} from '../components/Voiceover';
import {C, EASE_OUT, FF_DISPLAY, fmt, prog} from '../theme';

type Msg = {name: string; color: string; text: string; fwd: number; indent: number};

const MESSAGES: Msg[] = [
  {name: 'Aunt Rina', color: C.terracotta, text: 'Hot water every morning kills any virus. Doctors confirm.', fwd: 3200, indent: 0},
  {name: 'Dimas', color: C.teal, text: 'SHARE before they delete this!!', fwd: 18900, indent: 70},
  {name: 'Pak Budi', color: C.ochre, text: 'Banks will freeze all savings on Friday. Withdraw now.', fwd: 7450, indent: 20},
  {name: 'Sari', color: C.teal, text: 'This coin will go up 100x by Friday. Trust me.', fwd: 41000, indent: 90},
  {name: 'Wawan', color: C.terracotta, text: 'Lemon water cures diabetes. My cousin tried it.', fwd: 12600, indent: 10},
  {name: 'Aunt Rina', color: C.terracotta, text: 'Forward to 10 people or bad luck for a year.', fwd: 26300, indent: 60},
];

// Scene 2: 24 beats (12 seconds). A message pops in every 2 beats.
export const Scene2Problem: React.FC = () => {
  const frame = useCurrentFrame();

  const falseBar = prog(frame, 150, 60);
  const fixBar = prog(frame, 225, 120);

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={1} />

      {/* Group chat */}
      <div
        style={{
          position: 'absolute',
          left: 120,
          top: 80,
          width: 860,
          height: 920,
          borderRadius: 36,
          background: C.paper,
          border: `2px solid ${C.line}`,
          boxShadow: '0 50px 90px rgba(90,60,30,0.16)',
          overflow: 'hidden',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <div
          style={{
            height: 92,
            padding: '0 34px',
            display: 'flex',
            alignItems: 'center',
            gap: 20,
            borderBottom: `2px solid ${C.line}`,
            flexShrink: 0,
          }}
        >
          <div
            style={{
              width: 58,
              height: 58,
              borderRadius: 29,
              background: C.ochre,
              color: C.paper,
              fontSize: 32,
              fontWeight: 800,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            N
          </div>
          <div>
            <div style={{fontSize: 30, fontWeight: 700, color: C.ink, lineHeight: 1.1}}>Neighborhood group</div>
            <div style={{fontSize: 21, color: C.inkSoft}}>214 members</div>
          </div>
        </div>

        <div
          style={{
            flex: 1,
            background: C.paperDeep,
            padding: '22px 30px',
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
            overflow: 'hidden',
          }}
        >
          {MESSAGES.map((m, i) => {
            const at = 15 + i * 30;
            if (frame < at) return null;
            const p = prog(frame, at, 14, Easing.out(Easing.back(1.4)));
            const count = m.fwd * prog(frame, at, 90, EASE_OUT);
            return (
              <div
                key={i}
                style={{
                  alignSelf: 'flex-start',
                  marginLeft: m.indent,
                  width: 640,
                  background: C.paper,
                  border: `2px solid ${C.line}`,
                  borderRadius: '24px 24px 24px 6px',
                  padding: '12px 22px 14px',
                  opacity: Math.min(1, p),
                  transform: `scale(${0.9 + 0.1 * p}) translateY(${(1 - p) * 24}px)`,
                  transformOrigin: 'left bottom',
                }}
              >
                <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
                  <span style={{fontSize: 24, fontWeight: 700, color: m.color}}>{m.name}</span>
                  <span style={{fontSize: 20, color: C.inkSoft}}>Forwarded {fmt(count)} times</span>
                </div>
                <div style={{fontSize: 27, lineHeight: 1.28, color: C.ink, marginTop: 4}}>{m.text}</div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Headline and race */}
      <div
        style={{
          position: 'absolute',
          left: 1080,
          top: 190,
          width: 740,
          fontSize: 108,
          fontWeight: 800,
          lineHeight: 1,
          letterSpacing: -3,
          color: C.ink,
          opacity: prog(frame, 0, 20),
          transform: `translateY(${(1 - prog(frame, 0, 20)) * 40}px)`,
        }}
      >
        False claims spread fast.
      </div>
      <div
        style={{
          position: 'absolute',
          left: 1080,
          top: 530,
          width: 700,
          fontSize: 44,
          fontWeight: 500,
          lineHeight: 1.25,
          color: C.inkSoft,
          opacity: prog(frame, 30, 20),
        }}
      >
        The correction rarely catches up.
      </div>

      <div style={{position: 'absolute', left: 1080, top: 680, width: 700, opacity: prog(frame, 135, 15)}}>
        <div style={{fontSize: 30, fontWeight: 600, color: C.ink, marginBottom: 10}}>A false claim</div>
        <div style={{height: 30, borderRadius: 15, background: C.line, overflow: 'hidden'}}>
          <div style={{width: `${falseBar * 100}%`, height: '100%', background: C.terracotta, borderRadius: 15}} />
        </div>
        <div style={{fontSize: 30, fontWeight: 600, color: C.ink, margin: '28px 0 10px'}}>The correction</div>
        <div style={{height: 30, borderRadius: 15, background: C.line, overflow: 'hidden'}}>
          <div style={{width: `${fixBar * 12}%`, height: '100%', background: C.teal, borderRadius: 15}} />
        </div>
      </div>

      {MESSAGES.map((_, i) => (
        <Sfx key={i} name="notify" at={15 + i * 30} volume={0.45} />
      ))}
      <Sfx name="whoosh" at={150} volume={0.5} />
      <Sfx name="buzz" at={225} volume={0.4} />
      <Voiceover scene={2} />
    </AbsoluteFill>
  );
};

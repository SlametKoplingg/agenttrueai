import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {ClockIcon, LinkIcon} from '../components/Icons';
import {Sfx} from '../components/Sfx';
import {Voiceover} from '../components/Voiceover';
import {C, FF_DISPLAY, FF_SERIF, prog} from '../theme';

const Row: React.FC<{
  y: number;
  at: number;
  tint: string;
  title: string;
  sub: string;
  children: React.ReactNode;
}> = ({y, at, tint, title, sub, children}) => {
  const frame = useCurrentFrame();
  const p = prog(frame, at, 18);
  return (
    <div
      style={{
        position: 'absolute',
        left: 720,
        top: y,
        width: 1080,
        height: 290,
        background: C.paper,
        border: `2px solid ${C.line}`,
        borderRadius: 34,
        boxShadow: '0 14px 36px rgba(90,60,30,0.10)',
        padding: 34,
        display: 'grid',
        gridTemplateColumns: '430px 1fr',
        gap: 30,
        opacity: p,
        transform: `translateX(${(1 - p) * 90}px)`,
      }}
    >
      <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div style={{fontSize: 44, fontWeight: 800, letterSpacing: -1, color: C.ink, lineHeight: 1.05}}>{title}</div>
        <div style={{fontSize: 29, color: C.inkSoft, lineHeight: 1.3, marginTop: 14}}>{sub}</div>
      </div>
      <div style={{background: tint, borderRadius: 24, padding: 22, overflow: 'hidden'}}>{children}</div>
    </div>
  );
};

const quoteStyle: React.CSSProperties = {
  fontFamily: FF_SERIF,
  fontStyle: 'italic',
  fontSize: 30,
  lineHeight: 1.3,
  color: C.ink,
};

// Scene 6: 44 beats (22 seconds). Rows land on beats 2, 12 and 22.
export const Scene6WhyItMatters: React.FC = () => {
  const frame = useCurrentFrame();
  const mark = prog(frame, 75, 30);
  const bubble = (at: number) => prog(frame, at, 10, Easing.out(Easing.back(1.6)));

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={2} />

      <div
        style={{
          position: 'absolute',
          left: 120,
          top: 250,
          width: 520,
          fontSize: 82,
          fontWeight: 800,
          lineHeight: 1.02,
          letterSpacing: -2.5,
          color: C.ink,
          opacity: prog(frame, 0, 18),
          transform: `translateY(${(1 - prog(frame, 0, 18)) * 30}px)`,
        }}
      >
        Why you can trust the verdict.
      </div>
      <div
        style={{
          position: 'absolute',
          left: 124,
          top: 640,
          width: 480,
          fontFamily: FF_SERIF,
          fontStyle: 'italic',
          fontSize: 40,
          lineHeight: 1.3,
          color: C.inkSoft,
          opacity: prog(frame, 15, 18),
        }}
      >
        Built so you can check the checker.
      </div>

      {/* Row 1: quoted evidence */}
      <Row y={70} at={30} tint={C.tealSoft} title="Quoted evidence." sub="Every verdict shows the exact words from its sources.">
        <div style={quoteStyle}>
          “Lemon water is low in sugar, but{' '}
          <span
            style={{
              backgroundImage: `linear-gradient(${C.ochre}55, ${C.ochre}55)`,
              backgroundRepeat: 'no-repeat',
              backgroundPosition: '0 92%',
              backgroundSize: `${mark * 100}% 48%`,
            }}
          >
            no study shows it cures diabetes
          </span>
          .”
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 14}}>
          <LinkIcon size={24} color={C.teal} />
          <span style={{fontSize: 23, color: C.teal, textDecoration: 'underline'}}>diabetes.org/food-nutrition</span>
        </div>
      </Row>

      {/* Row 2: original language */}
      <Row y={395} at={180} tint={C.ochreSoft} title="Original language." sub="Quotes are never translated, so nothing gets lost.">
        <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12}}>
          <span style={{background: C.ink, color: C.paper, fontSize: 22, fontWeight: 700, padding: '3px 14px', borderRadius: 10}}>
            Bahasa Indonesia
          </span>
          <span style={{fontSize: 22, color: C.inkSoft}}>Shown as written</span>
        </div>
        <div style={quoteStyle}>“Belum ada bukti ilmiah bahwa air lemon dapat menyembuhkan diabetes.”</div>
        <div style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 12}}>
          <LinkIcon size={24} color={C.teal} />
          <span style={{fontSize: 23, color: C.teal, textDecoration: 'underline'}}>alodokter.com/diabetes</span>
        </div>
      </Row>

      {/* Row 3: anti-spam limits */}
      <Row y={720} at={330} tint={C.terracottaSoft} title="Fair limits." sub="Anti-spam limits stop floods, so everyone gets a turn.">
        <div style={{display: 'flex', justifyContent: 'flex-end', gap: 12}}>
          {[360, 375, 390].map((at) => (
            <div
              key={at}
              style={{
                background: C.teal,
                color: C.paper,
                fontSize: 25,
                padding: '8px 20px',
                borderRadius: '20px 20px 6px 20px',
                opacity: Math.min(1, bubble(at)),
                transform: `scale(${0.7 + 0.3 * bubble(at)})`,
              }}
            >
              Check this
            </div>
          ))}
        </div>
        <div
          style={{
            marginTop: 20,
            width: 440,
            background: C.paper,
            border: `2px solid ${C.line}`,
            borderRadius: '20px 20px 20px 6px',
            padding: '14px 20px',
            display: 'flex',
            gap: 14,
            alignItems: 'center',
            fontSize: 26,
            lineHeight: 1.25,
            color: C.ink,
            opacity: Math.min(1, bubble(420)),
            transform: `translateY(${(1 - bubble(420)) * 24}px)`,
          }}
        >
          <ClockIcon size={38} color={C.terracotta} stroke={2.4} />
          Too many checks right now. Try again in a minute.
        </div>
      </Row>

      <Sfx name="card" at={30} />
      <Sfx name="pop" at={75} volume={0.5} />
      <Sfx name="card" at={180} />
      <Sfx name="card" at={330} />
      <Sfx name="pop" at={360} volume={0.5} />
      <Sfx name="pop" at={375} volume={0.5} />
      <Sfx name="pop" at={390} volume={0.5} />
      <Sfx name="buzz" at={420} volume={0.5} />
      <Voiceover scene={6} />
    </AbsoluteFill>
  );
};

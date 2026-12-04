import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {Captions, CaptionItem} from '../components/Captions';
import {Sfx} from '../components/Sfx';
import {TelegramWindow, Timeline} from '../components/TelegramWindow';
import {Voiceover} from '../components/Voiceover';
import {BITCOIN, LEMON} from '../data';
import {C, FF_DISPLAY, VERDICT, Verdict, prog} from '../theme';

const TL: Timeline = {typeStart: 30, typeEnd: 75, sendAt: 90, thinkAt: 105, cardAt: 195};

const CAPTIONS: CaptionItem[] = [
  {at: 0, step: 1, title: 'A different claim.', sub: 'Not everything online is fake.'},
  {at: 105, step: 2, title: 'Same checks.', sub: 'Sources first, then the evidence score.'},
  {at: 195, step: 3, title: 'This one holds up.', sub: 'The sources agree, so the verdict is TRUE.'},
  {at: 420, title: 'Same format every time.', sub: 'Verdict, score, quotes, links.'},
];

const RECAP: {claim: string; verdict: Verdict; score: string; at: number; active: boolean}[] = [
  {claim: LEMON.claim, verdict: LEMON.verdict, score: LEMON.confidence.toFixed(2), at: 300, active: false},
  {claim: BITCOIN.claim, verdict: BITCOIN.verdict, score: BITCOIN.confidence.toFixed(2), at: 315, active: true},
];

// Scene 4: 48 beats (24 seconds). Layout is mirrored from scene 3: chat on the left, captions on the right.
export const Scene4DemoTwo: React.FC = () => {
  const frame = useCurrentFrame();
  const c = TL.cardAt;

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={3} />

      <div style={{position: 'absolute', left: 80, top: 90}}>
        <TelegramWindow claim={BITCOIN.claim} data={BITCOIN} tl={TL} time="09:44" />
      </div>

      <div style={{position: 'absolute', left: 1360, top: 150}}>
        <Captions items={CAPTIONS} width={440} height={380} />
      </div>

      <div style={{position: 'absolute', left: 1360, top: 600, width: 440, display: 'flex', flexDirection: 'column', gap: 16}}>
        {RECAP.map((r, i) => {
          const p = prog(frame, r.at, 14);
          const v = VERDICT[r.verdict];
          return (
            <div
              key={i}
              style={{
                opacity: p,
                transform: `translateX(${(1 - p) * 40}px)`,
                background: C.paper,
                border: `2px solid ${r.active ? v.fg : C.line}`,
                boxShadow: r.active ? `0 0 0 5px ${v.fg}33` : 'none',
                borderRadius: 20,
                padding: '16px 20px',
              }}
            >
              <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
                <span
                  style={{
                    background: v.fg,
                    color: C.paper,
                    fontSize: 24,
                    fontWeight: 800,
                    letterSpacing: 1.5,
                    padding: '3px 14px',
                    borderRadius: 10,
                  }}
                >
                  {r.verdict}
                </span>
                <span style={{fontSize: 30, fontWeight: 800, color: v.fg}}>{r.score}</span>
              </div>
              <div style={{fontSize: 25, color: C.inkSoft, marginTop: 8, lineHeight: 1.25}}>{r.claim}</div>
            </div>
          );
        })}
      </div>

      <Sfx name="typing" at={TL.typeStart} volume={0.6} />
      <Sfx name="send" at={TL.sendAt} />
      <Sfx name="receive" at={c} />
      <Sfx name="stamp" at={c + 30} />
      <Sfx name="chime" at={c + 30} volume={0.9} />
      <Sfx name="meter" at={c + 45} volume={0.6} />
      <Sfx name="card" at={c + 105} volume={0.7} />
      <Sfx name="card" at={c + 165} volume={0.7} />
      <Voiceover scene={4} />
    </AbsoluteFill>
  );
};

import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {PlaneIcon} from '../components/Icons';
import {Seal} from '../components/Seal';
import {Sfx} from '../components/Sfx';
import {Voiceover} from '../components/Voiceover';
import {usePulse} from '../beats';
import {C, FF_DISPLAY, FF_SERIF, VERDICT, Verdict, prog} from '../theme';

const CHIPS: Verdict[] = ['TRUE', 'FALSE', 'MISLEADING', 'UNVERIFIABLE'];

// Scene 7: 24 beats (12 seconds). Seal stamps on beat 2, bot name lands on beat 3, hackathon line on beat 8.
export const Scene7Closing: React.FC = () => {
  const frame = useCurrentFrame();
  const pulse = usePulse(10);
  const sealP = prog(frame, 30, 14, Easing.out(Easing.back(1.6)));
  const sealScale = (1.8 - 0.8 * sealP) * (1 + 0.02 * pulse);
  const fadeOut = prog(frame, 336, 22, (t) => t);

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={1} />

      <div
        style={{
          position: 'absolute',
          left: 150,
          top: 150,
          fontSize: 185,
          fontWeight: 800,
          letterSpacing: -6,
          lineHeight: 1,
          color: C.ink,
          opacity: prog(frame, 12, 18),
          transform: `translateY(${(1 - prog(frame, 12, 18)) * 60}px)`,
        }}
      >
        agenttrueai
      </div>

      <div
        style={{
          position: 'absolute',
          left: 156,
          top: 470,
          display: 'flex',
          alignItems: 'center',
          gap: 22,
          background: C.teal,
          color: C.paper,
          fontSize: 80,
          fontWeight: 700,
          letterSpacing: -1,
          padding: '14px 40px 14px 30px',
          borderRadius: 28,
          opacity: prog(frame, 45, 16),
          transform: `translateY(${(1 - prog(frame, 45, 16)) * 40}px)`,
        }}
      >
        <PlaneIcon size={72} color={C.paper} stroke={2} />
        @agenttrueai_bot
      </div>
      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 620,
          fontSize: 62,
          fontWeight: 500,
          color: C.ink,
          opacity: prog(frame, 60, 16),
        }}
      >
        on Telegram
      </div>

      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 790,
          fontFamily: FF_SERIF,
          fontStyle: 'italic',
          fontSize: 60,
          color: C.ink,
          opacity: prog(frame, 120, 18),
          transform: `translateY(${(1 - prog(frame, 120, 18)) * 30}px)`,
        }}
      >
        Built for Cortensor Hackathon #5
      </div>
      <div style={{position: 'absolute', left: 164, top: 880, fontSize: 36, color: C.inkSoft, opacity: prog(frame, 135, 18)}}>
        on DoraHacks
      </div>
      <div style={{position: 'absolute', left: 164, top: 960, fontSize: 36, color: C.teal, fontWeight: 500, opacity: prog(frame, 240, 18)}}>
        Check the claim. Trust the evidence.
      </div>

      <div
        style={{
          position: 'absolute',
          left: 1260,
          top: 140,
          opacity: prog(frame, 30, 5),
          transform: `scale(${sealScale}) rotate(${12 - 20 * sealP}deg)`,
        }}
      >
        <Seal size={480} draw={prog(frame, 38, 20)} />
      </div>

      <div style={{position: 'absolute', left: 1210, top: 700, width: 600, display: 'flex', flexWrap: 'wrap', gap: 16}}>
        {CHIPS.map((v, i) => {
          const p = prog(frame, 90 + i * 8, 12, Easing.out(Easing.back(1.8)));
          return (
            <span
              key={v}
              style={{
                background: VERDICT[v].fg,
                color: C.paper,
                fontSize: 38,
                fontWeight: 800,
                letterSpacing: 2,
                padding: '8px 26px',
                borderRadius: 16,
                opacity: Math.min(1, p),
                transform: `scale(${0.6 + 0.4 * p})`,
              }}
            >
              {v}
            </span>
          );
        })}
      </div>

      <AbsoluteFill style={{background: C.cream, opacity: fadeOut}} />

      <Sfx name="stamp" at={30} />
      <Sfx name="chime" at={45} />
      <Sfx name="pop" at={90} volume={0.5} />
      <Sfx name="pop" at={98} volume={0.5} />
      <Sfx name="pop" at={106} volume={0.5} />
      <Sfx name="pop" at={114} volume={0.5} />
      <Voiceover scene={7} />
    </AbsoluteFill>
  );
};

import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {Seal} from '../components/Seal';
import {Sfx} from '../components/Sfx';
import {Voiceover} from '../components/Voiceover';
import {usePulse} from '../beats';
import {C, FF_DISPLAY, FF_SERIF, prog} from '../theme';

const LETTERS = 'agenttrueai'.split('');

// Scene 1: 16 beats (8 seconds). Seal stamps on beat 4, tagline lines land on beats 6 and 8.
export const Scene1Opening: React.FC = () => {
  const frame = useCurrentFrame();
  const pulse = usePulse(10);

  const sealOpacity = prog(frame, 60, 5);
  const sealP = prog(frame, 60, 14, Easing.out(Easing.back(1.6)));
  const sealScale = (1.8 - 0.8 * sealP) * (1 + 0.02 * pulse);
  const sealRotate = 12 - 20 * sealP;
  const underline = prog(frame, 66, 24);

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={0} />

      <div style={{position: 'absolute', left: 150, top: 290, display: 'flex'}}>
        {LETTERS.map((ch, i) => {
          const p = prog(frame, 15 + i * 3, 18);
          return (
            <span
              key={i}
              style={{
                display: 'inline-block',
                fontSize: 175,
                fontWeight: 800,
                letterSpacing: -5,
                lineHeight: 1,
                color: C.ink,
                opacity: p,
                transform: `translateY(${(1 - p) * 80}px)`,
              }}
            >
              {ch}
            </span>
          );
        })}
      </div>

      <svg style={{position: 'absolute', left: 156, top: 568}} width={1010} height={30} viewBox="0 0 1010 30">
        <path
          d="M4 18 C 180 4, 360 26, 540 12 S 860 22, 1004 8"
          fill="none"
          stroke={C.terracotta}
          strokeWidth={12}
          strokeLinecap="round"
          pathLength={1}
          strokeDasharray={1}
          strokeDashoffset={1 - underline}
        />
      </svg>

      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 650,
          fontSize: 66,
          fontWeight: 500,
          color: C.ink,
          opacity: prog(frame, 90, 16),
          transform: `translateY(${(1 - prog(frame, 90, 16)) * 30}px)`,
        }}
      >
        Check the claim.
      </div>
      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 740,
          fontSize: 66,
          fontWeight: 500,
          color: C.teal,
          opacity: prog(frame, 120, 16),
          transform: `translateY(${(1 - prog(frame, 120, 16)) * 30}px)`,
        }}
      >
        Trust the evidence.
      </div>

      <div
        style={{
          position: 'absolute',
          left: 160,
          top: 900,
          fontFamily: FF_SERIF,
          fontStyle: 'italic',
          fontSize: 36,
          color: C.inkSoft,
          opacity: prog(frame, 180, 20),
        }}
      >
        A fact-checking bot for Telegram
      </div>

      <div
        style={{
          position: 'absolute',
          left: 1180,
          top: 250,
          opacity: sealOpacity,
          transform: `scale(${sealScale}) rotate(${sealRotate}deg)`,
        }}
      >
        <Seal size={520} draw={prog(frame, 68, 20)} />
      </div>

      <Sfx name="whoosh" at={6} volume={0.6} />
      <Sfx name="stamp" at={60} />
      <Sfx name="chime" at={120} volume={0.8} />
      <Voiceover scene={1} />
    </AbsoluteFill>
  );
};

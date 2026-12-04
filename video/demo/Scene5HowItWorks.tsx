import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {CheckIcon, PlaneIcon, ScaleIcon, SearchIcon} from '../components/Icons';
import {Sfx} from '../components/Sfx';
import {Voiceover} from '../components/Voiceover';
import {C, FF_DISPLAY, FF_SERIF, prog} from '../theme';

type Agent = {
  name: string;
  line: string;
  result: string;
  color: string;
  soft: string;
  Icon: React.FC<{size?: number; color?: string; stroke?: number}>;
  at: number;
};

const AGENTS: Agent[] = [
  {name: 'Searcher', line: 'Gathers sources from the web.', result: '6 sources gathered', color: C.teal, soft: C.tealSoft, Icon: SearchIcon, at: 30},
  {name: 'Judge', line: 'Scores how strong the evidence is.', result: 'Evidence score 0.72', color: C.ochre, soft: C.ochreSoft, Icon: ScaleIcon, at: 120},
  {name: 'Publisher', line: 'Sends the verdict card to Telegram.', result: 'Verdict card sent', color: C.terracotta, soft: C.terracottaSoft, Icon: PlaneIcon, at: 210},
];

const CARD_W = 500;
const GAP = 100;
const X0 = 110;
const TOP = 340;

// Scene 5: 48 beats (24 seconds). Cards land on beats 2, 8 and 14. From beat 20 the cards light up in turn, one per 4 beats.
export const Scene5HowItWorks: React.FC = () => {
  const frame = useCurrentFrame();
  const active = frame >= 300 ? Math.floor((frame - 300) / 60) % 3 : -1;

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={0} />

      <div
        style={{
          position: 'absolute',
          left: X0,
          top: 80,
          fontSize: 96,
          fontWeight: 800,
          letterSpacing: -3,
          color: C.ink,
          opacity: prog(frame, 0, 18),
          transform: `translateY(${(1 - prog(frame, 0, 18)) * 30}px)`,
        }}
      >
        Three agents, one verdict.
      </div>
      <div style={{position: 'absolute', left: X0 + 4, top: 205, fontSize: 42, color: C.inkSoft, opacity: prog(frame, 15, 18)}}>
        A claim goes in. A verdict card comes out.
      </div>

      {AGENTS.map((a, i) => {
        const p = prog(frame, a.at, 18);
        const chip = prog(frame, a.at + 45, 14);
        const isActive = active === i;
        const wobble = isActive ? Math.sin(((frame - 300) % 60) / 60 * Math.PI * 2) : 0;
        const x = X0 + i * (CARD_W + GAP);
        return (
          <React.Fragment key={a.name}>
            <div
              style={{
                position: 'absolute',
                left: x,
                top: TOP,
                width: CARD_W,
                height: 520,
                background: C.paper,
                border: `2px solid ${isActive ? a.color : C.line}`,
                boxShadow: isActive ? `0 0 0 8px ${a.color}33` : '0 14px 36px rgba(90,60,30,0.10)',
                borderRadius: 34,
                overflow: 'hidden',
                opacity: p,
                transform: `translateY(${(1 - p) * 70}px) scale(${isActive ? 1.03 : 1})`,
              }}
            >
              <div style={{height: 18, background: a.color}} />
              <div style={{padding: '36px 40px'}}>
                <div
                  style={{
                    width: 120,
                    height: 120,
                    borderRadius: 60,
                    background: a.soft,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transform: `rotate(${wobble * 8}deg) scale(${1 + 0.06 * Math.abs(wobble)})`,
                  }}
                >
                  <a.Icon size={64} color={a.color} stroke={2.2} />
                </div>
                <div style={{fontSize: 62, fontWeight: 800, letterSpacing: -1.5, color: C.ink, marginTop: 30}}>{a.name}</div>
                <div style={{fontSize: 34, lineHeight: 1.3, color: C.inkSoft, marginTop: 12}}>{a.line}</div>
              </div>
              <div
                style={{
                  position: 'absolute',
                  left: 40,
                  right: 40,
                  bottom: 40,
                  background: a.soft,
                  borderRadius: 16,
                  padding: '14px 20px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 12,
                  fontSize: 30,
                  fontWeight: 600,
                  color: C.ink,
                  opacity: chip,
                  transform: `translateY(${(1 - chip) * 16}px)`,
                }}
              >
                <CheckIcon size={30} color={a.color} stroke={3} />
                {a.result}
              </div>
            </div>

            {i < AGENTS.length - 1 && (
              <svg
                style={{position: 'absolute', left: x + CARD_W, top: TOP + 245}}
                width={GAP}
                height={40}
                viewBox="0 0 100 40"
              >
                <path
                  d="M12 20 H84 M70 8 L86 20 L70 32"
                  fill="none"
                  stroke={C.ink}
                  strokeWidth={4}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  pathLength={1}
                  strokeDasharray={1}
                  strokeDashoffset={1 - prog(frame, AGENTS[i + 1].at - 20, 24)}
                />
              </svg>
            )}
          </React.Fragment>
        );
      })}

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 940,
          textAlign: 'center',
          fontFamily: FF_SERIF,
          fontStyle: 'italic',
          fontSize: 40,
          color: C.inkSoft,
          opacity: prog(frame, 480, 20),
        }}
      >
        Each agent does one job, so every step can be checked.
      </div>

      {AGENTS.map((a) => (
        <Sfx key={a.name} name="card" at={a.at} />
      ))}
      {AGENTS.map((a) => (
        <Sfx key={`${a.name}-r`} name="pop" at={a.at + 45} volume={0.6} />
      ))}
      <Sfx name="chime" at={300} volume={0.5} />
      <Voiceover scene={5} />
    </AbsoluteFill>
  );
};

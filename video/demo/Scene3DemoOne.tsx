import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Background} from '../components/Background';
import {Captions, CaptionItem} from '../components/Captions';
import {Sfx} from '../components/Sfx';
import {TelegramWindow, Timeline} from '../components/TelegramWindow';
import {VerdictLegend} from '../components/VerdictLegend';
import {Voiceover} from '../components/Voiceover';
import {LEMON} from '../data';
import {FF_DISPLAY} from '../theme';

const TL: Timeline = {typeStart: 45, typeEnd: 105, sendAt: 120, thinkAt: 150, cardAt: 285};

const CAPTIONS: CaptionItem[] = [
  {at: 0, step: 1, title: 'Send a claim.', sub: 'Type it like any other message.'},
  {at: 150, step: 2, title: 'The bot checks it.', sub: 'It reads sources and weighs the evidence.'},
  {at: 285, step: 3, title: 'Get a verdict.', sub: 'Every result is one of four labels.'},
  {at: 480, title: 'Proof comes with it.', sub: 'A confidence score, quotes from the sources, and links you can open.'},
];

// Scene 3: 52 beats (26 seconds). Card lands on beat 19, stamp on beat 21, quotes on beats 26 and 30.
export const Scene3DemoOne: React.FC = () => {
  const frame = useCurrentFrame();
  const highlight =
    frame >= 480 && frame < 570 ? 'confidence' : frame >= 570 && frame < 690 ? 'quotes' : null;
  const c = TL.cardAt;

  return (
    <AbsoluteFill style={{fontFamily: FF_DISPLAY}}>
      <Background variant={2} />

      <div style={{position: 'absolute', left: 120, top: 150}}>
        <Captions items={CAPTIONS} width={470} height={380} />
      </div>
      <div style={{position: 'absolute', left: 120, top: 570}}>
        <VerdictLegend at={300} active="MISLEADING" activeFrom={c + 30} width={470} />
      </div>

      <div style={{position: 'absolute', left: 640, top: 90}}>
        <TelegramWindow claim={LEMON.claim} data={LEMON} tl={TL} highlight={highlight} />
      </div>

      <Sfx name="typing" at={TL.typeStart} volume={0.6} />
      <Sfx name="send" at={TL.sendAt} />
      <Sfx name="receive" at={c} />
      <Sfx name="stamp" at={c + 30} />
      <Sfx name="meter" at={c + 45} volume={0.6} />
      <Sfx name="card" at={c + 105} volume={0.7} />
      <Sfx name="card" at={c + 165} volume={0.7} />
      <Voiceover scene={3} />
    </AbsoluteFill>
  );
};

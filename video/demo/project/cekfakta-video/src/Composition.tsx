import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, staticFile} from 'remotion';
import {C} from './theme';
import {MIX, NARRATION} from './narration';
import {SCENE_FRAMES, SCENE_STARTS, SceneStartContext, TOTAL_FRAMES} from './beats';
import {BeatTransitions} from './components/BeatTransitions';
import {Scene1Opening} from './scenes/Scene1Opening';
import {Scene2Problem} from './scenes/Scene2Problem';
import {Scene3DemoOne} from './scenes/Scene3DemoOne';
import {Scene4DemoTwo} from './scenes/Scene4DemoTwo';
import {Scene5HowItWorks} from './scenes/Scene5HowItWorks';
import {Scene6WhyItMatters} from './scenes/Scene6WhyItMatters';
import {Scene7Closing} from './scenes/Scene7Closing';

const SCENES: React.FC[] = [
  Scene1Opening,
  Scene2Problem,
  Scene3DemoOne,
  Scene4DemoTwo,
  Scene5HowItWorks,
  Scene6WhyItMatters,
  Scene7Closing,
];

/** Music level: MIX.duck while any scene voiceover plays, 1 otherwise (8-frame ramps). */
const duckFactor = (f: number): number => {
  let factor = 1;
  for (let i = 0; i < NARRATION.length; i++) {
    const slot = NARRATION[i];
    if (!slot.enabled) continue;
    const start = SCENE_STARTS[i] + slot.delayFrames;
    const end = start + slot.frames;
    const ramp = 8;
    const d = interpolate(f, [start - ramp, start, end, end + ramp], [1, MIX.duck, MIX.duck, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    factor = Math.min(factor, d);
  }
  return factor;
};

export const AgentTrueai: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: C.cream}}>
      {/* Local fonts (public/fonts/) — see src/theme.ts for why not google-fonts */}
      <style>{`
        @font-face { font-family: 'Bricolage Grotesque'; src: url(${staticFile('fonts/BricolageGrotesque.woff2')}) format('woff2'); font-weight: 100 900; font-style: normal; font-display: swap; }
        @font-face { font-family: 'Newsreader'; src: url(${staticFile('fonts/Newsreader.woff2')}) format('woff2'); font-weight: 100 900; font-style: normal; font-display: swap; }
        @font-face { font-family: 'Newsreader'; src: url(${staticFile('fonts/Newsreader-Italic.woff2')}) format('woff2'); font-weight: 100 900; font-style: italic; font-display: swap; }
      `}</style>
      {/* Music: created by `npm run audio`, or replace with your own track */}
      <Audio
        src={staticFile('audio/music.wav')}
        volume={(f) =>
          MIX.music *
          duckFactor(f) *
          interpolate(f, [0, 30, TOTAL_FRAMES - 90, TOTAL_FRAMES - 1], [0, 1, 1, 0], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          })
        }
      />

      {SCENES.map((Scene, i) => (
        <Sequence key={i} from={SCENE_STARTS[i]} durationInFrames={SCENE_FRAMES[i]}>
          <SceneStartContext.Provider value={SCENE_STARTS[i]}>
            <Scene />
          </SceneStartContext.Provider>
        </Sequence>
      ))}

      {/* Wipes centred on beats, drawn above every scene */}
      <BeatTransitions boundaries={SCENE_STARTS.slice(1)} />
    </AbsoluteFill>
  );
};

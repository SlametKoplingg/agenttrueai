import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, staticFile} from 'remotion';
import {C} from './theme';
import {MIX} from './narration';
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

export const CekFakta: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: C.cream}}>
      {/* Music: created by `npm run audio`, or replace with your own track */}
      <Audio
        src={staticFile('audio/music.wav')}
        volume={(f) =>
          MIX.music *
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

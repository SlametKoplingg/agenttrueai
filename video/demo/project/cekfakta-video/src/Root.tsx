import React from 'react';
import {Composition} from 'remotion';
import {AgentTrueai} from './Composition';
import {FPS, TOTAL_FRAMES} from './beats';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="AgentTrueaiDemo"
      component={AgentTrueai}
      durationInFrames={TOTAL_FRAMES}
      fps={FPS}
      width={1920}
      height={1080}
    />
  );
};

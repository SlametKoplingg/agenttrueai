import React from 'react';
import {Composition} from 'remotion';
import {CekFakta} from './Composition';
import {FPS, TOTAL_FRAMES} from './beats';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CekFaktaDemo"
      component={CekFakta}
      durationInFrames={TOTAL_FRAMES}
      fps={FPS}
      width={1920}
      height={1080}
    />
  );
};

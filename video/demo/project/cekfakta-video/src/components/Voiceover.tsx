import React from 'react';
import {Audio, Sequence, staticFile} from 'remotion';
import {MIX, NARRATION} from '../narration';

/** Voiceover slot for one scene. Does nothing until `enabled: true` in src/narration.ts. */
export const Voiceover: React.FC<{scene: number}> = ({scene}) => {
  const slot = NARRATION.find((n) => n.scene === scene);
  if (!slot || !slot.enabled) return null;
  return (
    <Sequence from={slot.delayFrames} layout="none">
      <Audio src={staticFile(slot.file)} volume={MIX.voiceover} />
    </Sequence>
  );
};

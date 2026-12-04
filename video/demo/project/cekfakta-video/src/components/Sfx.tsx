import React from 'react';
import {Audio, Sequence, staticFile} from 'remotion';
import {MIX} from '../narration';

export type SfxName =
  | 'typing'
  | 'send'
  | 'receive'
  | 'pop'
  | 'notify'
  | 'whoosh'
  | 'stamp'
  | 'meter'
  | 'chime'
  | 'buzz'
  | 'card';

/** Plays public/sfx/<name>.wav at frame `at` (relative to the scene it sits in). */
export const Sfx: React.FC<{name: SfxName; at: number; volume?: number}> = ({
  name,
  at,
  volume = 1,
}) => (
  <Sequence from={Math.max(0, at)} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={MIX.sfx * volume} />
  </Sequence>
);

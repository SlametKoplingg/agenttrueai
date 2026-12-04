import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {Seal} from './Seal';
import {Sfx} from './Sfx';

const COLORS = [C.terracotta, C.teal, C.ochre, C.terracotta, C.teal, C.ink];

/**
 * Two panels sweep across and are fully covering the screen exactly on the beat `b`,
 * which is when the next scene starts. A whoosh builds into the hit.
 */
export const BeatTransitions: React.FC<{boundaries: number[]}> = ({boundaries}) => {
  const frame = useCurrentFrame();
  const ease = Easing.inOut(Easing.cubic);

  return (
    <>
      {boundaries.map((b, i) => {
        const x1 = interpolate(frame, [b - 9, b, b + 6], [100, 0, -100], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: ease,
        });
        const x2 = interpolate(frame, [b - 6, b, b + 9], [100, 0, -100], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: ease,
        });
        const visible = frame >= b - 9 && frame <= b + 9;
        return (
          <React.Fragment key={i}>
            <Sfx name="whoosh" at={b - 9} volume={0.7} />
            {visible && (
              <>
                <AbsoluteFill style={{backgroundColor: COLORS[i % COLORS.length], transform: `translateX(${x1}%)`}} />
                <AbsoluteFill
                  style={{
                    backgroundColor: C.paperDeep,
                    transform: `translateX(${x2}%)`,
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  <Seal size={220} draw={1} color={COLORS[i % COLORS.length]} />
                </AbsoluteFill>
              </>
            )}
          </React.Fragment>
        );
      })}
    </>
  );
};

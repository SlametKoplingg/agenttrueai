import React from 'react';
import {C} from '../theme';

/** Round "checked" seal. `draw` goes 0 to 1 and draws the check mark. */
export const Seal: React.FC<{size: number; draw?: number; color?: string}> = ({
  size,
  draw = 1,
  color = C.terracotta,
}) => (
  <svg width={size} height={size} viewBox="0 0 200 200">
    <circle cx="100" cy="100" r="94" fill={C.paper} stroke={color} strokeWidth="5" />
    <circle
      cx="100"
      cy="100"
      r="82"
      fill="none"
      stroke={color}
      strokeWidth="2.5"
      strokeDasharray="2 8"
      strokeLinecap="round"
    />
    <circle cx="100" cy="100" r="64" fill="none" stroke={color} strokeWidth="3" />
    <path
      d="M64 102 L90 128 L140 74"
      fill="none"
      stroke={color}
      strokeWidth="16"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeDasharray={120}
      strokeDashoffset={120 * (1 - draw)}
    />
  </svg>
);

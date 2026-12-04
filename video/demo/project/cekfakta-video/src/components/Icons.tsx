import React from 'react';
import {C} from '../theme';

type IconProps = {size?: number; color?: string; stroke?: number};

const Svg: React.FC<IconProps & {children: React.ReactNode}> = ({
  size = 32,
  color = C.ink,
  stroke = 2,
  children,
}) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke={color}
    strokeWidth={stroke}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {children}
  </svg>
);

export const CheckIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <path d="M4.5 12.5l5 5L19.5 7" />
  </Svg>
);

export const SearchIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <circle cx="10.5" cy="10.5" r="6" />
    <path d="M15 15l6 6" />
  </Svg>
);

export const ScaleIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <path d="M12 4v16M7 20h10M4 7h16" />
    <path d="M4 7l-3 7h6z" />
    <path d="M20 7l-3 7h6z" />
  </Svg>
);

export const PlaneIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <path d="M21.5 3L2.5 10.5l6.2 2.4L11 20l3.1-4.4L19 19z" />
    <path d="M8.7 12.9L21.5 3" />
  </Svg>
);

export const LinkIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1" />
    <path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" />
  </Svg>
);

export const ClockIcon: React.FC<IconProps> = (p) => (
  <Svg {...p}>
    <circle cx="12" cy="12" r="9" />
    <path d="M12 7v5l3 2" />
  </Svg>
);

import {Verdict} from './theme';

export type Quote = {text: string; source: string};
export type CardData = {claim: string; verdict: Verdict; confidence: number; quotes: Quote[]};

// Demo content. Quotes are written for the video; swap in real bot output before you publish.
export const LEMON: CardData = {
  claim: 'Drinking lemon water cures diabetes',
  verdict: 'MISLEADING',
  confidence: 0.72,
  quotes: [
    {
      text: 'Lemon water is low in sugar, but no study shows it cures diabetes.',
      source: 'diabetes.org/food-nutrition',
    },
    {
      text: 'Weight loss can put type 2 diabetes into remission. A single drink cannot.',
      source: 'mayoclinic.org/diabetes',
    },
  ],
};

export const BITCOIN: CardData = {
  claim: 'Bitcoin has a hard cap of 21 million coins',
  verdict: 'TRUE',
  confidence: 0.96,
  quotes: [
    {
      text: 'The Bitcoin protocol limits the total supply to 21 million coins.',
      source: 'bitcoin.org/en/faq',
    },
    {
      text: 'New coins come from block rewards, which halve about every four years until the cap.',
      source: 'investopedia.com/bitcoin',
    },
  ],
};

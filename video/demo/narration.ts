/**
 * NARRATION SCRIPT + VOICEOVER SLOTS
 * One short line per scene. To add your voiceover:
 *   1. Record each line and save it as public/voiceover/scene-1.mp3 ... scene-7.mp3
 *   2. Set `enabled: true` for that scene below.
 * `delayFrames` is how long after the scene starts the voice begins (15 = one beat).
 */
export const NARRATION = [
  {
    scene: 1,
    line: 'Meet CekFakta. Check the claim. Trust the evidence.',
    file: 'voiceover/scene-1.mp3',
    delayFrames: 45,
    enabled: false,
  },
  {
    scene: 2,
    line: 'False claims travel fast, and the correction rarely catches up.',
    file: 'voiceover/scene-2.mp3',
    delayFrames: 15,
    enabled: false,
  },
  {
    scene: 3,
    line: 'Send any claim to the bot. It reads the sources and replies with a verdict, a confidence score, quotes, and links.',
    file: 'voiceover/scene-3.mp3',
    delayFrames: 30,
    enabled: false,
  },
  {
    scene: 4,
    line: 'Now a crypto claim. This time the evidence agrees, so the verdict is true.',
    file: 'voiceover/scene-4.mp3',
    delayFrames: 30,
    enabled: false,
  },
  {
    scene: 5,
    line: 'Three agents share the work. The Searcher gathers sources, the Judge scores the evidence, and the Publisher sends the verdict card.',
    file: 'voiceover/scene-5.mp3',
    delayFrames: 30,
    enabled: false,
  },
  {
    scene: 6,
    line: 'Every verdict is backed by quoted evidence, the quotes stay in their original language, and anti-spam limits keep it fair for everyone.',
    file: 'voiceover/scene-6.mp3',
    delayFrames: 30,
    enabled: false,
  },
  {
    scene: 7,
    line: 'CekFakta, on Telegram at agent true A I bot. Built for Cortensor Hackathon number five.',
    file: 'voiceover/scene-7.mp3',
    delayFrames: 30,
    enabled: false,
  },
] as const;

/** Audio mix, from 0 to 1. */
export const MIX = {
  music: 0.5,
  sfx: 0.8,
  voiceover: 1,
};

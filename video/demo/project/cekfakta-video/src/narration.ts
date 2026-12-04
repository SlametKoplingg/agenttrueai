/**
 * NARRATION SCRIPT + VOICEOVER SLOTS
 * One short line per scene. Voiceover files live in public/voiceover/scene-N.mp3
 * (Aria, avocado_v2:MAI_01). `frames` is the measured voice duration in frames
 * (30fps) — used by the music ducking in src/Composition.tsx.
 * `delayFrames` is how long after the scene starts the voice begins (15 = one beat).
 */
export const NARRATION = [
  {
    scene: 1,
    line: 'Meet agent true A I. Check the claim. Trust the evidence.',
    file: 'voiceover/scene-1.mp3',
    delayFrames: 45,
    frames: 137,
    enabled: true,
  },
  {
    scene: 2,
    line: 'False claims travel fast, and the correction rarely catches up.',
    file: 'voiceover/scene-2.mp3',
    delayFrames: 15,
    frames: 137,
    enabled: true,
  },
  {
    scene: 3,
    line: 'Send any claim to the bot. It reads the sources and replies with a verdict, a confidence score, quotes, and links.',
    file: 'voiceover/scene-3.mp3',
    delayFrames: 30,
    frames: 230,
    enabled: true,
  },
  {
    scene: 4,
    line: 'Now a crypto claim. This time the evidence agrees, so the verdict is true.',
    file: 'voiceover/scene-4.mp3',
    delayFrames: 30,
    frames: 158,
    enabled: true,
  },
  {
    scene: 5,
    line: 'Three agents share the work. The Searcher gathers sources, the Judge scores the evidence, and the Publisher sends the verdict card.',
    file: 'voiceover/scene-5.mp3',
    delayFrames: 30,
    frames: 250,
    enabled: true,
  },
  {
    scene: 6,
    line: 'Every verdict is backed by quoted evidence, the quotes stay in their original language, and anti-spam limits keep it fair for everyone.',
    file: 'voiceover/scene-6.mp3',
    delayFrames: 30,
    frames: 260,
    enabled: true,
  },
  {
    scene: 7,
    line: 'agent true A I, on Telegram at agent true A I bot. Built for Cortensor Hackathon number five.',
    file: 'voiceover/scene-7.mp3',
    delayFrames: 30,
    frames: 228,
    enabled: true,
  },
] as const;

/** Audio mix, from 0 to 1. `duck` is the music level while a voiceover plays. */
export const MIX = {
  music: 0.5,
  sfx: 0.8,
  voiceover: 1,
  duck: 0.22,
};

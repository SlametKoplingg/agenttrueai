# agenttrueai demo video (Remotion)

Telegram bot: @agenttrueai_bot. Built for Cortensor Hackathon #5.
1920x1080, 30fps, 3840 frames (2:08), 7 scenes.

## Run it
    npm install
    npm run audio     # makes public/audio/music.wav and public/sfx/*.wav
    npm run dev       # Remotion Studio preview
    npm run render    # writes out/agenttrueai-demo.mp4

## Beat sync
`src/beats.ts` holds the BEATS array (frame of every bass hit, 120 BPM = every 15 frames).
Scene lengths are counted in beats, so every cut and every wipe lands on a bass note.
Using your own track? Replace BEATS with your detected hit frames (at least 257 entries).

## Voiceover
Narration lines live in `src/narration.ts`. Save recordings as
`public/voiceover/scene-1.mp3` ... `scene-7.mp3`, then set `enabled: true` for each.

## Demo content
The quotes and links in `src/data.ts` are written for the video. Replace them with real
bot output before you publish.

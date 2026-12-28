# Remotion CLI and Headless Rendering Reference

## CLI Syntax & Execution

Remotion CLI binary resolution via `npx` requires specifying the package name:
```bash
# Correct:
npx -p @remotion/cli remotion <subcommand>

# Avoid (fails with 'could not determine executable to run'):
npx remotion <subcommand>
npx --yes remotion <subcommand>
```

## Essential Commands

### 1. Ensure Browser Engine
Chrome Headless Shell is required for server/WSL environments without a full desktop browser:
```bash
npx -p @remotion/cli remotion browser ensure
```
The binary installs to `~/.remotion/chrome-headless-shell/linux64/...`.

### 2. Render Single Still Frame
Use to visually proof composition before starting full video render:
```bash
npx -p @remotion/cli remotion still <entry-point> <composition-id> <output-file> --frame=<frame-number>

# Example:
npx -p @remotion/cli remotion still src/index.ts KhatmineTeaser out/frame-350.png --frame=350
```

### 3. Render Full Video
```bash
npx -p @remotion/cli remotion render <entry-point> <composition-id> <output-file> [options]

# Example with 8x concurrency:
npx -p @remotion/cli remotion render src/index.ts KhatmineTeaser out/teaser.mp4 --concurrency=8
```

### 4. Concurrency Optimization
- Check available CPU cores on host: `nproc`.
- Set `--concurrency` between `nproc / 2` and `nproc` depending on RAM.
- 8x concurrency on 16-20 core systems yields ~15-20 frames per second render speed for 1080x1920 compositions.

## Audio Integration (FFmpeg Muxing)

If adding a voiceover or background audio track post-render:
```bash
ffmpeg -y -i out/teaser.mp4 -i audio/bgm.mp3 \
  -c:v copy -c:a aac -b:a 192k \
  -shortest out/teaser-with-audio.mp4
```
Ensure audio volume is balanced: `-filter_complex "[1:a]volume=0.35[a]"` to keep background music subtle under dialogue.

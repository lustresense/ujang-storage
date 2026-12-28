import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export const TeaserTemplate: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Background slow ambient zoom
  const bgScale = interpolate(frame, [0, 450], [1, 1.08]);

  // Scene 1: 0 - 100 frames (0s - 3.3s) - Hook
  const s1Opacity = interpolate(
    frame,
    [0, 20, 80, 100],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const s1Y = interpolate(frame, [0, 90], [20, -10], { extrapolateRight: "clamp" });

  // Scene 2: 100 - 200 frames (3.3s - 6.6s) - Contrast / Philosophy
  const s2Opacity = interpolate(
    frame,
    [100, 120, 180, 200],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const s2Y = interpolate(frame, [100, 190], [25, -10], { extrapolateRight: "clamp" });

  // Scene 3: 200 - 300 frames (6.6s - 10s) - Promise / Solution
  const s3Opacity = interpolate(
    frame,
    [200, 220, 280, 300],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const s3Y = interpolate(frame, [200, 290], [25, -10], { extrapolateRight: "clamp" });

  // Scene 4: 300 - 450 frames (10s - 15s) - Brand & Domain Climax Reveal
  const s4Opacity = interpolate(
    frame,
    [300, 330, 435, 450],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const s4Scale = spring({
    frame: Math.max(0, frame - 300),
    fps,
    config: { damping: 14, stiffness: 80 },
  });

  // Deterministic floating particles
  const particles = Array.from({ length: 30 }, (_, i) => {
    const x = (i * 97) % 100;
    const yInitial = (i * 137) % 100;
    const speed = 0.04 + (i % 5) * 0.02;
    const y = (yInitial - frame * speed + 100) % 100;
    const size = 2 + (i % 4) * 2;
    const opacity = 0.2 + (Math.sin(frame * 0.05 + i) + 1) * 0.35;
    return (
      <div
        key={i}
        style={{
          position: "absolute",
          left: `${x}%`,
          top: `${y}%`,
          width: size,
          height: size,
          borderRadius: "50%",
          backgroundColor: i % 2 === 0 ? "#D8B26E" : "#B5D58A",
          opacity,
          boxShadow: `0 0 ${size * 2}px ${i % 2 === 0 ? "#D8B26E" : "#B5D58A"}`,
        }}
      />
    );
  });

  return (
    <div
      style={{
        width: 1080,
        height: 1920,
        position: "relative",
        overflow: "hidden",
        backgroundColor: "#0B140F",
        fontFamily: "'Inter', sans-serif",
        color: "#F1F3DC",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
      }}
    >
      {/* Background Gradient */}
      <div
        style={{
          position: "absolute",
          inset: -100,
          background: "radial-gradient(circle at 50% 40%, rgba(30, 60, 38, 0.75) 0%, rgba(11, 20, 15, 0.98) 75%)",
          transform: `scale(${bgScale})`,
        }}
      />

      {/* Floating Particles */}
      <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>{particles}</div>

      {/* Scene 1 */}
      <div
        style={{
          position: "absolute",
          opacity: s1Opacity,
          transform: `translateY(${s1Y}px)`,
          textAlign: "center",
          padding: "0 80px",
          display: s1Opacity > 0 ? "flex" : "none",
          flexDirection: "column",
          alignItems: "center",
          gap: 24,
        }}
      >
        <span style={{ fontSize: 24, letterSpacing: "0.25em", color: "#D8B26E", textTransform: "uppercase" }}>
          Opening Question
        </span>
        <h1 style={{ fontSize: 64, lineHeight: 1.3, fontWeight: 500, margin: 0 }}>
          Hook the audience with deep resonance.
        </h1>
      </div>

      {/* Scene 4: Climax */}
      <div
        style={{
          position: "absolute",
          opacity: s4Opacity,
          transform: `scale(${s4Scale})`,
          textAlign: "center",
          display: s4Opacity > 0 ? "flex" : "none",
          flexDirection: "column",
          alignItems: "center",
          gap: 28,
        }}
      >
        <h1 style={{ fontSize: 72, fontWeight: 700, letterSpacing: "0.2em", margin: 0, textTransform: "uppercase" }}>
          Brand Name
        </h1>
        <span style={{ fontSize: 26, letterSpacing: "0.1em", color: "#B5D58A" }}>
          Tagline or Purpose Statement
        </span>
      </div>
    </div>
  );
};

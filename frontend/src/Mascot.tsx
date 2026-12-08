// The tutor's persona. Shows a local sticker from public/stickers/<mood>.png.
// The sticker art is not ours (see README). If the files are removed, this
// falls back to "Bouncy", a doodle ball drawn in code.

import { useState } from "react";

export type Mood = "hello" | "happy" | "think" | "confused" | "shrug" | "stop" | "cheer" | "oops";

const EYES = (
  <>
    <circle cx="41" cy="41" r="3" className="ink" />
    <circle cx="59" cy="41" r="3" className="ink" />
  </>
);
const CLOSED_EYES = <path d="M36 42 Q41 35 46 42 M54 42 Q59 35 64 42" />;

// Each mood is a face plus two arms
const POSES: Record<Mood, React.ReactNode> = {
  hello: (
    <>
      {EYES}
      <path d="M40 50 Q50 63 60 50 Z" className="mouth" />
      <path d="M23 50 Q12 55 14 68 M77 44 Q92 38 88 20 M88 20 L82 15 M88 20 L90 12 M88 20 L95 17" />
    </>
  ),
  happy: (
    <>
      {CLOSED_EYES}
      <path d="M39 51 Q50 61 61 51" />
      <path d="M23 50 Q10 54 16 66 M77 50 Q90 54 84 66" />
    </>
  ),
  think: (
    <>
      <circle cx="43" cy="37" r="3" className="ink" />
      <circle cx="61" cy="37" r="3" className="ink" />
      <path d="M43 55 L55 53" />
      <path d="M23 50 Q12 58 18 68 M77 54 Q80 70 58 62" />
      <text x="82" y="24">?</text>
    </>
  ),
  confused: (
    <>
      {EYES}
      <path d="M35 33 L46 35 M54 31 L65 26" />
      <path d="M40 56 Q45 50 50 55 T60 54" />
      <path d="M23 50 Q12 58 18 68 M77 46 Q96 32 72 20" />
      <text x="2" y="22">??</text>
    </>
  ),
  shrug: (
    <>
      {EYES}
      <path d="M42 55 Q50 51 58 55" />
      <path d="M23 52 Q8 56 8 38 M8 38 L2 35 M8 38 L11 31 M77 52 Q92 56 92 38 M92 38 L98 35 M92 38 L89 31" />
    </>
  ),
  stop: (
    <>
      <path d="M36 41 L46 41 M54 41 L64 41" />
      <path d="M44 53 L56 53" />
      <path d="M23 50 Q40 68 68 60 M77 50 Q60 68 32 60" />
    </>
  ),
  cheer: (
    <>
      {CLOSED_EYES}
      <path d="M39 49 Q50 66 61 49 Z" className="mouth" />
      <path d="M25 36 Q8 26 12 10 M75 36 Q92 26 88 10" />
      <path d="M27 6 L31 13 M50 2 L50 10 M73 6 L69 13" />
    </>
  ),
  oops: (
    <>
      <path d="M36 36 L45 41 L36 45 M64 36 L55 41 L64 45" />
      <ellipse cx="50" cy="56" rx="6" ry="8" className="mouth" />
      <path d="M23 50 Q4 36 30 20 M77 50 Q96 36 70 20" />
    </>
  ),
};

interface Props {
  mood: Mood;
  size?: number;
  caption?: string;
}

export default function Mascot({ mood, size = 44, caption }: Props) {
  const [missing, setMissing] = useState(false);
  return (
    <figure className="mascot">
      {missing ? (
        <svg width={size} height={size} viewBox="0 0 100 100" aria-hidden="true">
          <path
            className="body"
            d="M50 17 C68 16 79 29 78 45 C79 62 66 73 49 72 C33 73 21 62 22 45 C21 28 33 18 52 17"
          />
          <path d="M41 72 L37 91 L28 93 M59 72 L63 91 L72 93" />
          {POSES[mood]}
        </svg>
      ) : (
        <img
          src={`/stickers/${mood}.png`}
          width={size}
          height={size}
          alt=""
          onError={() => setMissing(true)}
        />
      )}
      {caption && <figcaption>{caption}</figcaption>}
    </figure>
  );
}

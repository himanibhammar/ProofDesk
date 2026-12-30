"use client";

import { PointerEvent, useRef, useState, useSyncExternalStore } from "react";
import { FileText } from "lucide-react";

// Touch screens have no cursor to paint with, and reduced motion asks for no moving ink.
const QUERY = "(hover: none), (prefers-reduced-motion: reduce)";
const INK_LIFETIME = 2800; // milliseconds before a blot has faded away
const HIDDEN = "linear-gradient(transparent, transparent)"; // a mask that shows nothing

type Blot = { x: number; y: number; radius: number; born: number };

function subscribe(onChange: () => void) {
  const media = window.matchMedia(QUERY);
  media.addEventListener("change", onChange);
  return () => media.removeEventListener("change", onChange);
}

/**
 * A made-up example of an answer. The source passage lies on top of it, hidden by a CSS mask.
 * Moving the pointer adds soft circles to the mask, which show the passage and then fade.
 */
export default function ProofCard() {
  const useToggle = useSyncExternalStore(
    subscribe,
    () => window.matchMedia(QUERY).matches,
    () => false, // while pre-rendering
  );
  const [shown, setShown] = useState(false);
  const proof = useRef<HTMLDivElement>(null);
  const blots = useRef<Blot[]>([]);
  const frame = useRef(0);

  /** Rebuild the mask from the blots that have not faded yet. Runs once per frame. */
  function draw(now: number) {
    const layer = proof.current;
    if (!layer) return;
    blots.current = blots.current.filter((blot) => now - blot.born < INK_LIFETIME);
    const circles = blots.current.map(({ x, y, radius, born }) => {
      const age = Math.max(0, now - born) / INK_LIFETIME;
      const strength = Math.min(1, 2 * (1 - age)); // solid for the first half, then fading
      return `radial-gradient(circle ${radius}px at ${x}px ${y}px, rgb(0 0 0 / ${strength}) 60%, transparent 100%)`;
    });
    layer.style.maskImage = circles.join() || HIDDEN;
    frame.current = circles.length > 0 ? requestAnimationFrame(draw) : 0;
  }

  function paint(event: PointerEvent<HTMLDivElement>) {
    if (useToggle || shown) return;
    const box = event.currentTarget.getBoundingClientRect();
    const x = Math.round(event.clientX - box.left);
    const y = Math.round(event.clientY - box.top);
    const last = blots.current.at(-1);
    // One blot every few pixels keeps the trail smooth without piling up gradients.
    if (last && Math.hypot(x - last.x, y - last.y) < 14) return;
    const radius = 56 + Math.round(Math.random() * 34); // uneven, like ink
    blots.current = [...blots.current.slice(-59), { x, y, radius, born: performance.now() }];
    frame.current ||= requestAnimationFrame(draw);
  }

  return (
    <figure className="w-full">
      <figcaption className="mb-2 text-xs text-muted-foreground">Example with a made-up document</figcaption>
      <div
        onPointerMove={paint}
        className="grid overflow-hidden rounded-xl border border-ink/15 bg-white shadow-[0_20px_50px_-20px_rgb(18_33_59/0.35)]"
      >
        {/* Both layers share one grid cell, so the card is as tall as the taller one. */}
        <div className="col-start-1 row-start-1 flex flex-col gap-5 p-6 sm:p-8">
          <p className="self-end rounded-lg bg-muted px-4 py-2 text-sm">When must I return a borrowed laptop?</p>
          <div>
            <p className="text-sm font-semibold">ProofDesk</p>
            <p className="mt-1 text-lg leading-7">Within five working days of your last day.</p>
          </div>
          <p className="mt-auto text-sm text-muted-foreground">
            {useToggle ? "Do not take its word for it." : "Move your cursor over this card to see the proof."}
          </p>
        </div>

        <div
          ref={proof}
          // With touch or reduced motion the layer fades in and out; otherwise the mask hides it.
          style={useToggle ? { opacity: shown ? 1 : 0 } : { maskImage: shown ? "none" : HIDDEN }}
          key={useToggle ? "toggle" : "ink"}
          className="col-start-1 row-start-1 flex flex-col justify-center gap-4 bg-ink p-6 text-paper transition-opacity sm:p-8"
        >
          <p className="flex items-center gap-2 text-sm">
            <FileText aria-hidden className="size-4 shrink-0" />
            <span className="font-medium break-all">equipment-handbook.pdf</span>
            <span className="opacity-70">· Page 4</span>
          </p>
          <blockquote className="font-serif text-lg leading-8">
            Laptops and monitors are lent for the length of employment.{" "}
            <mark className="rounded-sm bg-highlight box-decoration-clone px-1 text-ink">
              Borrowed equipment must be returned within five working days of your last day.
            </mark>{" "}
            Damage must be reported to the IT desk.
          </blockquote>
        </div>
      </div>

      <button
        type="button"
        aria-pressed={shown}
        onClick={() => setShown(!shown)}
        // With a cursor the button is only for keyboard users, and appears when focused.
        className={
          useToggle
            ? "mt-3 w-full cursor-pointer rounded-md border border-ink/25 bg-white px-4 py-3 text-sm font-medium"
            : "sr-only focus-visible:not-sr-only focus-visible:mt-3 focus-visible:text-sm focus-visible:underline"
        }
      >
        {shown ? "Hide the proof" : "Show the proof"}
      </button>
    </figure>
  );
}

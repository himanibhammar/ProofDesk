// The few animations the app uses. Elements pick one with `variants={...}`.
import type { Variants } from "motion/react";

/** A new message or list item: fade in while rising slightly. */
export const rise: Variants = {
  hidden: { opacity: 0, y: 8 },
  shown: { opacity: 1, y: 0, transition: { duration: 0.2 } },
  gone: { opacity: 0, transition: { duration: 0.12 } },
};

export const fade: Variants = {
  hidden: { opacity: 0 },
  shown: { opacity: 1, transition: { duration: 0.2 } },
  gone: { opacity: 0, transition: { duration: 0.15 } },
};

/** Opening and closing a section. */
export const collapse: Variants = {
  hidden: { height: 0, opacity: 0 },
  shown: { height: "auto", opacity: 1, transition: { duration: 0.2 } },
  gone: { height: 0, opacity: 0, transition: { duration: 0.15 } },
};

/** A citation that has just been selected flashes once. */
export const highlight: Variants = {
  hidden: { backgroundColor: "#bcdbd8" },
  shown: { backgroundColor: "#e7f1f0", transition: { duration: 0.8 } },
};

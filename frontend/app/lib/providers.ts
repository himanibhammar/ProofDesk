// The providers the backend supports. Model names match the defaults in backend/app/config.py.
export const PROVIDERS = {
  gemini: {
    label: "Gemini",
    company: "Google",
    defaultModel: "gemini-3.1-flash-lite",
    dataUse:
      "On the free tier Google may use them to improve its products, and people may review them. Paid use has different terms.",
  },
  openai: {
    label: "OpenAI",
    company: "OpenAI",
    defaultModel: "gpt-6-luna",
    dataUse:
      "OpenAI says it does not train on API data unless you opt in, and keeps abuse-monitoring logs for up to 30 days by default. ProofDesk asks it not to store responses.",
  },
  anthropic: {
    label: "Anthropic",
    company: "Anthropic",
    defaultModel: "claude-haiku-5-5",
    dataUse:
      "Anthropic says it does not train on API data unless you opt in, and deletes it within 30 days, with exceptions such as usage-policy violations and legal requirements.",
  },
};

export type ProviderId = keyof typeof PROVIDERS;

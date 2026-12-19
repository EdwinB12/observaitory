/** The Observations pages (spec.md §8.4), in the order of the menu. */
export const OBSERVATIONS: { label: string; href: string; about: string }[] = [
  {
    label: "The Erdős board",
    href: "/observations/erdos/",
    about: "Every Erdős problem, shaded by how many sources have AI-assisted work on it, with the list of that work.",
  },
  {
    label: "OEIS sequences, by block",
    href: "/observations/oeis/",
    about: "The OEIS in blocks of 1,000 sequences, shaded by how many in each block have AI-assisted work, with the list of them.",
  },
  {
    label: "The sky of AI-assisted astronomy",
    href: "/observations/sky/",
    about: "Where on the sky the objects of AI-assisted astronomy are, coloured by category or catalogue, with the work on each.",
  },
  {
    label: "Which AI, over time",
    href: "/observations/ai/",
    about: "Week by week, which companies' AI models the contributions name, per source and with each source counting once.",
  },
];

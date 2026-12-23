export type PortfolioSectionLink = {
  href: string;
  label: string;
};

/** Neutral monochrome tech/skill chip class. */
export const PORTFOLIO_CV_CHIP_CLASS = "portfolio-cv-chip";

/** Portfolio CV section anchors — order matches ResumeDocumentView; used by the in-block section nav, profile anchor bar, and mobile nav. */
export const PORTFOLIO_SECTION_LINKS: PortfolioSectionLink[] = [
  { href: "#about", label: "about" },
  { href: "#stack", label: "stack" },
  { href: "#projects", label: "projects" },
  { href: "#experience", label: "experience" },
  { href: "#contact", label: "contact" },
];

export type PortfolioSectionLink = {
  href: string;
  label: string;
};

/** Neutral monochrome tech/skill chip class. */
export const PORTFOLIO_CV_CHIP_CLASS = "portfolio-cv-chip";

/** Portfolio CV section anchors — order matches ResumeDocumentView; used by header chrome, profile anchor bar, and mobile nav. */
export const PORTFOLIO_SECTION_LINKS: PortfolioSectionLink[] = [
  { href: "#about", label: "Overview" },
  { href: "#case-studies", label: "Case studies" },
  { href: "#experience", label: "Experience" },
  { href: "#skills", label: "Skills" },
  { href: "#education", label: "Education" },
  { href: "#contacts", label: "Contacts" },
];

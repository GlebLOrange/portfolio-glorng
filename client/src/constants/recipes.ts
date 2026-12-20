import type { RecipeSort } from "@/types";

/** List sort options (API `RecipeSort`). */
export const RECIPE_SORT_OPTIONS: ReadonlyArray<{ value: RecipeSort; label: string }> = [
  { value: "title_asc", label: "title a–z" },
  { value: "title_desc", label: "title z–a" },
  { value: "prep_asc", label: "prep time" },
  { value: "total_time_asc", label: "total time" },
];

/** Curated recipe tags for the form chip picker (themes-style). */
export const RECIPE_TAGS = [
  "italian",
  "mexican",
  "indian",
  "thai",
  "japanese",
  "chinese",
  "vegetarian",
  "vegan",
  "quick",
  "easy",
  "healthy",
  "dessert",
  "breakfast",
  "dinner",
  "seafood",
  "chicken",
  "beef",
  "pasta",
] as const;

export const RECIPE_TAG_LIMIT = 6;

export const RECIPE_TAG_SET = new Set<string>(RECIPE_TAGS);

import js from "@eslint/js";
import pluginVue from "eslint-plugin-vue";
import pluginVueA11y from "eslint-plugin-vuejs-accessibility";
import globals from "globals";
import tseslint from "typescript-eslint";
import vueTsConfig from "@vue/eslint-config-typescript";
import prettier from "eslint-config-prettier";

export default tseslint.config(
  {
    ignores: [
      "dist/**",
      "node_modules/**",
      ".vite/**",
      "playwright-report/**",
      "test-results/**",
    ],
  },
  js.configs.recommended,
  ...pluginVue.configs["flat/recommended"],
  ...vueTsConfig(),
  prettier,
  {
    files: ["scripts/**/*.{js,mjs,cjs}"],
    languageOptions: {
      globals: globals.node,
    },
  },
  ...pluginVueA11y.configs["flat/recommended"],
  {
    files: ["**/*.{ts,vue}"],
    rules: {
      "vue/multi-word-component-names": "off",
      // Optional props are explicit in TypeScript; `undefined` is often the
      // meaningful default (e.g. no hint/error/image). Defaults would change
      // aria/rendering behavior, so rely on `withDefaults` where it matters.
      "vue/require-default-prop": "off",
      "vue/attributes-order": "warn",
      // Accept either nested control or for=id (plugin default requires both).
      "vuejs-accessibility/label-has-for": [
        "error",
        {
          required: {
            some: ["nesting", "id"],
          },
        },
      ],
      "@typescript-eslint/no-unused-vars": [
        "error",
        { argsIgnorePattern: "^_", varsIgnorePattern: "^_" },
      ],
    },
  },
  {
    files: ["src/**/*.{ts,vue}"],
    ignores: ["src/**/*.test.ts", "src/utils/safeStorage.ts"],
    rules: {
      "no-restricted-globals": [
        "error",
        {
          name: "localStorage",
          message: "Use @/utils/safeStorage or @/composables/useLocalStorage instead of raw localStorage.",
        },
        {
          name: "sessionStorage",
          message: "Use @/utils/safeStorage instead of raw sessionStorage.",
        },
      ],
      "no-restricted-properties": [
        "error",
        {
          object: "window",
          property: "localStorage",
          message: "Use @/utils/safeStorage or @/composables/useLocalStorage instead of raw window.localStorage.",
        },
        {
          object: "window",
          property: "sessionStorage",
          message: "Use @/utils/safeStorage instead of raw window.sessionStorage.",
        },
      ],
    },
  },
  {
    files: ["src/**/*.{ts,vue}"],
    ignores: ["src/**/*.test.ts", "src/composables/useApi.ts"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [
            {
              name: "axios",
              message: "Use @/composables/useApi and @/types/api (isHttpStatus/isRequestCanceled) instead of importing axios directly.",
            },
          ],
        },
      ],
    },
  },
);

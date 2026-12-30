import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const TEXT =
  ":matches(Literal[value=/\\p{L}/u], TemplateLiteral:has(TemplateElement[value.raw=/\\p{L}/u]))";
const CHOICE = ":matches(ConditionalExpression, LogicalExpression)";
const VISIBLE_ATTRIBUTE =
  "JSXAttribute[name.name=/^(alt|title|placeholder|label|aria-(label|description|placeholder|roledescription|valuetext))$/]";
const CONTENT = ":matches(JSXElement, JSXFragment)";
const WRITTEN_TEXTS = [
  "JSXText[value=/\\p{L}/u]",
  `${VISIBLE_ATTRIBUTE} > ${TEXT}`,
  ...[CONTENT, VISIBLE_ATTRIBUTE].flatMap((place) => [
    `${place} > JSXExpressionContainer > ${TEXT}`,
    `${place} > JSXExpressionContainer > ${CHOICE} > ${TEXT}`,
  ]),
];

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    files: ["**/*.tsx"],
    ignores: ["**/*.test.tsx"],
    rules: {
      "no-restricted-syntax": [
        "error",
        ...WRITTEN_TEXTS.map((selector) => ({
          selector,
          message: "Write the texts of the interface in lib/texts/.",
        })),
      ],
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;

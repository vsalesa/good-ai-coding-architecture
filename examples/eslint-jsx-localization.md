# JSX enforcement integration (reviewed approach, not pre-installed)

Use the target project's existing ESLint configuration and compatible parser. Review current [ESLint configuration docs](https://eslint.org/docs/latest/use/configure/configuration-files), [typescript-eslint](https://typescript-eslint.io/), [eslint-plugin-i18next](https://github.com/edvardchen/eslint-plugin-i18next), and framework-specific tooling.

Test a deliberately invalid component with a raw UI string, inline style and inline event handler pattern against the approved rules; HTML onclick attributes differ from idiomatic React onClick. A local AST rule or plugin should catch literal JSXText, literal accessibility/label/title/placeholder props and JSX style attributes; exclude the genuine localization resources and generated bundles narrowly. Test legitimate interpolation, technical IDs, translated labels, whitespace and approved dynamic styles. Do not blanket-ban all string literals. Styling conventions must match the approved design system.

Add the project's exact lint command as reviewed argv in policy.json, for example {"id":"eslint","argv":["npm","run","lint"],"timeout":120}. Add separate test/build and dependency-cycle commands. Run the independent gate. A missing command or failed rule is not PASS. Do not assume that installing a plugin automatically activates a rule.

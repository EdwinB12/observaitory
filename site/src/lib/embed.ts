/**
 * Data as JSON for a <script type="application/json"> of a page. Every "<" is escaped, so a title
 * holding "</script>" or "<!--" cannot end the script early. JSON.parse reads it back unchanged.
 */
export const embed = (data: unknown): string => JSON.stringify(data).replaceAll("<", "\\u003c");

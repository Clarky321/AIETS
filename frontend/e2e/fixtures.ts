import { expect, test as base } from "@playwright/test";

export const test = base.extend<{ javascriptErrors: void }>({
  javascriptErrors: [
    async ({ page }, use) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      await use();
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };

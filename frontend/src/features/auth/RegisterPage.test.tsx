import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { RegisterPage } from "./RegisterPage";
import { SMS_UNAVAILABLE_MESSAGE } from "./useAuthCapabilities";

describe("registration without an SMS provider", () => {
  it("disables SMS verification while keeping email verification available", () => {
    const queryClient = new QueryClient();
    queryClient.setQueryData(["auth", "capabilities"], {
      sms_available: false,
      email_available: true,
    });

    const markup = renderToStaticMarkup(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    const choices = markup.match(/<input[^>]*name="verification_method"[^>]*>/g) ?? [];
    const sms = choices.find((choice) => choice.includes('value="sms"'));
    const email = choices.find((choice) => choice.includes('value="email"'));

    expect(sms).toContain('disabled=""');
    expect(email).toContain('checked=""');
    expect(email).not.toContain('disabled=""');
    expect(markup).toContain(SMS_UNAVAILABLE_MESSAGE);
  });
});

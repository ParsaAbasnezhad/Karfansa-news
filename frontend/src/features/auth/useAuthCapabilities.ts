import { useQuery } from "@tanstack/react-query";

import { authApi } from "@/features/auth/api";

export const SMS_UNAVAILABLE_MESSAGE =
  "ارسال پیامک در حال حاضر فعال نیست. برای دریافت کد از ایمیل استفاده کنید.";

export function useAuthCapabilities() {
  return useQuery({
    queryKey: ["auth", "capabilities"],
    queryFn: authApi.capabilities,
    staleTime: 60_000,
    retry: false,
  });
}

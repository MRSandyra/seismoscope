import { create } from "zustand";
export const useUI = create<{
  selected: string | null;
  select: (id: string | null) => void;
  timezone: string;
  setTimezone: (s: string) => void;
}>((set) => ({
  selected: new URLSearchParams(location.search).get("selected"),
  select: (selected) => set({ selected }),
  timezone:
    new URLSearchParams(location.search).get("timezone") === "UTC"
      ? "UTC"
      : "Asia/Jakarta",
  setTimezone: (timezone) => set({ timezone }),
}));

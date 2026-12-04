# Accessibility Design & Compliance

- **Tap Targets:** All primary actions are ≥ `64×64px` (48px absolute minimum); persistent bottom-center microphone button is `80×80px` (`min-w-[76px] min-h-[76px]`).
- **Colour + Shape + Icon:** Never colour-only. Green + check icon = Accept/Paid/Present; Red + cross icon = Reject/Unpaid/Absent; Amber + clock/warning = Pending/Dispute.
- **Typography & Contrast:** 18px base font size, high-contrast Sunlight mode (`#111827` on `#FFFDF5` / `#FFFFFF`), plus optional Dark mode, and Indic-capable fonts (`Noto Sans Kannada`, `Noto Sans Devanagari`, `Nirmala UI` fallback).
- **Low-Literacy Mode:** Default ON for new low-literacy users; hides secondary descriptive text, keeps labels 1–2 words, and enables automatic screen read-aloud (`auto_read`).
- **Reduced Motion & Haptics:** Respects `prefers-reduced-motion: reduce`; provides subtle Web Audio cue and `navigator.vibrate` tap confirmation where supported.
- **Automated Verification:** `axe-core` WCAG checks run inside `frontend/tests/accessibility.test.tsx`.

import React from "react";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";
import { AppProvider } from "../src/components/AppProvider";
import { CropIcon, StatusBadge, WorkerVacancyRow } from "../src/components/IconKit";
import LanguageSplashPage from "../src/app/page";
import { matchVoiceCommand } from "../src/voice/VoiceService";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), back: vi.fn() }),
  useSearchParams: () => new URLSearchParams()
}));

describe("Accessibility, IconKit, and Voice Commands", () => {
  it("renders language picker with Kannada, Hindi, English and passes axe", async () => {
    const { container } = render(
      <AppProvider>
        <LanguageSplashPage />
      </AppProvider>
    );

    expect(screen.getByText("ಕನ್ನಡ")).toBeInTheDocument();
    expect(screen.getByText("हिंदी")).toBeInTheDocument();
    expect(screen.getByText("English")).toBeInTheDocument();

    const results = await axe.run(container);
    expect(results.violations).toEqual([]);
  });

  it("renders crop SVGs, status badges, and worker vacancy rows", () => {
    const { container } = render(
      <div>
        <CropIcon code="arecanut" />
        <CropIcon code="paddy" />
        <StatusBadge status="confirmed" label="Confirmed" />
        <WorkerVacancyRow filled={2} total={5} />
      </div>
    );
    expect(container.querySelectorAll("svg").length).toBeGreaterThanOrEqual(4);
    expect(screen.getByLabelText("2 of 5 filled")).toBeInTheDocument();
  });

  it("matches voice commands across Kannada, Hindi, and English", () => {
    expect(matchVoiceCommand("find work")).toBe("find_work");
    expect(matchVoiceCommand("ಕೆಲಸ ಹುಡುಕು")).toBe("find_work");
    expect(matchVoiceCommand("स्वीकार")).toBe("accept");
    expect(matchVoiceCommand("ಸಹಾಯ")).toBe("help");
  });
});

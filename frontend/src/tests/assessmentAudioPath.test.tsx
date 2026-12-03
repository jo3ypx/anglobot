/**
 * src/tests/assessmentAudioPath.test.tsx
 *
 * Pasta de media do leitor de áudio das avaliações: o exame serve os ficheiros
 * de /exam-media/ e o Progress Check de /roadmap-media/progress-check/. O
 * leitor é partilhado pelos dois e usava sempre a pasta do exame, por isso o
 * áudio do Progress Check dava "Áudio indisponível" com os ficheiros no sítio
 * certo.
 */
import { afterEach, describe, expect, it } from "vitest";
import { render, cleanup } from "@testing-library/react";
import React from "react";
import { EXAM_MEDIA_PATH, PROGRESS_CHECK_MEDIA_PATH } from "../lib/api";

/** Caminho de um áudio, relativo à pasta de media da avaliação. */
const AUDIO = "C2/uk/unit_1/listening/exercise_1/option_1/option_1.mp3";

describe("ExamAudioPlayer — pasta de media", () => {
  afterEach(cleanup);

  it("uses the exam folder by default", async () => {
    const { ExamAudioPlayer } = await import(
      "../components/chat/assessment/shared/ui/ExamAudioPlayer"
    );
    const { container } = render(
      <ExamAudioPlayer src={AUDIO} playsUsed={0} onPlayStart={() => {}} />,
    );
    // O jsdom devolve o src já resolvido contra a origem da página, por isso
    // conta o caminho e não a string exacta.
    const audio = container.querySelector("audio");
    expect(audio?.getAttribute("src") ?? "").toContain(`${EXAM_MEDIA_PATH}/${AUDIO}`);
  });

  it("uses the progress check folder when it is given one", async () => {
    const { ExamAudioPlayer } = await import(
      "../components/chat/assessment/shared/ui/ExamAudioPlayer"
    );
    const { container } = render(
      <ExamAudioPlayer
        src={AUDIO}
        playsUsed={0}
        onPlayStart={() => {}}
        mediaPath={PROGRESS_CHECK_MEDIA_PATH}
      />,
    );
    const audio = container.querySelector("audio");
    const src = audio?.getAttribute("src") ?? "";
    expect(src).toContain(`${PROGRESS_CHECK_MEDIA_PATH}/${AUDIO}`);
    // E não a pasta do exame, que era o defeito.
    expect(src).not.toContain(`${EXAM_MEDIA_PATH}/${AUDIO}`);
  });

  it("the progress check exercises ask for the progress check folder", async () => {
    // O teste vale pelos quatro exercícios de listening do Progress Check: se
    // algum voltar a ficar sem `mediaPath`, o áudio volta a falhar.
    const modules = await Promise.all([
      import("../components/chat/assessment/progress_check/exercises/listening/MultipleChoiceLong"),
      import("../components/chat/assessment/progress_check/exercises/listening/MultipleChoiceShortExtracts"),
      import("../components/chat/assessment/progress_check/exercises/listening/ChecklistAndWordChoice"),
      import("../components/chat/assessment/progress_check/exercises/listening/SentenceCompletion"),
    ]);
    for (const module of modules) {
      const source = Object.values(module)
        .map((value) => String(value))
        .join("\n");
      expect(source).toContain("mediaPath");
    }
  });
});

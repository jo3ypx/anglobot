/**
 * src/components/chat/assessment/shared/ui/ExerciseTimeUpNotice.tsx
 *
 * Frase que o interlocutor diz quando o relógio de uma parte chega a zero. Tem
 * o aspecto de uma mensagem do bot, para soar ao interlocutor e não a um aviso
 * do sistema. Usada pelos exercícios de Speaking do exame e do Progress Check.
 *
 * Duas frases, porque há duas situações diferentes:
 *
 * - sem `guide`, a parte acabou mesmo e o que vem a seguir é o fecho dela;
 * - com `guide`, o relógio era um guia e o candidato continua — o limite duro
 *   é o do módulo, contado no servidor a partir de
 *   `ExamSession.module_started_at`. Dizer-lhe aqui "o tempo acabou" quando
 *   ainda pode falar seria mandá-lo parar sem motivo.
 */

import { Clock } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/**
 * Desenha a frase com um relógio à esquerda.
 *
 * @param guide O relógio era um guia e o candidato continua a poder falar.
 */
export const ExerciseTimeUpNotice: React.FC<{ guide?: boolean }> = ({ guide }) => {
  const { t } = useTranslation();
  return (
    <div className="flex items-center gap-2 px-4 py-3 rounded-2xl bg-white/5 border border-white/10 text-white/80 text-sm italic">
      <Clock
        size={14}
        className={`shrink-0 ${guide ? "text-amber-300" : "text-red-300"}`}
        aria-hidden="true"
      />
      {t(guide ? "guideTimeUpForThisPart" : "timesUpForThisPart")}
    </div>
  );
};

/**
 * src/components/chat/assessment/shared/ui/StickyExerciseBar.tsx
 *
 * Barra presa à área de scroll do chat enquanto o exercício está à vista.
 * Guarda o que o aluno tem de usar ao responder: no topo, o leitor de um
 * listening com um só áudio ou o temporizador de um speaking; em baixo
 * (`edge="bottom"`), algo que deve ficar à mão enquanto se olha para o que está
 * por cima.
 *
 * Tem de ser filho directo do contentor que também tem o material de
 * referência: uma barra sticky só se move dentro do elemento pai.
 *
 * Fica antes das perguntas na ordem de leitura e do foco; só a posição no
 * ecrã é fixa. Quando o exercício acaba, a barra sai de vista com ele.
 *
 * Presa ao topo, fica a `--sticky-exercise-top` do topo (classe
 * sticky-exercise-top, global.css): 0 em todo o lado, excepto na aula de
 * exercícios do Practice, onde fica por baixo do cabeçalho preso do bloco.
 */
import React from "react";

/** O que a barra precisa para se desenhar. */
interface StickyExerciseBarProps {
  /** O que fica preso: o leitor de áudio, o temporizador ou outra peça. */
  children: React.ReactNode;
  /** Classes extra para o conteúdo da barra (alinhamento, espaçamento). */
  className?: string;
  /** Lado a que a barra fica presa. */
  edge?: "top" | "bottom";
}

/**
 * Caixa `sticky` com fundo quase opaco e desfoque por trás, arredondada do
 * lado de dentro conforme o lado a que fica presa. Sem `edge`, fica no topo.
 */
export const StickyExerciseBar: React.FC<StickyExerciseBarProps> = ({ children, className = "", edge = "top" }) => (
  <div
    className={`sticky z-20 -mx-2 px-2 py-1 bg-[rgba(10,14,26,0.92)] backdrop-blur-xl ${
      edge === "top" ? "sticky-exercise-top rounded-b-2xl" : "bottom-0 rounded-t-2xl"
    } ${className}`}
  >
    {children}
  </div>
);

/**
 * src/components/dashboard/PageHeader.tsx
 *
 * O cabeçalho no topo de uma página do dashboard: título grande, um elemento
 * opcional ao lado do título, e uma linha de descrição por baixo.
 */
import React from "react";

/** O que o cabeçalho precisa de receber. */
interface PageHeaderProps {
  /** O título, já traduzido. */
  title: string;
  /** Elemento opcional ao lado do título, alinhado pela linha de base (ex.: um contador). */
  subtitle?: React.ReactNode;
  /** A linha por baixo do título; aceita nós e não só texto. */
  description: React.ReactNode;
}

/** Desenha o título, o elemento ao lado (quando existe) e a descrição. */
const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  subtitle,
  description,
}) => {
  return (
    <div className="mb-10">
      <div className="flex items-baseline gap-3 mb-2">
        <h1 className="text-5xl font-black uppercase tracking-tighter text-white">
          {title}
        </h1>
        {subtitle && <div className="flex items-center">{subtitle}</div>}
      </div>
      <div className="text-white/80 text-lg font-medium">{description}</div>
    </div>
  );
};

export default PageHeader;

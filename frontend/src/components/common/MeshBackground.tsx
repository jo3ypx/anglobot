/**
 * src/components/common/MeshBackground.tsx
 *
 * O fundo da app: quatro manchas de cor desfocadas sobre azul escuro, com o
 * conteúdo por cima. Usado pelo dashboard, pelo onboarding e pelas páginas do
 * Practice.
 */
import React, { type ReactNode } from 'react';

/** O que o fundo precisa para se desenhar. */
interface MeshBackgroundProps {
  /** Conteúdo desenhado por cima do fundo. */
  children: ReactNode;
  /** Classes extra para o contentor de fora. */
  className?: string;
}

/**
 * Duas camadas sobrepostas: a do fundo com os quatro gradientes desfocados,
 * transparente ao rato e fora da leitura; e a do conteúdo por cima. O
 * contentor ocupa pelo menos a altura do ecrã.
 */
const MeshBackground: React.FC<MeshBackgroundProps> = ({ children, className = "" }) => {
  // overflow-clip e não overflow-hidden: a camada do fundo tem scale(1.2) e
  // transborda ~10% da altura. Com hidden, isso dá ao contentor uma área de
  // scroll que o browser pode usar (em fullscreen, no teste de nivelamento,
  // subia a página e o cabeçalho saía do ecrã). O clip corta na mesma e não
  // deixa fazer scroll.
  return (
    <div className={`relative min-h-screen w-full overflow-clip bg-[#0a0e1a] ${className}`}>
      <div 
        className="absolute inset-0 z-0 pointer-events-none opacity-60"
        style={{
          backgroundImage: `
            radial-gradient(at 85% 15%, rgba(220, 38, 38, 0.45) 0px, transparent 40%),
            radial-gradient(at 15% 15%, rgba(196, 181, 253, 0.5) 0px, transparent 45%),
            radial-gradient(at 90% 40%, rgba(244, 114, 182, 0.3) 0px, transparent 45%),
            radial-gradient(at 25% 75%, rgba(96, 165, 250, 0.4) 0px, transparent 45%)
          `,
          filter: 'blur(90px)',
          transform: 'scale(1.2)',
        }}
      />

      <div className="relative z-10 w-full h-full">
        {children}
      </div>
    </div>
  );
};

export default MeshBackground;

// src/components/chat/assessment/shared/ui/SpidergramCard.tsx
//
// Desenha o cartão de tópicos como spidergram: caixa central e uma caixa por
// tópico à volta, ligadas por linhas rectas, com qualquer número de tópicos.
// O texto de cada caixa vai em <foreignObject> para poder quebrar linha (SVG
// não tem word-wrap nativo).
//
// As linhas vão de moldura a moldura (lib/spidergram.ts), e não de centro a
// centro: o fundo das caixas é semitransparente, por isso uma linha que lhes
// passe por dentro aparece por baixo do texto.

import { spidergramNodes } from "../../../../../lib/spidergram";

/**
 * SVG de 640x460 com a caixa central no meio, com o `title` dentro, e uma
 * caixa por entrada de `bullets` numa elipse à volta, a primeira no topo e as
 * restantes em ângulos iguais.
 *
 * Ocupa a largura que lhe derem: é o cartão por onde o aluno fala, e a tarefa
 * não tem mais nada ao lado para disputar o espaço.
 */
export const SpidergramCard: React.FC<{ title: string; bullets: string[] }> = ({
  title,
  bullets,
}) => {
  const width = 640;
  const height = 460;
  const cx = width / 2;
  const cy = height / 2;
  const centerBoxW = 220;
  const centerBoxH = 100;
  const nodeBoxW = 160;
  const nodeBoxH = 64;
  const radiusX = width / 2 - nodeBoxW / 2 - 10;
  const radiusY = height / 2 - nodeBoxH / 2 - 10;

  // Primeiro tópico no topo (-90°) e os restantes distribuídos em círculo.
  const nodes = spidergramNodes(
    bullets,
    { x: cx, y: cy },
    { x: radiusX, y: radiusY },
    { x: centerBoxW / 2, y: centerBoxH / 2 },
    { x: nodeBoxW / 2, y: nodeBoxH / 2 },
  );

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full">
      {/* Uma linha por tópico, da moldura do centro à moldura da caixa. */}
      {nodes.map((node, i) => (
        <line
          key={`line-${i}`}
          x1={node.from.x}
          y1={node.from.y}
          x2={node.to.x}
          y2={node.to.y}
          stroke="rgba(129, 140, 248, 0.55)"
          strokeWidth={2}
        />
      ))}

      {/* Caixa central — a pergunta/prompt principal do cartão. */}
      <foreignObject
        x={cx - centerBoxW / 2}
        y={cy - centerBoxH / 2}
        width={centerBoxW}
        height={centerBoxH}
      >
        <div className="w-full h-full flex items-center justify-center text-center p-3 rounded-2xl bg-indigo-500/20 border-2 border-indigo-400/50">
          <p className="text-white font-black text-sm leading-snug">
            {title}
          </p>
        </div>
      </foreignObject>

      {/* Uma caixa por tópico, à volta. */}
      {nodes.map((node, i) => (
        <foreignObject
          key={`node-${i}`}
          x={node.x - nodeBoxW / 2}
          y={node.y - nodeBoxH / 2}
          width={nodeBoxW}
          height={nodeBoxH}
        >
          <div className="w-full h-full flex items-center justify-center text-center p-2 rounded-xl bg-black/30 border border-white/15">
            <p className="text-white/85 text-xs font-bold leading-snug">
              {node.text}
            </p>
          </div>
        </foreignObject>
      ))}
    </svg>
  );
};

/**
 * src/lib/spidergram.ts
 *
 * Geometria do spidergram dos cartões de tópicos: onde ficam as caixas dos
 * tópicos e onde começa e acaba a linha que liga cada uma ao centro.
 *
 * Num ficheiro à parte do componente, e não ao lado dele: o ESLint recusa um
 * ficheiro que exporte um componente e funções ao mesmo tempo, porque o *fast
 * refresh* deixa de funcionar nele.
 */

/** Um ponto do SVG. */
export interface SpidergramPoint {
  /** Distância à esquerda, em unidades do viewBox. */
  x: number;
  /** Distância ao topo, em unidades do viewBox. */
  y: number;
}

/** Uma caixa de tópico e a linha que a liga ao centro. */
export interface SpidergramNode extends SpidergramPoint {
  /** O texto do tópico. */
  text: string;
  /** Onde a linha sai da caixa central. */
  from: SpidergramPoint;
  /** Onde a linha chega à caixa do tópico. */
  to: SpidergramPoint;
}

/**
 * O ponto em que uma recta que sai do centro de uma caixa atravessa a moldura
 * dela, mais uma folga.
 *
 * É isto que impede a linha de ser desenhada **por dentro** das caixas: o fundo
 * delas é semitransparente, por isso uma linha que vá de centro a centro
 * aparece por baixo do texto dos dois lados.
 *
 * @param centre Centro da caixa.
 * @param half   Metade da largura e da altura da caixa.
 * @param dx     Direcção em x (não precisa de estar normalizada).
 * @param dy     Direcção em y.
 * @param gap    Folga a somar, para a linha não encostar à moldura.
 */
export function edgePoint(
  centre: SpidergramPoint,
  half: { x: number; y: number },
  dx: number,
  dy: number,
  gap = 6,
): SpidergramPoint {
  const length = Math.hypot(dx, dy) || 1;
  const ux = dx / length;
  const uy = dy / length;
  // A primeira moldura que a recta atravessa é a que estiver mais perto na sua
  // direcção: a vertical ou a horizontal, conforme a inclinação.
  const toSide = Math.abs(ux) < 1e-6 ? Infinity : half.x / Math.abs(ux);
  const toTop = Math.abs(uy) < 1e-6 ? Infinity : half.y / Math.abs(uy);
  const t = Math.min(toSide, toTop) + gap;
  return { x: centre.x + ux * t, y: centre.y + uy * t };
}

/**
 * As caixas dos tópicos à volta do centro, com as pontas da linha de cada uma.
 *
 * A primeira fica no topo e as outras em ângulos iguais, numa elipse. Cada
 * linha vai da moldura da caixa central à moldura da caixa do tópico, e nunca
 * de centro a centro.
 *
 * @param bullets    Os tópicos, pela ordem em que aparecem.
 * @param centre     Centro do desenho.
 * @param radius     Raios da elipse onde as caixas assentam.
 * @param centreHalf Metade da caixa central.
 * @param nodeHalf   Metade de uma caixa de tópico.
 */
export function spidergramNodes(
  bullets: string[],
  centre: SpidergramPoint,
  radius: { x: number; y: number },
  centreHalf: { x: number; y: number },
  nodeHalf: { x: number; y: number },
): SpidergramNode[] {
  return bullets.map((text, index) => {
    const angle = (-90 + (360 / bullets.length) * index) * (Math.PI / 180);
    const x = centre.x + radius.x * Math.cos(angle);
    const y = centre.y + radius.y * Math.sin(angle);
    const dx = x - centre.x;
    const dy = y - centre.y;
    return {
      text,
      x,
      y,
      from: edgePoint(centre, centreHalf, dx, dy),
      to: edgePoint({ x, y }, nodeHalf, -dx, -dy),
    };
  });
}

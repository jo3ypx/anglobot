/**
 * src/lib/pictureGroups.ts
 *
 * Agrupa os eventos de um step à volta das fotografias, para a fotografia
 * acompanhar os blocos que falam dela em vez de ficar lá em cima no fluxo.
 *
 * O grupo abre numa fotografia e fecha no primeiro bloco que muda de assunto:
 * a fotografia seguinte, um cartão de ensino ou o fim do step. É a ordem do
 * guião a dizê-lo, e não um campo novo: nos ficheiros onde isto acontece, a
 * fotografia serve mesmo tudo o que vem a seguir até ao cartão ou ao fim.
 *
 * Num ficheiro à parte do componente: o ESLint recusa um ficheiro que exporte
 * um componente e funções ao mesmo tempo, porque o *fast refresh* deixa de
 * funcionar nele.
 */
import type { ScriptEvent } from "./lessonScript";

/** Um troço do fluxo: a fotografia que o abre, se houver, e os seus eventos. */
export interface PictureGroup {
  /** A fotografia do grupo; null num troço sem fotografia nenhuma. */
  picture: Extract<ScriptEvent, { kind: "picture" }> | null;
  /** Os eventos do troço, sem a fotografia, pela ordem do guião. */
  events: ScriptEvent[];
  /** Posição do primeiro evento do troço na lista inteira. */
  start: number;
}

/** Os blocos que mudam de assunto e, por isso, fecham um grupo. */
const ENDS_GROUP = new Set(["card", "summary", "picture"]);

/**
 * Divide os eventos em troços, cada um com a sua fotografia (quando tem).
 *
 * @param events Os eventos do step, pela ordem em que são mostrados.
 */
export function pictureGroups(events: ScriptEvent[]): PictureGroup[] {
  const groups: PictureGroup[] = [];
  let current: PictureGroup = { picture: null, events: [], start: 0 };

  events.forEach((event, index) => {
    if (event.kind === "picture") {
      if (current.picture || current.events.length) groups.push(current);
      current = { picture: event, events: [], start: index };
      return;
    }
    if (current.picture && ENDS_GROUP.has(event.kind)) {
      groups.push(current);
      current = { picture: null, events: [], start: index };
    }
    if (!current.picture && !current.events.length) current.start = index;
    current.events.push(event);
  });

  if (current.picture || current.events.length) groups.push(current);
  return groups;
}

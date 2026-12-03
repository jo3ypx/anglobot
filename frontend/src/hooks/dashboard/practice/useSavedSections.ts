/**
 * src/hooks/dashboard/practice/useSavedSections.ts
 *
 * As secções das fichas que o aluno guardou, numa variante: uma
 * leitura por página (`GET /api/practice/saved-sections/?variant=`), e
 * guardar e retirar com o estado a mudar logo e a voltar atrás se o pedido
 * falhar (`POST` e `DELETE /api/practice/saved-sections/<id>/`). Um erro fica
 * em `error` (chave de i18n) para um `role="alert"`.
 *
 * As páginas que desenham fichas partilham-no pelo SavedSectionsContext
 * (components/common/reference/SaveSectionButton.tsx): a lição, o modal do
 * step, o *Material de estudo* e o cartão *Guardados*.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import type { SheetBlock } from "../../../lib/lessonScript";

/** A referência de uma secção de uma ficha: unidade, ficha (skill) e secção. */
export interface SectionRef {
  /** Código da unidade a que a ficha pertence. */
  unit_code: string;
  /** Competência da ficha (o step de onde ela vem). */
  skill: string;
  /** Identificador da secção dentro da ficha. */
  section: string;
}

/** Uma secção guardada, como o servidor a devolve. */
export interface SavedSectionItem {
  /** Identificador do registo, usado para o retirar. */
  id: number;
  /** Código da unidade a que a ficha pertence. */
  unit_code: string;
  /** Título da unidade, para agrupar a lista. */
  unit_title: string;
  /** Número da unidade dentro do nível, como o roadmap a nomeia. */
  unit_order: number;
  /** Nível da unidade, para agrupar a lista. */
  level: string;
  /** Competência da ficha (o step de onde ela vem). */
  skill: string;
  /** Identificador da secção dentro da ficha. */
  section_id: string;
  /** O conteúdo da secção, para a desenhar sem voltar a pedir a ficha. */
  section: { title: string; blocks: SheetBlock[] };
  /** Instante em que foi guardada, em ISO 8601. */
  saved_at: string;
}

/** Estado e acções das secções guardadas de uma variante. */
export interface UseSavedSectionsReturn {
  /** true depois da primeira leitura (com ou sem sucesso). */
  loaded: boolean;
  /** A leitura falhou: a lista não é fiável. */
  loadFailed: boolean;
  /** As secções guardadas, como vieram do servidor. */
  items: SavedSectionItem[];
  /** Diz se uma secção já está na lista. */
  isSaved: (ref: SectionRef) => boolean;
  /** Guarda uma secção por guardar, retira uma guardada; true se o pedido correu bem. */
  toggle: (ref: SectionRef) => Promise<boolean>;
  /** Retira pelo id (o cartão *Guardados*). */
  remove: (id: number) => Promise<boolean>;
  /** Chave de i18n do último erro, ou null. */
  error: string | null;
}

/** A chave que identifica uma secção: "unidade:competência:secção". */
export const sectionKey = (ref: SectionRef) => `${ref.unit_code}:${ref.skill}:${ref.section}`;
/** A mesma chave, a partir de um registo devolvido pelo servidor. */
const itemKey = (item: SavedSectionItem) =>
  sectionKey({ unit_code: item.unit_code, skill: item.skill, section: item.section_id });

/**
 * Lê a lista uma vez por variante e mantém-na. Guardar e retirar mudam a lista
 * antes da resposta e desfazem a mudança se o pedido falhar.
 *
 * @param variant Variante do inglês cujas secções são lidas.
 * @param enabled Com false, não faz a leitura.
 */
export function useSavedSections(variant: string, enabled = true): UseSavedSectionsReturn {
  const authFetch = useAuthFetch();
  const [items, setItems] = useState<SavedSectionItem[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // A lista mais recente, para guardar e retirar sem depender de um render.
  const itemsRef = useRef(items);
  useEffect(() => {
    itemsRef.current = items;
  }, [items]);

  useEffect(() => {
    if (!enabled || !variant) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await authFetch(`/api/practice/saved-sections/?variant=${encodeURIComponent(variant)}`);
        if (!res.ok) throw new Error(String(res.status));
        const data = (await res.json()) as { sections?: SavedSectionItem[] };
        if (!cancelled) {
          setItems(Array.isArray(data.sections) ? data.sections : []);
          setLoadFailed(false);
        }
      } catch {
        if (!cancelled) setLoadFailed(true);
      } finally {
        if (!cancelled) setLoaded(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [variant, enabled, authFetch]);

  const isSaved = useCallback((ref: SectionRef) => items.some((item) => itemKey(item) === sectionKey(ref)), [items]);

  const remove = useCallback(
    async (id: number) => {
      const before = itemsRef.current;
      setError(null);
      setItems(before.filter((item) => item.id !== id));
      try {
        const res = await authFetch(`/api/practice/saved-sections/${id}/`, { method: "DELETE" });
        // 404: já não estava guardada — o resultado é o mesmo.
        if (!res.ok && res.status !== 404) throw new Error(String(res.status));
        return true;
      } catch {
        setItems(before);
        setError("savedSectionRemoveFailed");
        return false;
      }
    },
    [authFetch],
  );

  const toggle = useCallback(
    async (ref: SectionRef) => {
      const existing = itemsRef.current.find((item) => itemKey(item) === sectionKey(ref));
      if (existing) return remove(existing.id);
      setError(null);
      // Um marcador provisório (id negativo) enquanto o pedido não volta.
      const placeholder: SavedSectionItem = {
        id: -Date.now(), unit_code: ref.unit_code, unit_title: "", unit_order: 0, level: "",
        skill: ref.skill, section_id: ref.section, section: { title: "", blocks: [] },
        saved_at: new Date().toISOString(),
      };
      setItems((prev) => [...prev, placeholder]);
      try {
        const res = await authFetch("/api/practice/saved-sections/", {
          method: "POST",
          json: { variant, unit_code: ref.unit_code, skill: ref.skill, section: ref.section },
        });
        if (!res.ok) throw new Error(String(res.status));
        const saved = (await res.json()) as SavedSectionItem;
        setItems((prev) => prev.map((item) => (item.id === placeholder.id ? saved : item)));
        return true;
      } catch {
        setItems((prev) => prev.filter((item) => item.id !== placeholder.id));
        setError("savedSectionSaveFailed");
        return false;
      }
    },
    [authFetch, remove, variant],
  );

  return { loaded, loadFailed, items, isSaved, toggle, remove, error };
}

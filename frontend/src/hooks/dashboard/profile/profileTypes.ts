/**
 * src/hooks/dashboard/profile/profileTypes.ts
 *
 * Tipos de perfil partilhados por useProfile.ts, useAvatarUpload.ts,
 * useInterests.ts e pelos hooks de settings/.
 */
import type { NativeLanguage } from "../../../context/OnboardingContext";
import type { SummaryReport } from "../../../lib/lessonScript";

/** Uma unidade concluída, na forma curta que a lista do perfil usa. */
export interface CompletedLesson {
  /** Código da unidade (ex.: "B1_U1"). */
  unit_code: string;
  /** Título da unidade. */
  title: string;
  /** Data ISO 8601 em que ficou concluída. */
  completed_at: string;
}

// Lições concluídas ao detalhe, com granularidade de step
// (progress.completed_steps agrupado por unidade), devolvidas a par de
// completed_lessons por api/selectors/account/auth.py:profile_response_build.
export interface CompletedUnitDetail {
  /** Código da unidade (ex.: "B1_U1"). */
  unit_code: string;
  /** Título da unidade. */
  unit_title: string;
  /** Posição da unidade dentro do nível. */
  unit_order: number;
  /** Nível CEFR da unidade. */
  level: string;
  /** true quando todos os steps da unidade estão feitos. */
  unit_completed: boolean;
  /** Data em que a unidade ficou completa; null enquanto faltarem steps. */
  completed_at: string | null;
  /** Os identificadores dos steps já concluídos. */
  steps: string[];
  /** Uma linha por lição concluída, com a data e o resumo que o aluno viu. */
  steps_detail: CompletedStepDetail[];
}

/** Um step concluído, com a data e o relatório que o aluno viu no fim. */
export interface CompletedStepDetail {
  /** Identificador do step dentro da unidade. */
  step_id: string;
  /** Data em que foi concluído; null quando o servidor não a registou. */
  completed_at: string | null;
  /** O relatório do fim do step (engine.summary_report), gravado pelo servidor ao concluir o step; null sem relatório. */
  report: SummaryReport | null;
}

/** O perfil do aluno, tal como GET /api/auth/me/ o devolve. */
export interface UserProfile {
  /** Primeiro nome. */
  first_name: string;
  /** Apelido. */
  last_name: string;
  /** Nome de utilizador, único na aplicação. */
  username: string;
  /** URL da fotografia; null quando não tem e se mostram as iniciais. */
  avatar: string | null;
  /**
   * Língua materna do aluno, escolhida no onboarding; null antes de a
   * escolher. É o destino do botão *Translate* das mensagens do bot, e por
   * isso nunca é inglês.
   */
  native_language: NativeLanguage | null;
  /**
   * Língua em que a interface é apresentada; null antes de a conta a ter.
   * Independente da materna: quem responde *Keep English* no primeiro passo
   * fica com esta em inglês e a materna na sua língua.
   */
  ui_language: NativeLanguage | null;
  /** Os slugs dos interesses escolhidos. */
  interests: string[];
  /** Nível CEFR actual do aluno. */
  cefr_level: string;
  /** Data de criação da conta; null quando o servidor não a envia. */
  date_joined: string | null;
  /** Total de palavras guardadas no banco de vocabulário. */
  total_words: number;
  /** Dias seguidos de estudo até hoje. */
  day_streak: number;
  // Recorde de dias seguidos, ao lado de day_streak (a sequência actual).
  longest_streak: number;
  /** As unidades concluídas, na forma curta. */
  completed_lessons: CompletedLesson[];
  /** As mesmas unidades ao detalhe, com os steps e os relatórios. */
  completed_units_detail: CompletedUnitDetail[];
  /** true depois de o aluno aceitar os termos. */
  terms_accepted: boolean;
  /** true com a verificação em dois passos activa. */
  two_factor_enabled: boolean;
}

/** Um interesse do catálogo, como o servidor o envia. */
export interface InterestOption {
  /** Identificador do interesse, usado para traduzir o nome. */
  slug: string;
  /** Nome em inglês, usado quando o slug não tem tradução. */
  label: string;
  /** Nome do ícone a desenhar ao lado. */
  icon: string;
}

/**
 * src/pages/auth/CaptchaField.tsx
 *
 * O desafio do hCaptcha dos formulários de entrar, criar conta e recuperar a
 * password.
 *
 * O componente do hCaptcha vem num pedaço à parte e só é montado com `armed`
 * a true, o que os três formulários fazem ao primeiro foco num dos seus
 * campos. É o pacote `@hcaptcha/react-hcaptcha` que vai buscar o script a
 * hcaptcha.com, por isso nada disso parte antes desse momento.
 *
 * Nenhum dos três botões de submissão funciona sem o desafio resolvido, por
 * isso quem chega ao fim do formulário passa sempre pelo foco que o monta.
 *
 * Com `armed` a false não é desenhado elemento nenhum, e o formulário não tem
 * espaço vazio à espera do desafio. O botão de submissão desce quando o
 * desafio aparece, que é enquanto a pessoa está a escrever no primeiro campo,
 * e não volta a mexer-se depois disso.
 */
import { Suspense, lazy } from "react";
import { hcaptchaLanguage } from "../../lib/hcaptchaLanguage";

/** O componente do hCaptcha, carregado quando o desafio é montado. */
const HCaptcha = lazy(() => import("@hcaptcha/react-hcaptcha"));

/**
 * Altura do widget do hCaptcha, em píxeis, aplicada ao contentor que o
 * segura. O tamanho do widget é fixo e não se ajusta por configuração: no
 * tamanho `normal`, que é o usado aqui, são 303x78.
 *
 * O widget chega em três passos — o pedaço de código desce, o componente
 * monta-se com a caixa ainda vazia, e o script de hcaptcha.com desenha o
 * iframe. Sem uma altura mínima o contentor encolhia entre o segundo e o
 * terceiro, fazendo o formulário subir e voltar a descer.
 */
const CAPTCHA_HEIGHT = 78;

/**
 * Chave pública do hCaptcha; a de teste do hCaptcha quando o .env não a
 * define.
 */
const HCAPTCHA_SITEKEY =
  import.meta.env.VITE_HCAPTCHA_SITEKEY ?? "10000000-ffff-ffff-ffff-000000000001";

/** Props do `CaptchaField`. */
interface CaptchaFieldProps {
  /** Língua da interface; decide a língua do desafio. */
  lang: string;
  /** A true monta o desafio; a false não desenha nada. */
  armed: boolean;
  /** Recebe o token quando o desafio é resolvido, e `null` quando expira. */
  onToken: (token: string | null) => void;
}

/**
 * Desenha o desafio, ou nada enquanto `armed` for false.
 *
 * O `key={lang}` monta o widget de novo quando a língua muda: o
 * `languageOverride` só é lido no arranque dele.
 */
export const CaptchaField: React.FC<CaptchaFieldProps> = ({
  lang,
  armed,
  onToken,
}) => {
  if (!armed) return null;

  return (
    <div className="captcha-scroll">
      {/* A altura mínima vive aqui, por dentro do py-2 do contentor de fora:
          este elemento existe desde o primeiro render e não é substituído em
          nenhum dos passos do carregamento, por isso o espaço do widget é
          ocupado de uma vez só e o formulário mexe-se uma vez só. */}
      <div style={{ minHeight: CAPTCHA_HEIGHT }}>
        <Suspense fallback={null}>
          <HCaptcha
            key={lang}
            languageOverride={hcaptchaLanguage(lang)}
            sitekey={HCAPTCHA_SITEKEY}
            theme="dark"
            onVerify={(token: string) => onToken(token)}
            onExpire={() => onToken(null)}
          />
        </Suspense>
      </div>
    </div>
  );
};

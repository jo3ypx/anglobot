/**
 * src/App.tsx
 *
 * O router da aplicação: monta os providers globais, declara todas as rotas e
 * separa-as em públicas (PublicRoute) e protegidas (ProtectedRoute). Também
 * monta as peças que vivem uma só vez dentro do router — o relógio de estudo,
 * a região dos avisos e o bloqueador do botão back.
 */
import React, { Suspense, lazy, useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";

// A autenticação vive toda em AuthHome.tsx: "/", "/login", "/register",
// "/pass-recovery", "/password-reset/:token" e "/email-verify/:token" montam o
// mesmo componente, que abre o modal certo consoante a rota
// (PasswordRecoveryModal.tsx, EmailVerifyModal.tsx).
//
// É a única página importada de forma normal: é a primeira que qualquer
// visitante vê, e num pedaço à parte custava-lhe uma ida à rede antes do
// primeiro ecrã.
import AuthHome from "./pages/auth/AuthHome";

import { MotionConfig } from "framer-motion";
import { StudyClock } from "./components/study/StudyClock";
import { ConnectionBanner } from "./components/common/ConnectionBanner";
import { DocumentTitle, SkipLink } from "./components/common/DocumentTitle";

import ProtectedRoute from "./components/auth/ProtectedRoute";
import { RouteLoader } from "./components/common/RouteLoader";
import PublicRoute from "./components/auth/PublicRoute";
import MeshBackground from "./components/common/MeshBackground";
import { RouteErrorBoundary } from "./components/common/RouteErrorBoundary";
import PageBorderFrame from "./components/common/PageBorderFrame";

import { AuthProvider } from "./context/AuthContext";

// ─── PÁGINAS EM PEDAÇOS SEPARADOS ─────────────────────────────────────────────
// Tudo o que está atrás de uma sessão iniciada é carregado quando a sua rota
// é aberta, e não no primeiro pedido: o motor dos exames, o Progress Check, o
// banco do Practice, o roadmap e o perfil não são desenhados em "/".
//
// Os pedaços não desaparecem a meio de uma prova: o vite.config.ts põe todos
// os .js na pré-cache do service worker e usa registerType "prompt", por isso
// uma versão nova instala e fica em espera em vez de tomar conta das páginas
// abertas.
/**
 * Uma página num pedaço à parte, com os textos da aplicação carregados antes
 * dela.
 *
 * O i18n/appTranslations.ts entrega ao translations.ts as chaves do roadmap,
 * do perfil, do Practice e das provas. Esperar por ele aqui é o que garante
 * que a página só é montada com as chaves já registadas, e nunca desenha o
 * nome cru de uma delas.
 *
 * @param load O `import()` do módulo da página.
 */
function appPage<P extends object>(
  load: () => Promise<{ default: React.ComponentType<P> }>,
): React.LazyExoticComponent<React.ComponentType<P>> {
  return lazy(async () => {
    // Os dois `import()` partem antes de qualquer `await`, por isso descem em
    // paralelo. O dos textos já partiu no arranque (lib/pageChunks.ts) e aqui
    // costuma estar resolvido.
    const texts = loadAppTexts();
    const page = await load();
    await texts;
    return page;
  });
}

// As páginas da configuração inicial usam só textos comuns e de onboarding,
// que já viajam no pedaço inicial: não precisam do appPage.
const OnboardingLayout = lazy(() => import("./pages/onboarding/OnboardingLayout"));
const NativeLanguage = lazy(() => import("./pages/onboarding/NativeLanguage"));
const AvatarName = lazy(() => import("./pages/onboarding/AvatarName"));
const EnglishVariant = lazy(() => import("./pages/onboarding/EnglishVariant"));
const Interests = lazy(() => import("./pages/onboarding/Interests"));
const VoiceSelection = lazy(() => import("./pages/onboarding/VoiceSelection"));

const Dashboard = appPage(loadDashboard);
const Lessons = appPage(loadLessons);
const Profile = appPage(loadProfile);

const Practice = appPage(loadPractice);
const WordOfTheDay = appPage(loadWordOfTheDay);
const Saved = appPage(loadSaved);
const Suggestions = appPage(loadSuggestions);
const PracticeSkill = appPage(loadPracticeSkill);

const ChatInterface = appPage(loadChatInterface);
// A porta de entrada das conversas também é um pedaço à parte: um `import`
// normal trazia o ChatBlockedModal e as suas chaves para o pedaço inicial.
const ChatEntryGate = appPage(
  async () => ({ default: (await loadChatEntryGate()).ChatEntryGate }),
);

import {
  loadAppTexts,
  loadChatEntryGate,
  loadChatInterface,
  loadDashboard,
  loadLessons,
  loadPractice,
  loadPracticeSkill,
  loadProfile,
  loadSaved,
  loadSuggestions,
  loadWordOfTheDay,
} from "./lib/pageChunks";
import { fillHistoryBuffer } from "./lib/historyBuffer";
import { stopAllAudio } from "./lib/audioBus";
import { FIRST_ONBOARDING_STEP } from "./lib/onboardingSteps";

// ─── GLOBAL BACK BLOCKER ──────────────────────────────────────────────────────
// Bloqueia o botão back do browser em TODAS as páginas.
// A navegação é feita exclusivamente pela interface da aplicação.

/** Enche o histórico de entradas de amortecimento, a cada mudança de página. */
const GlobalBackBlocker: React.FC = () => {
  const location = useLocation();
  // O colchão volta a encher-se a cada endereço novo, e não só a cada caminho
  // novo. Há navegações que mudam apenas a parte a seguir ao `?` — a
  // confirmação do endereço de email manda para `/register?resend=1` — e com a
  // dependência só no caminho essas não enchiam nada: quem seguisse uma ligação
  // do email e continuasse dali saía da aplicação com o botão de voltar atrás.
  const currentUrl = `${location.pathname}${location.search}${location.hash}`;

  useEffect(() => {
    // As entradas de amortecimento reaproveitam o location.state actual (já no
    // formato do React Router): um popstate reconstrói a location com o mesmo
    // state da entrada real.
    fillHistoryBuffer();

    const handlePop = () => fillHistoryBuffer();
    // O `pageshow` com `persisted` é o regresso pela cache de retrocesso do
    // browser: a página volta tal como estava, com o colchão gasto, e sem
    // isto o toque seguinte no botão de voltar atrás saía mesmo.
    const handlePageShow = (event: PageTransitionEvent) => {
      if (event.persisted) fillHistoryBuffer();
    };
    window.addEventListener("popstate", handlePop);
    window.addEventListener("pageshow", handlePageShow);
    return () => {
      window.removeEventListener("popstate", handlePop);
      window.removeEventListener("pageshow", handlePageShow);
    };
  }, [currentUrl]);

  return null;
};

// ─── SILÊNCIO AO MUDAR DE PÁGINA ──────────────────────────────────────────────
// Mudar de página pára o áudio que esteja a tocar (lib/audioBus.ts): sair de
// uma lição, de um exercício ou de um modal não deixa som a tocar por trás.

/** Cala o áudio a cada mudança de página e ao sair da aplicação. */
const AudioStopOnNavigate: React.FC = () => {
  const location = useLocation();

  useEffect(() => {
    stopAllAudio();
  }, [location.pathname]);

  useEffect(() => stopAllAudio, []);

  return null;
};

// ─── PLACEMENT GUARD ──────────────────────────────────────────────────────────
// A página do teste de nivelamento vive fora do OnboardingProvider: o que os
// cinco passos recolheram viaja no sessionStorage, sob a chave
// `anglobot_onboarding`, e é de lá que a gravação final o lê. Sem essa chave
// não há nada para gravar no fim, e a guarda devolve o aluno ao primeiro passo.
//
// Duas coisas aqui foram escritas de outra maneira, e a razão é um defeito
// observado: um F5 a meio do teste devolvia sempre ao primeiro passo **com a
// chave presente**, e daí em diante não se voltava a entrar no teste.
//
//  1. A decisão deixou de ser um retrato único tirado no primeiro render. Um
//     `useState` com função lê o armazenamento uma só vez, e uma leitura que
//     falhe nesse instante fica a valer para sempre. Agora, não encontrando a
//     chave, volta a olhar algumas vezes antes de desistir.
//  2. A saída deixou de ser `window.location.replace`. Um recarregamento
//     completo deita fora a árvore React e o token em memória, e era o que
//     tornava o regresso impossível; `<Navigate>` muda de rota dentro da
//     aplicação, e o aluno recomeça a configuração com a sessão intacta.
//
// O aviso em desenvolvimento diz o que a guarda viu de cada vez. Se a chave
// aparecer numa das releituras, a causa é a leitura inicial; se nunca
// aparecer, foi apagada, e o único candidato é o `sessionStorage.clear()` do
// ramo recusado do refresh (context/AuthContext.tsx).

/** Quantas vezes se volta a procurar a chave antes de desistir. */
const PLACEMENT_KEY_RETRIES = 3;
/** Espera entre releituras da chave, em ms. */
const PLACEMENT_KEY_RETRY_MS = 120;

/** true quando a chave do onboarding está no sessionStorage. */
function hasOnboardingSnapshot(): boolean {
  try {
    return !!sessionStorage.getItem("anglobot_onboarding");
  } catch {
    return false;
  }
}

const PlacementGuard: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [state, setState] = useState<"found" | "looking" | "missing">(() =>
    hasOnboardingSnapshot() ? "found" : "looking",
  );

  useEffect(() => {
    if (state !== "looking") return;

    let attempt = 0;
    const timer = setInterval(() => {
      attempt += 1;
      if (hasOnboardingSnapshot()) {
        if (import.meta.env.DEV) {
          console.warn(
            `[PlacementGuard] a chave do onboarding só apareceu à ${attempt}.ª releitura — a leitura inicial chegou cedo de mais.`,
          );
        }
        clearInterval(timer);
        setState("found");
        return;
      }
      if (attempt >= PLACEMENT_KEY_RETRIES) {
        if (import.meta.env.DEV) {
          console.warn(
            "[PlacementGuard] a chave do onboarding não está no sessionStorage depois de " +
              `${PLACEMENT_KEY_RETRIES} releituras — foi apagada, e não é uma corrida de leitura.`,
          );
        }
        clearInterval(timer);
        setState("missing");
      }
    }, PLACEMENT_KEY_RETRY_MS);

    return () => clearInterval(timer);
  }, [state]);

  // Enquanto procura, não desenha nada: são poucas centenas de milissegundos,
  // e desenhar o teste para o tirar logo a seguir era pior.
  if (state === "looking") return null;
  if (state === "missing") {
    return <Navigate to={`/onboarding/${FIRST_ONBOARDING_STEP}`} replace />;
  }

  return <>{children}</>;
};

/** A aplicação: providers, router e as rotas de todas as áreas. */
const App: React.FC = () => {
  // reducedMotion="user": com *reduzir movimento* ligado no sistema, as
  // animações do framer-motion só desvanecem, sem deslocação.
  return (
    <MotionConfig reducedMotion="user">
    <AuthProvider>
      <BrowserRouter>
        <SkipLink />
        <DocumentTitle />
        <GlobalBackBlocker />
        <StudyClock />
        <ConnectionBanner />
        <AudioStopOnNavigate />
        {/* A barreira apanha o pedaço de código de uma página que não chegue
            — sem rede, o `import()` de um lazy rejeita e lança durante o
            render — e mostra uma mensagem em vez de deixar o ecrã em branco.
            Fica por fora do Suspense para apanhar também o que falhe ao
            montar a página já carregada. */}
        <RouteErrorBoundary>
        {/* O mesmo ecrã que as guardas desenham enquanto decidem
            (components/common/RouteLoader.tsx). Um `fallback` diferente do
            delas fazia piscar a cada troca entre decidir e carregar código. */}
        <Suspense fallback={<RouteLoader />}>
        <Routes>
          {/* Rotas públicas — redireccionam para dashboard se já autenticado */}
          <Route element={<PublicRoute />}>
            <Route path="/" element={<AuthHome />} />
            <Route path="/login" element={<AuthHome />} />
            <Route path="/register" element={<AuthHome />} />
            <Route path="/pass-recovery" element={<AuthHome />} />
          </Route>

          {/* As duas rotas que vêm de uma ligação recebida por email ficam
              fora de <PublicRoute/>: têm de funcionar com e sem sessão
              activa.

              A da reposição de password também: dentro de <PublicRoute/>, com
              sessão aberta a guarda manda a pessoa para o percurso e a ligação
              do email não abre. Quem a segue tem-na na sua caixa de correio, é
              a conta dela, e a reposição termina todas as sessões de qualquer
              maneira (end_all_sessions), por isso não há nada a proteger em
              fechar-lhe a porta. */}
          <Route path="/email-verify/:token" element={<AuthHome />} />
          <Route path="/password-reset/:token" element={<AuthHome />} />

          {/* Rotas protegidas — requerem autenticação */}
          <Route element={<ProtectedRoute />}>
            {/* Onboarding: o OnboardingLayout só o deixa avançar com o email verificado. */}
            <Route path="/onboarding" element={<OnboardingLayout />}>
              <Route
                index
                element={<Navigate to={FIRST_ONBOARDING_STEP} replace />}
              />
              {/* A ordem destes cinco é a do ONBOARDING_STEPS
                  (lib/onboardingSteps.ts), que é de onde a barra de progresso
                  e o tipo do resetStep a lêem. Os caminhos ficam escritos aqui
                  porque cada um traz a sua página carregada com React.lazy;
                  quem os prende à lista é src/tests/onboardingSteps.test.ts. */}
              <Route path="native-language" element={<NativeLanguage />} />
              <Route path="avatar-name" element={<AvatarName />} />
              <Route path="english-variant" element={<EnglishVariant />} />
              <Route path="voice-selection" element={<VoiceSelection />} />
              <Route path="interests" element={<Interests />} />
            </Route>

            {/* Teste de nivelamento adaptativo, feito uma vez no fim do onboarding. */}
            {/* O PlacementGuard exige a chave das escolhas do onboarding no
                sessionStorage e, sem ela, devolve o aluno ao primeiro passo.
                Não trava o recarregamento: a chave sobrevive-lhe, e um F5
                aqui perde a tentativa em curso e começa outra. */}
            <Route
              path="/onboarding/placement"
              element={
                <PlacementGuard>
                  <MeshBackground>
                    <ChatInterface isAssessmentMode purpose="placement" />
                  </MeshBackground>
                </PlacementGuard>
              }
            />

            {/* Um step de uma lição de uma unidade. */}
            <Route
              path="/lesson/:unitId/:stepId"
              element={
                <MeshBackground>
                  <ChatEntryGate activity="lesson">
                    <ChatInterface purpose="lesson" />
                  </ChatEntryGate>
                </MeshBackground>
              }
            />

            {/* O Progress Check de uma unidade. */}
            <Route
              path="/progress-check/:unitId"
              element={
                <MeshBackground>
                  <ChatEntryGate activity="progress_check">
                    <ChatInterface purpose="progress_check" />
                  </ChatEntryGate>
                </MeshBackground>
              }
            />

            {/* O exame de um nível, em modo de exame. */}
            <Route
              path="/level-exam/:level"
              element={
                <MeshBackground>
                  <ChatEntryGate activity="level_exam">
                    <ChatInterface purpose="level_exam" examMode />
                  </ChatEntryGate>
                </MeshBackground>
              }
            />

            {/* Conversa livre com o bot. */}
            <Route
              path="/practice/free-talk"
              element={
                <MeshBackground>
                  <ChatEntryGate activity="free-talk">
                    <ChatInterface purpose="free-talk" />
                  </ChatEntryGate>
                </MeshBackground>
              }
            />

            {/* Aula de exercícios de um cartão do Practice (?exerciseId= numa sugestão). */}
            <Route
              path="/practice/:skill/exercises"
              element={
                <MeshBackground>
                  <ChatEntryGate activity="practice-bank">
                    <ChatInterface purpose="practice-bank" />
                  </ChatEntryGate>
                </MeshBackground>
              }
            />

            {/* Dashboard e os seus separadores, desenhados dentro do Outlet do Dashboard. */}
            <Route path="/dashboard" element={<Dashboard />}>
              <Route index element={<Navigate to="lessons" replace />} />
              <Route path="lessons" element={<Lessons />} />
              <Route path="practice">
                <Route index element={<Practice />} />
                <Route path="free-talk" element={<Practice />} />
              </Route>
              <Route path="profile" element={<Profile />} />
            </Route>

            {/* Páginas dos cartões do Practice, cada uma com a sua rota. */}
            {/* Estas rotas vivem fora do Outlet de Dashboard.tsx (sem
                Sidebar), por isso a moldura da página é aplicada aqui, uma vez
                por rota. */}
            <Route
              path="/dashboard/practice/suggestions"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <Suggestions />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/word-of-the-day"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <WordOfTheDay />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/saved"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <Saved />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/vocabulary"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="vocabulary" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/grammar"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="grammar" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/writing"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="writing" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/speaking"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="speaking" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/listening"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="listening" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
            <Route
              path="/dashboard/practice/reading"
              element={
                <MeshBackground>
                  <PageBorderFrame>
                    <PracticeSkill skill="reading" />
                  </PageBorderFrame>
                </MeshBackground>
              }
            />
          </Route>
          {/* fim ProtectedRoute */}
          {/* /onboarding/assessment aponta para o placement. */}
          <Route
            path="/onboarding/assessment"
            element={<Navigate to="/onboarding/placement" replace />}
          />

          {/* Catch-all: caminhos desconhecidos vão para "/" (AuthHome). */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
        </RouteErrorBoundary>
      </BrowserRouter>
    </AuthProvider>
    </MotionConfig>
  );
};

export default App;

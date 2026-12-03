/**
 * frontend/vite.config.ts
 *
 * Configuração do Vite: compilador do React, Tailwind, o alias `@` para
 * `src/`, o service worker do PWA (manifesto, ícones e regras de cache) e a
 * regra que mantém as bandeiras fora do CSS. Em desenvolvimento, encaminha
 * `/api`, `/media`, `/roadmap-media` e `/exam-media` para o Django em
 * http://127.0.0.1:8000.
 */
import path from "path";
import { defineConfig } from "vite";
import react, { reactCompilerPreset } from "@vitejs/plugin-react";
import babel from "@rolldown/plugin-babel";
import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    babel({ presets: [reactCompilerPreset()] }),
    VitePWA({
      /**
       * "prompt" e não "autoUpdate": com "autoUpdate" o plugin escreve
       * `skipWaiting()` e `clientsClaim()` no service worker, e uma versão
       * nova toma conta das páginas abertas no momento em que acaba de
       * instalar. Os pedaços de código antigos saem da pré-cache nesse
       * instante, e um ecrã que só os peça mais à frente — um módulo do exame
       * que ainda não foi aberto — fica sem eles a meio da prova.
       *
       * Com "prompt", a versão nova instala e fica em espera: só passa a
       * activa quando todos os separadores da aplicação fecharem. O
       * registerSW.js que o plugin injecta regista o service worker e não faz
       * mais nada, por isso não é preciso interface nenhuma para isto.
       */
      registerType: "prompt",
      // Sem `includeAssets`: os ícones em public/ (favicon.ico,
      // icon-192.png, icon-512.png) já entram na pré-cache pelo
      // workbox.globPatterns abaixo.
      //
      // `includeManifestIcons: false` pelo mesmo motivo: por omissão o plugin
      // acrescenta à pré-cache os ícones declarados no manifesto, e como esses
      // são os mesmos de public/, o icon-192.png e o icon-512.png apareciam
      // duas vezes na lista.
      includeManifestIcons: false,
      manifest: {
        // O `id` fixa a identidade da aplicação instalada. Sem ele o browser
        // usa o `start_url`, e mudar o `start_url` numa versão seguinte conta
        // como uma aplicação diferente: quem já a tinha instalada ficava com
        // duas.
        id: "/",
        name: "AngloBot – Your English Tutor, 24/7",
        short_name: "AngloBot",
        description: "AI-powered English learning app",
        theme_color: "#0f0f0f",
        background_color: "#0f0f0f",
        display: "standalone",
        orientation: "portrait",
        scope: "/",
        start_url: "/",
        // Três entradas distintas: o ícone de 192, o de 512 e a versão
        // recortável. A entrada de 512 estava repetida — uma vez sem
        // `purpose` e outra com `purpose: "maskable any"` — e o "any" da
        // segunda tornava a primeira redundante.
        icons: [
          {
            src: "icon-192.png",
            sizes: "192x192",
            type: "image/png",
            purpose: "any",
          },
          {
            src: "icon-512.png",
            sizes: "512x512",
            type: "image/png",
            purpose: "any",
          },
          {
            src: "icon-512.png",
            sizes: "512x512",
            type: "image/png",
            purpose: "maskable",
          },
        ],
        categories: ["education"],
        lang: "en",
      },
      workbox: {
        // Cache das páginas e assets principais
        globPatterns: ["**/*.{js,css,html,ico,png,svg,woff2}"],
        // As bandeiras do pacote flag-icons (as únicas SVG em assets/) são
        // centenas de ficheiros: ficam fora da pré-cache e entram na cache
        // quando aparecem (regra CacheFirst abaixo).
        globIgnores: ["**/node_modules/**", "assets/*.svg"],

        // Explícitos por serem o ponto onde o "prompt" acima se cumpre: o
        // service worker novo instala e espera, e não toma conta de nenhuma
        // página já aberta.
        skipWaiting: false,
        clientsClaim: false,

        /**
         * O workbox responde a **todos** os pedidos de navegação com o
         * index.html da aplicação React. Django e React partilham a mesma
         * origem, por isso, com o service worker instalado, escrever
         * /admin/ na barra de endereços devolvia o index.html do React em
         * vez do backoffice — e o mesmo para o painel de indicadores e para
         * as views que entregam media. A lista abaixo é o que fica de fora
         * da regra e vai ao servidor.
         *
         * As rotas da aplicação não precisam de aparecer aqui: o que não
         * está nesta lista continua a cair no index.html, que é o que uma
         * SPA precisa.
         */
        navigateFallbackDenylist: [
          /^\/admin/,
          /^\/api\//,
          /^\/static\//,
          /^\/media\//,
          /^\/exam-media\//,
          /^\/roadmap-media\//,
        ],

        runtimeCaching: [
          {
            urlPattern: /\/assets\/[^/]+\.svg$/,
            handler: "CacheFirst",
            options: {
              cacheName: "flag-cache",
              expiration: { maxEntries: 100 },
            },
          },
          {
            /**
             * Imagens e áudios das lições, do Practice e do Progress Check,
             * servidos pela view de /roadmap-media/. São conteúdo de estudo:
             * repetem-se de sessão para sessão e não mudam.
             *
             * /exam-media/ **não** entra aqui de propósito. O áudio do exame
             * de nível ficaria uma semana no disco do aluno, acessível fora
             * da aplicação, o que contraria o resto das protecções da prova
             * (ecrã inteiro, bloqueio de teclas e de clique direito). O
             * exame pede o áudio ao servidor de cada vez.
             */
            urlPattern: /\/roadmap-media\//,
            handler: "CacheFirst",
            options: {
              cacheName: "roadmap-media-cache",
              expiration: {
                maxEntries: 100,
                maxAgeSeconds: 60 * 60 * 24 * 7, // 1 semana
              },
            },
          },
        ],

        /**
         * Não há regra para /api/. A que aqui estava guardava as respostas
         * autenticadas numa cache indexada só pelo URL: o cabeçalho de
         * autorização não entra na chave. Num computador partilhado, a conta
         * seguinte pedia o mesmo URL e recebia a resposta da anterior, e o
         * fim da sessão não limpava nada. Somava-se a isso o percurso, as
         * notas e a disponibilidade das provas poderem chegar com até uma
         * hora de atraso. A aplicação passa a falar sempre com o servidor.
         */
      },
      devOptions: {
        enabled: false, // Desactivar em desenvolvimento para evitar conflitos
      },
    }),
  ],
  build: {
    /**
     * Um ficheiro pequeno é embutido no código que o refere; um grande sai
     * como ficheiro à parte. Os SVG do pacote `flag-icons` são a excepção:
     * são 542 (271 bandeiras em 4:3 e em 1:1) e quase todos ficam abaixo do
     * limite, por isso eram embutidos no CSS em base64 — o que obrigava
     * todos os utilizadores a descarregar todas as bandeiras, vistas ou
     * não, no primeiro pedido. Como ficheiros à parte, o browser pede só as
     * que aparecem no ecrã, e a regra CacheFirst de `assets/*.svg` do
     * workbox (acima) guarda-as depois de aparecerem.
     */
    assetsInlineLimit: (filePath: string) =>
      filePath.includes("flag-icons") ? false : undefined,
  },
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, './src'),
    },
  },
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,
      },
      "/media": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,
      },
      // Media servida por views próprias do Django (config/urls.py): áudios e
      // imagens das lições, do Practice e do Progress Check, e do exame. Sem
      // estas entradas o Vite responde com o index.html, e as imagens e os
      // áudios falham em silêncio.
      "/roadmap-media": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,
      },
      "/exam-media": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,
      },
    },
  },
});

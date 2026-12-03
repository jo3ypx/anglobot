/**
 * src/main.tsx
 *
 * Ponto de entrada do bundle: monta a aplicação (App.tsx) na div `#root` do
 * index.html e carrega a folha de estilos global.
 */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./global.css";
import App from "./App.tsx";

// O `!` diz ao TypeScript que a div existe: está escrita no index.html, e se
// faltasse a aplicação não tinha onde arrancar.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

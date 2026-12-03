/*
api/static/admin/anglobot-admin.js

Duas coisas na barra lateral do admin, e mais nada. Carregado por
api/templates/admin/base_site.html com `defer`.

A navegação funciona sem este ficheiro: os grupos são <details>, que abrem e
fecham sozinhos, e a barra vem aberta do servidor. O que se perde sem ele é a
memória de que grupos ficaram abertos e o botão de fechar a barra em ecrãs
estreitos — nunca o acesso a um destino.

1. MEMÓRIA DOS GRUPOS
   O servidor abre o grupo da página que se está a ver e fecha os outros. Quem
   quiser mais grupos abertos abre-os, e eles ficam assim de página para
   página. Guardado em localStorage por `data-nav-group`, que é o app_label do
   grupo (ver api/admin.py:grouped_app_list) e não muda com o título.

2. A BARRA EM ECRÃS ESTREITOS
   Abaixo de 1024 px a barra deixa de estar ao lado e passa a uma faixa no
   topo. Aberta, ocupa o ecrã todo antes de se chegar ao conteúdo, por isso
   começa fechada e abre-se pelo botão. O botão existe no HTML mas vem com o
   atributo `hidden`, tirado aqui: sem JavaScript ele não faria nada, e um
   botão que não faz nada é pior do que não ter botão.
*/
(function () {
  "use strict";

  var CHAVE = "anglobot-admin-nav";
  var ESTREITO = window.matchMedia("(max-width: 1024px)");

  /* ── 1. Memória dos grupos ─────────────────────────────────────────────── */

  var grupos = Array.prototype.slice.call(
    document.querySelectorAll("#ab-sidebar details[data-nav-group]")
  );

  /** Lê os grupos guardados. Devolve null quando não há nada guardado. */
  function lerGuardados() {
    try {
      var bruto = window.localStorage.getItem(CHAVE);
      return bruto ? JSON.parse(bruto) : null;
    } catch (e) {
      // localStorage desligado ou cheio, ou valor corrompido: a barra segue
      // com o que o servidor decidiu.
      return null;
    }
  }

  /** Guarda os nomes dos grupos que estão abertos. */
  function guardar() {
    try {
      var abertos = grupos
        .filter(function (d) { return d.open; })
        .map(function (d) { return d.getAttribute("data-nav-group"); });
      window.localStorage.setItem(CHAVE, JSON.stringify(abertos));
    } catch (e) {
      // Nada a fazer: perde-se a memória, não a navegação.
    }
  }

  var guardados = lerGuardados();
  if (guardados) {
    grupos.forEach(function (detalhe) {
      // O grupo da página actual fica sempre aberto, esteja ou não na lista
      // guardada: é onde a pessoa está.
      if (detalhe.open) return;
      if (guardados.indexOf(detalhe.getAttribute("data-nav-group")) !== -1) {
        detalhe.open = true;
      }
    });
  }

  grupos.forEach(function (detalhe) {
    detalhe.addEventListener("toggle", guardar);
  });

  /* ── 2. A barra em ecrãs estreitos ─────────────────────────────────────── */

  var botao = document.getElementById("ab-nav-toggle");
  var painel = document.getElementById("ab-sidebar-scroll");
  var conta = document.querySelector("#ab-sidebar .ab-sidebar-account");

  if (!botao || !painel) return;

  /**
   * Abre ou fecha a barra.
   *
   * O `hidden` tira as ligações da ordem de tabulação e do leitor de ecrã, que
   * é o que um `display: none` por classe não faria sozinho. Em ecrã largo o
   * CSS volta a mostrar o painel mesmo com o atributo posto, para o estado de
   * ecrã estreito não ficar a valer depois de a janela crescer.
   */
  function mostrar(aberta) {
    botao.setAttribute("aria-expanded", aberta ? "true" : "false");
    painel.hidden = !aberta;
    if (conta) conta.hidden = !aberta;
  }

  botao.addEventListener("click", function () {
    mostrar(botao.getAttribute("aria-expanded") !== "true");
  });

  /** Ajusta o botão e a barra ao tamanho da janela. */
  function aoMudarDeLargura() {
    if (ESTREITO.matches) {
      botao.hidden = false;
      mostrar(false);
    } else {
      botao.hidden = true;
      mostrar(true);
    }
  }

  aoMudarDeLargura();
  ESTREITO.addEventListener("change", aoMudarDeLargura);

  // Num ecrã estreito, seguir um destino fecha a barra: a página nova chega
  // com a barra fechada de qualquer forma, e assim o clique não deixa o
  // conteúdo escondido enquanto a página carrega.
  painel.addEventListener("click", function (evento) {
    if (ESTREITO.matches && evento.target.closest("a")) mostrar(false);
  });
})();

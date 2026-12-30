class CatalogoUI {
  constructor() {
    this.formulario = document.querySelector("#filter-form");
    this.busca = document.querySelector("#search-input");
    this.cidade = document.querySelector("#city-filter");
    this.grade = document.querySelector("#catalog-grid");
    this.contagem = document.querySelector("#result-count");
    this.mensagem = document.querySelector("#catalog-message");
    this.timerBusca = null;
  }

  iniciar() {
    this.formulario.addEventListener("submit", (evento) => {
      evento.preventDefault();
      this.atualizar();
    });
    this.busca.addEventListener("input", () => {
      window.clearTimeout(this.timerBusca);
      this.timerBusca = window.setTimeout(() => this.atualizar(), 220);
    });
    this.cidade.addEventListener("change", () => this.atualizar());
    document.querySelector("#clear-filters").addEventListener("click", () => {
      this.busca.value = "";
      this.cidade.value = "";
      this.atualizar();
      this.busca.focus();
    });
    this.configurarMenu();
  }

  async atualizar() {
    const parametros = new URLSearchParams({ q: this.busca.value, cidade: this.cidade.value });
    this.grade.setAttribute("aria-busy", "true");
    this.mensagem.hidden = true;
    try {
      const resposta = await fetch(`/api/concursos?${parametros.toString()}`);
      if (!resposta.ok) throw new Error("Não foi possível carregar o catálogo.");
      const concursos = await resposta.json();
      this.renderizar(concursos);
    } catch {
      this.mensagem.textContent = "Não foi possível carregar os materiais agora. Tente novamente.";
      this.mensagem.hidden = false;
    } finally {
      this.grade.setAttribute("aria-busy", "false");
    }
  }

  renderizar(concursos) {
    this.grade.replaceChildren(...concursos.map((concurso) => this.criarCard(concurso)));
    this.contagem.textContent = concursos.length;
    if (concursos.length === 0) {
      this.mensagem.textContent = "Nenhum material encontrado. Experimente outros termos ou limpe os filtros.";
      this.mensagem.hidden = false;
    }
  }

  criarCard(concurso) {
    const card = document.createElement("article");
    card.className = "contest-card";
    const preco = Number(concurso.preco).toFixed(2).replace(".", ",");
    card.innerHTML = `
      <div class="card-topline"><span class="card-category">${this.texto(concurso.estado)} <span>·</span> MATERIAL EM PDF</span><span class="card-arrow" aria-hidden="true">↗</span></div>
      <div class="card-content"><p class="card-city">${this.texto(concurso.cidade)} — ${this.texto(concurso.estado)}</p><h3>${this.texto(concurso.nome)}</h3><p class="card-role">${this.texto(concurso.cargo)}</p></div>
      <div class="card-bottom"><span class="status-pill"><span></span>${this.texto(concurso.status)}</span><div class="card-purchase"><span class="price"><small>R$</small> ${preco}</span><a class="buy-button" href="/materiais/${concurso.id}">Ver material <span aria-hidden="true">↗</span></a></div></div>`;
    return card;
  }

  texto(valor) {
    const elemento = document.createElement("span");
    elemento.textContent = valor;
    return elemento.innerHTML;
  }

  configurarMenu() {
    const botao = document.querySelector(".menu-toggle");
    const menu = document.querySelector(".main-nav");
    botao.addEventListener("click", () => {
      const aberto = botao.getAttribute("aria-expanded") === "true";
      botao.setAttribute("aria-expanded", String(!aberto));
      menu.classList.toggle("is-open", !aberto);
    });
    menu.addEventListener("click", (evento) => {
      if (evento.target.closest("a")) {
        botao.setAttribute("aria-expanded", "false");
        menu.classList.remove("is-open");
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", () => new CatalogoUI().iniciar());
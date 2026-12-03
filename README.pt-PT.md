<div align="center">

# AngloBot - Your English tutor, 24/7

**Um tutor de inglês com inteligência artificial que corre os seus modelos de linguagem, fala e tradução inteiramente no próprio servidor.**

Projeto final da Licenciatura em Engenharia Informática · Escola Superior de Tecnologia, Universidade Politécnica de Castelo Branco

Português · [English](README.md)

<img width="1920" height="1080" alt="4" src="https://github.com/user-attachments/assets/8d3519ab-b75b-4452-9692-7c798239c874" />

</div>

---

## O que é

O AngloBot é uma aplicação web (instalável como PWA) para aprender inglês do A1 ao C2. Coloca cada aluno no seu nível através de um teste adaptativo e conduz depois o percurso por um currículo de lições, avaliações de progresso por unidade e exames de nível. Pelo caminho, o aluno pratica conversação e recebe feedback de pronúncia e de escrita.

Todos os componentes de IA correm localmente: o modelo de linguagem (Llama 3.1 8B através do Ollama), o reconhecimento de fala (Whisper), a síntese de voz (Piper) e a tradução (Argos Translate). **Nenhum texto ou voz do aluno é enviado para serviços de IA na nuvem.**

O princípio do tutor é **"o código conduz, o modelo fala"**. O fluxo das lições, a correção dos exercícios, a moderação e a deteção de língua são código determinístico. O LLM só escreve as respostas de conversa, responde a perguntas livres e avalia a escrita e a fala abertas.

## Funcionalidades

### Conta e segurança
- Registo com verificação por email, início de sessão com nome de utilizador ou email, e reposição da palavra-passe por email
- Autenticação de dois fatores opcional (TOTP, RFC 6238), com código QR e códigos de recuperação
- hCaptcha nos formulários públicos e bloqueio contra força bruta com o django-axes
- Mensagens pensadas contra a enumeração de contas
- Terminar sessão em todos os dispositivos, exportação dos dados (direito de acesso do RGPD) e eliminação da conta

<img width="1920" height="945" alt="10" src="https://github.com/user-attachments/assets/9d1a692f-4fa8-436b-8f33-9f1a94e0bd91" />
<img width="1920" height="945" alt="11" src="https://github.com/user-attachments/assets/ef20b294-2165-44aa-a6b7-99c1b54ea16f" />
<img width="1920" height="945" alt="10" src="https://github.com/user-attachments/assets/75e12fc0-dfea-483e-854b-0aa6fcf1b26b" />
<img width="1920" height="945" alt="11" src="https://github.com/user-attachments/assets/9015d867-eae1-43f5-8ae0-a933fb8ce45c" />

### Onboarding e nivelamento
- Língua nativa, língua da interface, perfil, variante de inglês (britânico ou americano), voz do tutor e interesses
- Interface em 5 línguas: inglês (Reino Unido e EUA), português europeu e brasileiro, e espanhol
- **Teste de nivelamento adaptativo (CAT)** baseado na Teoria de Resposta ao Item (modelo logístico de três parâmetros) com estimação MAP. Termina ao fim de 12 a 18 perguntas, ou quando o erro-padrão desce para 0,75 ou menos, e devolve um nível do QECR.

<img width="1920" height="1080" alt="1" src="https://github.com/user-attachments/assets/6ce2ca85-fdd6-4ad0-9176-4e4074a72cc6" />
<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/74222261-b584-4a6d-bf8b-0a71d6356517" />
<img width="1920" height="1080" alt="3" src="https://github.com/user-attachments/assets/5fc6f94c-e528-40ef-8d36-983bcd5aee34" />

### Lições
- Lições guionadas com vocabulário, gramática, leitura, compreensão oral, fala (role-play) e escrita
- Cada mensagem do tutor pode ser ouvida em velocidade normal ou lenta, e traduzida para a língua nativa do aluno
- Leitura em voz alta com estimativa de inteligibilidade pelo Whisper; as gravações ficam encriptadas em repouso (Fernet)
- Fichas de estudo que se podem guardar para rever mais tarde

<img width="1920" height="1080" alt="1" src="https://github.com/user-attachments/assets/5a94f32e-88c0-45be-8e19-008082a4f9cc" />
<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/dc9436b6-7ab8-4d0a-9d18-502af5df44d9" />
<img width="1920" height="1080" alt="3" src="https://github.com/user-attachments/assets/eb6fb682-c094-4522-97ed-cb7b6579c859" />
<img width="1920" height="1080" alt="4" src="https://github.com/user-attachments/assets/68ec9459-587e-40b1-b722-0dc1753ebdee" />
<img width="1920" height="1080" alt="5" src="https://github.com/user-attachments/assets/c3cc001a-4887-466b-9c0b-b0252c423f19" />

### Avaliações
- **Avaliações de progresso** por unidade (Listening, Reading & Use of English, Writing, Speaking)
- **Exames de nível** (A1 a C2), com uma parte oral conduzida por um examinador de IA
- Proteções de integridade: ecrã inteiro obrigatório, deteção de troca de separador e de segundo ecrã, e bloqueio de atalhos e de seleção de texto. As respostas são removidas no servidor antes de o exercício chegar ao navegador, e os períodos de espera entre tentativas são controlados pelo servidor.

<img width="1920" height="1080" alt="6" src="https://github.com/user-attachments/assets/260609a7-8a4c-44db-b672-74174bcccef3" />
<img width="1920" height="1080" alt="7" src="https://github.com/user-attachments/assets/cb0da2a8-4884-4738-a030-53b2efd0dbf0" />

### Prática e progresso
- Exercícios sugeridos a partir dos erros recentes do aluno
- Palavra do dia, com uma conversa sobre ela
- Moderação de linguagem ofensiva antes de qualquer mensagem chegar ao modelo, com bloqueio temporário em caso de reincidência
- Material guardado, métricas no perfil (palavras, sequência de dias, tempo de estudo, precisão média) e marcos

### Backoffice
- Administração do Django personalizada, com início de sessão próprio para a equipa
- Dashboard de analytics (alunos ativos, funil de onboarding, estudo, lições, prática, exames, abandonos e validação do motor de nivelamento)
- Feature flags e registo das tentativas de acesso

![Analytics](docs/screenshots/analytics.png)

## Tecnologias

| Nível | Tecnologias |
|---|---|
| **Cliente** | React 19, TypeScript 6, Vite 8, React Compiler, Tailwind CSS 4, React Router 7, Motion, react-markdown, vite-plugin-pwa, hCaptcha |
| **Servidor (API)** | Python 3.14, Django 6.1, Django REST Framework 3.18, SimpleJWT, django-cors-headers, django-axes, argon2-cffi, cryptography (Fernet), qrcode |
| **Dados** | PostgreSQL 18, psycopg 3, dj-database-url |
| **IA local** | Ollama com `llama3.1:8b-instruct-q4_K_M` (contexto de 8192 tokens, cerca de 6 GB de VRAM), openai-whisper (modelo `base`), piper-tts (8 vozes: 4 britânicas, 4 americanas), Argos Translate |
| **Produção** | Gunicorn, WhiteNoise, Nginx (entrega de multimédia via X-Accel-Redirect) |
| **Serviços externos** | Resend (emails transacionais), hCaptcha, Merriam-Webster Dictionary API, Free Dictionary API. Nenhum deles é um serviço de IA. |
| **Qualidade** | pytest, Vitest, ESLint, flake8 e uma ferramenta própria de testes de mutação |

## Arquitetura

O sistema divide-se em quatro níveis físicos: o cliente (SPA/PWA em React), o servidor aplicacional (API REST em Django), a base de dados (PostgreSQL) e o nível de inferência local (Ollama, Whisper, Piper, Argos Translate).

O backend segue o [Django Styleguide da HackSoft](https://github.com/HackSoftware/Django-Styleguide). Cada camada está dividida por domínio (account, ai, chat, curriculum, exam, lesson, placement, practice, progress_check, translation, tts, user):

| Camada | Responsabilidade |
|---|---|
| `views/` + `serializers/` | HTTP: valida a entrada, chama um service ou selector e dá forma à resposta JSON |
| `services/` | Escrita e regras de negócio (períodos de espera, moderação, invariantes dos passos) |
| `selectors/` | Apenas leitura |
| `models/` | 30 modelos em 10 pastas de domínio, com o ORM do Django e sem SQL escrito à mão |

Os services devolvem estruturas Python simples e nunca respostas HTTP. É isso que permite aos 52 comandos de gestão reutilizar a mesma lógica de negócio sem passar pela API.

A autenticação usa um access token JWT de 30 minutos, enviado no cabeçalho `Authorization`. O refresh token, de 7 dias, fica num cookie `httpOnly`, com rotação e lista negra. Uma classe de autenticação própria rejeita ainda os tokens emitidos antes de uma mudança de palavra-passe ou de um "terminar sessão em todos os dispositivos".

## Estrutura do projeto

```
anglobot/
├── backend/
│   ├── config/
│   │   ├── django/          # settings por ambiente: base, local, production, test
│   │   └── settings/        # settings por assunto: jwt, cors, axes, hcaptcha, email…
│   ├── api/
│   │   ├── models/          # persistência, por domínio
│   │   ├── selectors/       # leitura
│   │   ├── serializers/     # entrada e saída da API
│   │   ├── services/        # regras de negócio (motor das lições, nivelamento, exames, IA…)
│   │   ├── views/           # endpoints
│   │   ├── core/            # exceções e encriptação partilhadas
│   │   ├── management/commands/   # carregamento de conteúdo e manutenção
│   │   └── templates/analytics/   # dashboard de analytics do admin
│   └── tests/
├── frontend/
│   └── src/
│       ├── pages/           # ecrãs montados pelo router
│       ├── components/      # interface, por área da app
│       ├── hooks/           # pedidos ao servidor e estado de cada ecrã
│       ├── context/         # autenticação e onboarding
│       ├── lib/             # cliente da API (apiFetch), regras partilhadas
│       ├── i18n/            # traduções nas 5 línguas
│       └── tests/
├── correr-testes.ps1        # testes e lint do backend, lint, build e testes do frontend
└── partir-e-provar.ps1      # testes de mutação
```

Cada pasta tem o seu próprio `README.md` com o que lá vive.

## Testes

- **Backend:** pytest, com as settings de teste em `config/django/test.py`
- **Frontend:** Vitest (jsdom), com cobertura através de `npm run test:coverage`
- **Testes de mutação ("Partir e provar"):** uma ferramenta própria que parte o código de produção de propósito, uma mutação de cada vez. Para cada mutação, corre apenas o teste que a deve apanhar e repõe depois o ficheiro, para provar que o teste mede o que afirma. Tem atualmente 43 mutações, no backend e no frontend.

O `correr-testes.ps1` corre as cinco verificações em paralelo (testes do backend, lint do backend, lint do frontend, build e testes do frontend) e mostra um resumo no fim.

## Correr localmente

**Requisitos:** Python 3.14, Node.js, PostgreSQL 18, [Ollama](https://ollama.com) e ffmpeg (usado pelo Whisper). O LLM ocupa cerca de 6 GB de VRAM, por isso cabe numa GPU dedicada de 8 GB.

```bash
# 1. Modelo de linguagem
ollama pull llama3.1:8b-instruct-q4_K_M

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # preencher os valores
python manage.py makemigrations api                # as migrações não estão no repositório
python manage.py migrate
python manage.py load_all                          # carrega todo o conteúdo pela ordem certa
python manage.py runserver

# 3. Frontend
cd ../frontend
cp .env.example .env
npm install
npm run dev
```

> O conteúdo pedagógico (`backend/api/fixtures/`) não está incluído, por razões de direitos de autor (ver [Conteúdo pedagógico](#conteúdo-pedagógico)), por isso o `load_all` precisa de conteúdo próprio no mesmo formato. Os modelos de voz do Piper também não estão incluídos.

## Conteúdo pedagógico

Para efeitos de demonstração e de validade pedagógica, as lições e os exercícios do AngloBot usam conteúdo adaptado de materiais da Cambridge University Press & Assessment:
- os manuais e cadernos de exercícios *Empower* e *American Empower* (A1 a C1)
- os testes de prática autênticos da Cambridge English (A2 Key, B1 Preliminary, B2 First, C1 Advanced, C2 Proficiency)

A escolha da Cambridge deve-se à sua reputação no ensino e na avaliação do inglês. Reflete também uma decisão central do projeto: o AngloBot é metade IA e metade validação humana. As lições, os exercícios e os exames nunca são gerados pelo modelo. Vêm sempre de materiais escritos e validados por pessoas. A IA serve para interagir com o aluno sobre esse conteúdo: conversa, explicações, feedback às respostas abertas, voz e tradução.

Foi também adaptado conteúdo do *Upstream Proficiency C2* (Express Publishing). O banco de vocabulário foi construído a partir das listas Oxford 3000 e Oxford 5000.

Os exames de nível seguem o formato, a estrutura das partes e os pontos de corte das qualificações da Cambridge English, mas usam uma classificação própria do AngloBot. Não são exames oficiais da Cambridge e não usam a Cambridge English Scale.

Este é um projeto académico, sem fins comerciais, e não tem qualquer afiliação com a Cambridge University Press & Assessment, a Express Publishing ou a Oxford University Press, nem o seu aval. Todos os direitos sobre os materiais originais pertencem aos respetivos titulares. Para respeitar esses direitos, o conteúdo adaptado (`backend/api/fixtures/`) não está incluído neste repositório: a aplicação foi desenvolvida e demonstrada com ele, mas aqui publica-se apenas o código-fonte.

## Built with Llama

O AngloBot usa o modelo **Llama 3.1** da Meta, executado localmente através do Ollama. O modelo não é distribuído com este projeto.

Llama 3.1 is licensed under the [Llama 3.1 Community License](https://llama.com/llama3_1/license), Copyright © Meta Platforms, Inc. All Rights Reserved.

## Autor

**José Pedro Duarte Ramos**

Orientador: Prof. Doutor Fernando Reinaldo da Silva Garcia Ribeiro · Coorientador: Prof. Doutor José Carlos Meireles Monteiro Metrolho

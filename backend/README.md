Estrutura de pastas e funcionamento baseados em: https://github.com/HackSoftware/Django-Styleguide

Camadas (cada uma dividida por domínio: account, ai, chat, curriculum, exam, lesson, placement, practice, progress_check, translation, tts, user):

- models/ — modelos de dados
- selectors/ — leitura (queries)
- serializers/ — validação e forma de entrada/saída da API
- services/ — escrita e regras de negócio
- views/ — endpoints, ligam request a serializer/selector/service

Restantes pastas e ficheiros:

- core/ — exception handlers, excepções e encriptação de áudio (Fernet), todos partilhados por toda a app
- management/commands/ — comandos de gestão (carregar conteúdo, limpeza de dados, utilitários de desenvolvimento)
- migrations/ — migrações da base de dados (git-ignored)
- templates/analytics/ — template HTML do dashboard de analytics do admin
- admin.py — registo de modelos no Django admin
- apps.py — configuração da app, incluindo pre-warm opcional do Piper
- urls.py — rotas da API (incluída a partir de config/urls.py em /api/)

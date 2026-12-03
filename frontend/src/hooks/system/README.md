# `hooks/system/`

Estado do sistema lido do servidor, partilhado por toda a app.

- **`useFeatureFlags.ts`** — Feature flags ligados no Django Admin, com um só pedido partilhado e cache de 60 s. Enquanto não há resposta, ou se falhar, todos contam como desligados, para um erro de rede nunca desligar uma protecção.

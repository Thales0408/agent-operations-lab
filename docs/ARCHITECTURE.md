# Arquitetura / Architecture

```mermaid
flowchart LR
    A["Produtor fictício / Synthetic producer"]
    B["Event Ledger HTTP + SQLite"]
    C["MCP stdio, somente GET / Read only"]
    D["Gate didático / Teaching gate"]
    E["Reprodução estática / Offline playback"]
    A -->|"POST: validar e persistir"| B
    C -->|"GET /events/demo-id"| B
    D -->|"get_event_status"| C
    D -->|"resultado sintético registrado"| E
```

## Português
A Event Ledger valida os campos antes de gravar, impõe unicidade de ID e resolve replay/conflito em uma transação. O servidor MCP só tem uma ferramenta; o próprio código faz GET para loopback, sem destino escolhido pelo agente. Ele verifica namespace fictício, limita tamanho/tempo de resposta e só devolve campos permitidos. A anotação `readOnlyHint` informa o cliente, mas não é o controle de segurança.

A regra de passagem fica fora do MCP. Ela mantém a entrega bloqueada se não há registro, se a API falha, se só houve aprovação ou se falta a referência. Sempre mantém a tarefa independente disponível. Não confere se uma referência é verdadeira; a evidência é um dado declarado. O HTML público candidato só lê a trilha sanitizada e não tem conexão de rede. O ledger gravável é para execução local.

## English
Event Ledger validates before inserting and keeps a unique event ID; it compares retry content within a transaction. The MCP server exposes a single read tool. Code, not the hint, enforces a fixed HTTP GET to loopback, bounded responses, synthetic IDs and an allowlisted projection. The teaching gate is separate and blocks on no record, unavailability, approval-only or completion without a reference. Independent work continues. A recorded reference is not authenticated. The public-ready HTML reads a sanitized recorded trace offline; the write API stays local.

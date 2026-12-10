# Entrevista / Interview

## Explique em 60 segundos (PT)
“Uma aprovação não é uma entrega. Fiz um laboratório para testar essa diferença. A API registra eventos no SQLite e não duplica uma repetição idêntica. Um cliente consulta só o necessário pelo MCP local. A decisão fica em um gate separado: aprovar não libera a entrega, e uma conclusão sem uma referência também não. Rodei o SDK real em subprocesso e comparei esses resultados em testes reproduzíveis. É uma demonstração com dados fictícios, não um sistema de produção.”

## Explain it in 60 seconds (EN)
“I built a synthetic lab for the difference between approval and completion. The API stores events idempotently in SQLite. A client reads a minimal status through a single MCP tool. A separate teaching gate only makes the downstream task eligible after a recorded completion with a reference. I reproduced the cases with the actual SDK over stdio and integration tests. This is a portfolio demo, not a production system.”

| Pergunta / Question | Resposta / Answer |
|---|---|
| Qual a diferença entre REST e MCP aqui? / How do REST and MCP differ here? | REST mantém o registro; MCP expõe uma ferramenta com schema para o cliente. MCP não substitui o banco nem decide o fluxo. / REST serves the ledger; MCP provides a typed tool interface. |
| O que torna a ferramenta somente leitura? / What actually enforces read only? | Só existe um método GET no adaptador, destino loopback fixo e projeção allowlist. A anotação é sinalização, não garantia. / Only GET is implemented; fixed loopback and an allowlist limit scope. |
| Por que usar stdio? / Why stdio? | Teste local sem porta MCP exposta. API HTTP e processo MCP continuam separados. / It keeps the tool transport local without exposing another network service. |
| Idempotência significa exatamente uma vez? / Is this exactly once? | Não. A chave única e a transação impedem duplicação desse registro. Efeitos externos têm outra garantia. / It constrains ledger state, not side effects elsewhere. |
| O que os testes provam? / What do the tests prove? | HTTP e persistência, cliente real MCP, invariantes da regra, bloqueio quando indisponível e ausência de alteração na consulta. Não autenticam a evidência. / They exercise HTTP, persistence, MCP, the gate, and read-only behavior. |
| O que precisaria mudar em produção? / What would production require? | Autenticação, autorização por operação, logs sem dados sensíveis, observabilidade, recuperação, validação de fontes, servidor adequado e testes de carga. / Strong auth, observability, recovery, evidence provenance, a production server and load testing. |
| E o Docker/Actions? / What about Docker/Actions? | O [GitHub Actions](https://github.com/Thales0408/agent-operations-lab/actions/runs/48316762911) passou em Python 3.11, 3.12 e 3.13. No Docker, os testes validaram HTTP e MCP e confirmaram que o registro persistiu no volume após recriar o contêiner. São testes com dados fictícios, não uma validação em produção. / GitHub Actions passed on Python 3.11, 3.12, and 3.13. Docker tests verified HTTP and MCP and confirmed the record survived container recreation on the same volume. These are synthetic tests, not production validation. |

Prática / Practice: rode a trilha, desenhe a fronteira de leitura e explique uma linha para cada caso. Troque aprovação por conclusão sem referência e preveja a decisão antes de olhar a saída. Explique quais partes foram desenvolvidas com assistência de IA. / Run the trace, sketch the read boundary and predict results before looking.

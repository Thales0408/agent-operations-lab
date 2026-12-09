# Agent Operations Lab

[English](README.en.md) · [Arquitetura](docs/ARCHITECTURE.md) · [Entrevistas](docs/INTERVIEW.md) · [Demo pública](https://thales0408.github.io/agent-operations-lab/) · [Testes no GitHub Actions](https://github.com/Thales0408/agent-operations-lab/actions/workflows/ci.yml)

Laboratório independente de portfólio de **Thales Dias**: um produtor fictício envia um evento HTTP; a Event Ledger o valida e persiste em SQLite; uma ferramenta MCP oferece leitura mínima; o gate didático decide se a tarefa dependente fica elegível. **Aprovação não é conclusão; referência registrada não é autenticidade comprovada.** O gate é uma implementação independente, não a edição comercial do Agent Handoff Gate.

## Reproduza (Python 3.11+)
```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/trace_demo.py
```

`trace_demo.py` cria um SQLite descartável, sobe a API em loopback, inicia um subprocesso MCP pelo SDK oficial e consulta quatro casos. Não requer conta, chave, serviço pago ou acesso externo além da instalação inicial do SDK. A demo visual `docs/demo/index.html` abre diretamente e reproduz, em PT/EN, a trilha gerada no teste; **não faz chamadas ao vivo**. A demo HTTP anterior continua em `python demo_server.py --db portfolio.sqlite3`, na porta 8000.

### Use o leitor em um cliente MCP
Em outro terminal, execute a API isolada: `python event_api.py --port 8000 --db portfolio.sqlite3`. Seu cliente MCP deve iniciar `python ledger_mcp.py --ledger-port 8000` via **stdio**, usando os caminhos absolutos do Python do ambiente virtual e do script. A única ferramenta, `get_event_status`, aceita IDs `demo-*`. Ela consulta apenas `127.0.0.1` via GET e não devolve o payload arbitrário. O parâmetro de porta é definido ao iniciar o serviço; não pelo agente. Use só dados fictícios.

### Docker e CI
```sh
docker build -t agent-operation-lab:local .
docker run --rm --network none agent-operation-lab:local python scripts/trace_demo.py
bash scripts/docker_smoke.sh agent-operation-lab:local
```
O script cria e limpa um volume de teste próprio e verifica que a linha persiste após repetir a criação do container. O workflow tem matriz Python e job Docker. O GitHub Actions executa a matriz Python 3.11–3.13 e valida HTTP, MCP e persistência após recriar o container. Não publicar a API gravável nem apontar a demo para serviços reais.

### Estrutura e licença
Código e teste na raiz; `docs/demo` pode ser hospedado separadamente, pois é estático; `docs` contém explicações e limites. O código pode ser visualizado neste repositório; nenhuma licença open source foi concedida nesta versão. Projeto desenvolvido com assistência de IA; não é evidência de experiência em produção.

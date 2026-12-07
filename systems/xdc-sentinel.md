# XDC Sentinel

**Centro de observabilidade e SLA da X Delta Core.**
Especificação funcional e técnica · versão 1.0 · estado: em especificação

---

## 1. Resumo

O XDC Sentinel é o sistema que vigia, num único painel, todos os servidores, sites e APIs que a X Delta Core gere para os seus clientes. Junta a monitorização que hoje existe em cada instalação do XDC Control, acrescenta verificações externas de disponibilidade e transforma esses dados em três coisas que a empresa já promete no site: **monitorização 24/7 depois do lançamento**, **SLA** e **transparência para o cliente**.

| | |
|---|---|
| **Para quem** | Equipa técnica da X Delta Core (operação diária) e clientes com contrato de manutenção (visão de leitura) |
| **Problema** | Cada servidor tem o seu XDC Control, mas não existe uma visão de conjunto, nem histórico de incidentes, nem prova objetiva do SLA cumprido |
| **Resultado** | Um painel único com o estado de toda a frota, alertas encaminhados para a pessoa certa, incidentes documentados e relatórios mensais de SLA entregues no XDC Portal |
| **Integra com** | XDC Control (agente e métricas), XDC Portal (vista do cliente, tickets), XDC API (contas e permissões) |

---

## 2. Porque é que este sistema faz sentido agora

1. **O XDC Control já recolhe os dados.** A versão 0.9 trouxe o menu de Monitorização e Cópias de segurança, alertas por webhook e janelas de manutenção. O Sentinel não volta a medir o que já é medido: agrega.
2. **O site compromete a empresa.** "Monitorização 24/7 depois do lançamento" e "SLA e evolução contínua" são promessas comerciais. Hoje não há uma ferramenta que as prove.
3. **O Portal é a montra natural.** O cliente já acompanha projetos, tickets e faturas no XDC Portal. O estado dos seus sistemas e o relatório de SLA pertencem ao mesmo lugar.
4. **Escala.** Cada novo cliente acrescenta servidores e sites. Sem uma visão central, o custo de operação cresce linearmente com o número de clientes.

---

## 3. Âmbito

### Dentro do âmbito
- Inventário de toda a frota (servidores, sites, APIs, certificados, domínios).
- Recolha de métricas a partir das instalações do XDC Control.
- Verificações externas de disponibilidade (HTTP, TCP, DNS, TLS) a partir de fora da rede do cliente.
- Motor de alertas com regras, severidades, escalonamento e janelas de manutenção.
- Gestão de incidentes com cronologia, responsável e análise pós-incidente.
- Cálculo de SLO/SLA e relatórios mensais em PDF.
- Páginas de estado públicas ou privadas por cliente.
- Vista de leitura para clientes dentro do XDC Portal.

### Fora do âmbito (versão 1)
- Recolha de logs aplicacionais completos (apenas eventos relevantes, ver secção 7.4).
- APM / tracing distribuído.
- Ações automáticas de remediação sem confirmação humana. O princípio do XDC Control mantém-se: **nada é alterado sem confirmação**.

---

## 4. Perfis e permissões

Segue a hierarquia já usada no XDC Portal.

| Capacidade | Cliente | Técnico | Administrador |
|---|:-:|:-:|:-:|
| Ver estado e disponibilidade dos seus sistemas | Sim | Sim | Sim |
| Ver relatórios de SLA dos seus contratos | Sim | Sim | Sim |
| Subscrever notificações da sua página de estado | Sim | Sim | Sim |
| Ver toda a frota | Não | Sim | Sim |
| Reconhecer e resolver alertas | Não | Sim | Sim |
| Criar e gerir incidentes | Não | Sim | Sim |
| Editar regras de alerta e escalonamento | Não | Não | Sim |
| Gerir contratos de SLA e objetivos | Não | Não | Sim |
| Registar ou remover servidores da frota | Não | Não | Sim |
| Registo de auditoria | Não | Não | Sim |

Todas as contas exigem verificação em dois passos, como no Portal e no XDC Control.

---

## 5. Arquitetura

```
                    ┌──────────────────────────────────────────────┐
                    │                 XDC Sentinel                  │
                    │                                              │
  XDC Control  ───► │  Ingestão  ──►  Base de séries temporais     │
  (agente, push)    │     │                    │                   │
                    │     ▼                    ▼                   │
  Sondas externas ─►│  Motor de alertas ──► Incidentes ──► SLA     │
  (3 regiões)       │     │                    │            │      │
                    │     ▼                    ▼            ▼      │
                    │  Notificações      Páginas de estado  PDF    │
                    └─────┬────────────────────┬────────────┬──────┘
                          │                    │            │
              Email · Webhook · SMS      Público / Portal   XDC Portal
```

### 5.1 Componentes

| Componente | Responsabilidade | Tecnologia proposta |
|---|---|---|
| **Agente** | Módulo dentro do XDC Control que envia métricas e eventos para o Sentinel | Python (mesmo runtime do XDC Control) |
| **API de ingestão** | Recebe dados assinados dos agentes e das sondas, valida e grava | Python · FastAPI · Uvicorn |
| **Armazenamento** | Séries temporais e dados relacionais (inventário, incidentes, contratos) | PostgreSQL com extensão TimescaleDB |
| **Motor de alertas** | Avalia regras a cada 30 s, gere estados e escalonamento | Serviço Python dedicado (worker) |
| **Sondas externas** | Verificam sites e APIs a partir de fora, em pelo menos 3 localizações | Python, executado em VPS pequenas em regiões diferentes |
| **Painel** | Interface da equipa técnica | React · TypeScript · Vite (mesma linguagem visual do Portal) |
| **Páginas de estado** | Páginas estáticas regeneradas em cada mudança de estado | HTML gerado no servidor, servido por Nginx |
| **Relatórios** | PDF mensal de SLA por contrato | Geração no servidor (WeasyPrint ou equivalente) |

O Sentinel é instalado e atualizado **pelo próprio XDC Control**, como qualquer outra aplicação gerida pela empresa.

### 5.2 Comunicação agente → Sentinel

- O agente faz **push** (o Sentinel nunca entra nos servidores dos clientes). Nenhuma porta nova é aberta no servidor do cliente.
- Cada servidor regista-se com um **token de inscrição de uso único**. Depois disso, usa uma chave própria (Ed25519) para assinar cada envio.
- Envio a cada 30 s (métricas) e imediato para eventos críticos (serviço parado, disco cheio, certificado a expirar).
- Se o Sentinel estiver indisponível, o agente guarda até 24 h de dados localmente e reenvia por ordem.
- Ausência de envio durante 3 ciclos gera o alerta **Servidor sem contacto**, distinto de **Servidor em baixo** (que exige confirmação das sondas externas).

---

## 6. Modelo de dados (principal)

| Entidade | Campos essenciais |
|---|---|
| `client` | id, nome, contacto principal, idioma, fuso horário |
| `contract` | id, client_id, plano, objetivo de disponibilidade (ex.: 99,9 %), horário de suporte, tempos de resposta por severidade, início, fim |
| `asset` | id, client_id, tipo (servidor, site, API, domínio, certificado), nome, endereço, etiquetas, estado |
| `server` | asset_id, versão do XDC Control, sistema operativo, chave pública, último contacto |
| `check` | id, asset_id, tipo (HTTP, TCP, DNS, TLS, palavra-chave), intervalo, tempo limite, regiões |
| `metric_sample` | hypertable: tempo, asset_id, métrica, valor |
| `check_result` | hypertable: tempo, check_id, região, sucesso, latência, código, erro |
| `alert_rule` | id, âmbito, expressão, duração, severidade, política de escalonamento |
| `alert` | id, rule_id, asset_id, estado (a disparar, reconhecido, resolvido), início, fim, reconhecido_por |
| `incident` | id, título, severidade, estado, impacto, ativos afetados, responsável, cronologia, análise pós-incidente |
| `maintenance` | id, ativos, início, fim, motivo, visível ao cliente |
| `notification` | id, canal, destino, alerta/incidente, estado de entrega |
| `audit_log` | tempo, utilizador, ação, objeto, origem |

Retenção: métricas brutas 14 dias, agregados de 5 min durante 90 dias, agregados horários durante 2 anos, resultados de verificações e incidentes durante 3 anos (prova de SLA).

---

## 7. Funcionalidades

### 7.1 Frota
- Grelha de todos os ativos com estado (operacional, degradado, em baixo, em manutenção, sem contacto).
- Filtros por cliente, tipo, etiqueta e estado.
- Página de cada servidor: CPU, memória, disco, rede, carga, serviços systemd, contentores Docker, sites publicados, última cópia de segurança, versão do XDC Control.
- Aviso quando há instalações do XDC Control com versões desatualizadas.

### 7.2 Verificações externas
- HTTP/HTTPS com código esperado, tempo máximo e palavra-chave obrigatória no conteúdo.
- TCP (ex.: porta da base de dados acessível apenas onde deve estar).
- DNS (registos esperados, deteção de alterações).
- TLS: aviso a 21, 7 e 2 dias da expiração do certificado.
- Domínios: aviso a 30 e 7 dias da expiração do registo.
- Um site só é considerado **em baixo** quando pelo menos 2 de 3 regiões falham, para evitar falsos positivos.

### 7.3 Alertas
- Regras pré-definidas, ativas por omissão:

| Regra | Condição | Severidade |
|---|---|---|
| Site em baixo | 2 de 3 regiões falham durante 2 min | Crítica |
| Servidor sem contacto | Sem envio do agente durante 90 s | Crítica |
| Disco quase cheio | Uso acima de 90 % durante 10 min | Alta |
| Memória esgotada | Uso acima de 95 % durante 5 min | Alta |
| Serviço parado | Serviço systemd monitorizado inativo | Alta |
| Certificado a expirar | Menos de 7 dias | Alta |
| Cópia de segurança falhada | Última cópia com erro ou com mais de 26 h | Média |
| Latência elevada | p95 acima de 1,5 s durante 15 min | Média |
| Versão desatualizada | XDC Control com mais de 2 versões de atraso | Baixa |

- Estados: a disparar → reconhecido → resolvido. Um alerta resolvido que volta a disparar em menos de 10 min reabre o mesmo alerta (sem duplicar).
- **Escalonamento:** se um alerta crítico não for reconhecido em 10 min, notifica o próximo técnico de serviço; aos 20 min, o administrador.
- **Janelas de manutenção:** silenciam alertas dos ativos indicados e não contam como indisponibilidade para o SLA, desde que tenham sido comunicadas ao cliente com a antecedência prevista no contrato.
- Canais: email, webhook (já suportado pelo XDC Control), SMS para severidade crítica e notificação no Portal.

### 7.4 Incidentes
- Um alerta crítico cria automaticamente um incidente em rascunho; o técnico confirma ou descarta.
- Cronologia automática (alertas, ações, mensagens) mais notas manuais.
- Mensagens ao cliente com modelos pré-escritos: *a investigar*, *identificado*, *em monitorização*, *resolvido*.
- Ao fechar, obriga a preencher causa, impacto, duração e ações preventivas (análise pós-incidente). Incidentes críticos geram automaticamente um ticket no XDC Portal para o cliente acompanhar.

### 7.5 SLA e relatórios
- Disponibilidade calculada por ativo e por contrato:
  `disponibilidade = (tempo total − tempo em baixo − manutenção comunicada) ÷ (tempo total − manutenção comunicada)`
- Tempo em baixo conta apenas períodos confirmados pelas sondas externas.
- Cumprimento dos tempos de resposta: tempo entre o início do alerta e o primeiro reconhecimento humano, comparado com o contrato.
- Relatório mensal em PDF por contrato, publicado no Portal no dia 1 de cada mês: disponibilidade, incidentes, tempos de resposta, manutenções, cópias de segurança e recomendações.
- Indicador de **orçamento de erro**: quanto tempo de indisponibilidade ainda é permitido no mês sem falhar o SLA.

### 7.6 Páginas de estado
- Uma página por cliente (privada, no Portal) e, opcionalmente, uma página pública em `status.<dominio-do-cliente>`.
- Componentes agrupados (ex.: *Site*, *Loja*, *API*), histórico de 90 dias, incidentes e manutenções agendadas.
- Subscrição por email.
- Página estática: continua acessível mesmo que o Sentinel esteja em baixo.

---

## 8. Interface

Mesma identidade do XDC Portal e de xdeltacore.com: fundo grafite, texto marfim, dourado `#DFBD72` como destaque, Manrope para texto e Fraunces itálico para títulos de destaque. Cores de estado: verde-salva `#9DC9B2` (operacional), âmbar `#E7B75F` (degradado), coral `#F4AFA3` (em baixo), azul-ardósia `#8FA8C8` (manutenção).

### Ecrãs

| Ecrã | Conteúdo |
|---|---|
| **Visão geral** | Faixa de estado global, contagem por estado, alertas ativos por severidade, incidentes abertos, disponibilidade dos últimos 30 dias, próximas manutenções |
| **Frota** | Tabela/grelha de ativos com estado, cliente, etiquetas e última verificação |
| **Ativo** | Gráficos de métricas (1 h, 24 h, 7 d, 30 d), verificações, alertas, incidentes e manutenções desse ativo |
| **Alertas** | Lista em tempo real com ações *reconhecer*, *silenciar* e *criar incidente* |
| **Incidente** | Cronologia, impacto, mensagens ao cliente, análise pós-incidente |
| **SLA** | Contratos, objetivo vs. real, orçamento de erro, exportação do relatório |
| **Regras** | Editor de regras com pré-visualização do que teria disparado nos últimos 7 dias |
| **Definições** | Canais, escala de serviço, regiões das sondas, retenção, auditoria |

### Vista do cliente (no XDC Portal)
Um separador **Estado** no projeto do cliente com: estado atual dos seus componentes, disponibilidade do mês, incidentes, manutenções agendadas e relatórios de SLA para descarregar. Sem métricas internas do servidor.

---

## 9. API (principais endpoints)

| Método | Caminho | Uso |
|---|---|---|
| `POST` | `/v1/agents/enroll` | Inscrição de um servidor com token de uso único |
| `POST` | `/v1/ingest/metrics` | Envio de métricas assinado pelo agente |
| `POST` | `/v1/ingest/events` | Eventos imediatos (serviço parado, cópia falhada) |
| `GET` | `/v1/assets` | Lista de ativos (filtros por cliente, estado, etiqueta) |
| `GET` | `/v1/assets/{id}/metrics` | Séries temporais com agregação |
| `GET` | `/v1/alerts` · `POST /v1/alerts/{id}/ack` | Consulta e reconhecimento de alertas |
| `POST` | `/v1/incidents` · `PATCH /v1/incidents/{id}` | Gestão de incidentes |
| `POST` | `/v1/maintenances` | Agendar manutenção |
| `GET` | `/v1/sla/{contract_id}?month=AAAA-MM` | Cálculo de SLA |
| `GET` | `/v1/portal/status/{client_id}` | Dados da vista de cliente, consumidos pelo XDC Portal |

Autenticação: tokens de sessão para o painel, chaves assinadas para agentes, token de serviço para a integração com o Portal. Limites de pedidos por origem.

---

## 10. Segurança e privacidade

- O agente só envia métricas e eventos; **nunca** conteúdo de ficheiros, bases de dados ou variáveis de ambiente.
- Tráfego sempre em TLS; cada envio assinado e com marca temporal (rejeita repetições com mais de 5 min).
- Dados de cada cliente isolados por `client_id` em todas as consultas; testes automáticos garantem que um cliente nunca vê dados de outro.
- Registo de auditoria imutável para todas as ações da equipa.
- Alojamento na UE; tratamento de dados conforme o RGPD, com o Sentinel listado como subcontratante no acordo de tratamento de dados com cada cliente.
- O Sentinel monitoriza-se a si próprio a partir de uma sonda independente, com alerta por SMS se ficar em baixo.

---

## 11. Plano de entrega

| Fase | Duração | Entregas | Critério de conclusão |
|---|---|---|---|
| **0 · Descoberta** | 1 semana | Inventário atual, contratos existentes, regras prioritárias | Lista de ativos e objetivos de SLA aprovada |
| **1 · Fundação** | 3 semanas | Agente no XDC Control, ingestão, armazenamento, frota | Todos os servidores da empresa a reportar |
| **2 · Disponibilidade** | 2 semanas | Sondas em 3 regiões, verificações HTTP/TLS/DNS, alertas base por email e webhook | Um site desligado em teste gera alerta em menos de 3 min |
| **3 · Operação** | 3 semanas | Incidentes, escalonamento, manutenções, escala de serviço | Simulação de incidente completa, do alerta à análise pós-incidente |
| **4 · Clientes** | 2 semanas | Vista no Portal, páginas de estado, relatórios PDF de SLA | Primeiro relatório mensal entregue a um cliente piloto |
| **5 · Afinação** | contínuo | Regras ajustadas com dados reais, redução de falsos positivos | Menos de 1 falso positivo por semana em toda a frota |

---

## 12. Indicadores de sucesso

- Tempo médio de deteção de uma falha: **menos de 3 minutos**.
- Tempo médio de reconhecimento de alertas críticos: **menos de 10 minutos** em horário de serviço.
- 100 % dos contratos com SLA recebem relatório mensal automático.
- Falsos positivos: **menos de 1 por semana** após a fase 5.
- Zero ações executadas em servidores de clientes sem confirmação humana.

---

## 13. Riscos e decisões em aberto

| Tema | Risco / pergunta | Proposta |
|---|---|---|
| Custo das sondas | 3 VPS adicionais | Começar com 3 instâncias pequenas (UE oeste, UE central, fora da UE) |
| SMS | Custo por mensagem | Só para severidade crítica e escalonamento |
| Planos de SLA | Que objetivos oferecer comercialmente? | Três níveis: 99,5 %, 99,9 % e 99,95 %, com tempos de resposta diferentes |
| Página pública | Alguns clientes podem não querer expor o estado | Desligada por omissão; ativação por cliente |
| Monitorização de servidores sem XDC Control | Clientes com infraestrutura própria | Versão 2: agente autónomo instalável à parte |

---

<sub>X Delta Core · Estratégia, Design, Engenharia · Documento interno publicado como especificação de produto.</sub>

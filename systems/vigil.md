# Vigil

**Os seus servidores, sempre à vista. No computador e no telemóvel.**
Especificação funcional e técnica · versão 2.2 · estado: em especificação
Produto da X Delta Core · complementa o **[XDC Keel](https://github.com/X-Delta-Core/xdc-keel.server)** (painel de servidor). Repositório: [xdc-vigil.server](https://github.com/X-Delta-Core/xdc-vigil.server)

---

## 1. Resumo

O Vigil é uma aplicação nativa para **macOS, Windows, Android e, mais tarde, iOS** que liga o utilizador aos seus servidores geridos pelo Keel. Mostra o estado de todos os servidores de relance, avisa quando algo falha e permite agir depressa (abrir o painel, abrir um túnel, reiniciar um serviço), sempre com a segurança como primeira regra.

| | |
|---|---|
| **Para quem** | Quem gere um ou vários servidores com o Keel: programadores, agências, equipas de TI e clientes da X Delta Core |
| **Problema** | Para saber se um servidor está bem é preciso abrir o browser, entrar no painel e iniciar sessão. Não há aviso imediato nem forma segura de agir longe do computador |
| **Resultado** | Um widget discreto no topo do ecrã do computador e uma app no telemóvel com estado, alertas e ações rápidas, ligados a cada servidor por um canal cifrado de ponta a ponta |
| **Regra de ouro** | Um servidor só pode ser adicionado lendo o QR code mostrado no seu próprio Keel, com password e 2FA. Não existe forma de escrever um endereço à mão |

### O que o Vigil não é
- Não é um painel web nem um serviço na nuvem com os dados dos servidores. Os dados vão do servidor para o dispositivo, cifrados, sem ficarem guardados em servidores da X Delta Core.
- Não substitui o Keel. É o comando à distância do Keel: o Keel continua a ser o painel completo, e o Vigil abre-o através de um túnel quando é preciso.

---

## 2. Plataformas e experiência

### 2.1 Desktop (macOS e Windows): a frota no notch

A pergunta que o Vigil responde dezenas de vezes por dia é uma só: **está tudo bem com o que tenho em produção?** No computador, a resposta vive no notch da câmara, em três níveis de detalhe.

#### Nível 1 · Notch fechado: um símbolo por máquina

O notch é prolongado para os lados por uma faixa preta. À esquerda, uma fila de símbolos, um por cada coisa vigiada; à direita, os túneis e a disponibilidade da frota.

| Símbolo | Significa |
|---|---|
| Ponto | Servidor |
| Quadrado pequeno | Site publicado (resposta HTTP e certificado) |
| Ponto com contorno vazio | Servidor sem contacto (o relay deixou de ouvir o Keel) |
| Cadeado dourado e contagem | Túnel aberto e tempo que falta |
| Anel | Disponibilidade da frota nos últimos 30 dias |
| Ponto muito pequeno | Em manutenção (alertas silenciados) |

**Cores:** tudo cinzento quando está bem. Âmbar para aviso e coral para crítico. Nada pisca sem motivo.

| Estado | Comportamento |
|---|---|
| Tudo bem | Só símbolos cinzentos |
| Aviso (disco, memória, certificado a expirar) | O símbolo fica âmbar e a faixa mostra o motivo durante 4 s ("api-eu-01 · disco 86 %") |
| Crítico (serviço parado, site em baixo) | Coral a pulsar e mensagem fixa até ser vista; também chega ao telemóvel |
| Sem contacto | Contorno vazio e tempo desde o último contacto |

#### Nível 2 · Passar o rato: a legenda

Ao passar o rato pelo notch fechado, desce uma legenda com cada símbolo, o nome e o estado numa linha ("admin.cliente.pt · certificado expira em 6 d"). Fecha ao afastar o rato. Rodapé: "Clique para abrir · clique direito para Definições".

#### Nível 3 · Clicar: a gaveta da frota

A faixa alarga e a gaveta desce do notch, preta, com cantos inferiores largos.

1. **Cabeçalho:** "Frota", resumo numa linha ("5 máquinas · 3 sites · 2 avisos"), escolha entre modo **Completo** e **Leve**, e Definições.
2. **Cada máquina com a sua imagem:** três anéis concêntricos (de fora para dentro: disco, memória, CPU; âmbar a partir de 85 %) à volta da **imagem da máquina** (ver "Imagens das máquinas"). Por baixo: nome, sistema, CPU, memória e disco em números, tempo ligado, sites e temperatura, e o motivo do alerta quando existe. A máquina que precisa de atenção aparece **maior e ao centro**. No fim, um espaço tracejado para **Emparelhar** outra. Clicar abre a página dessa máquina.
3. **Faixa de indicadores** (só no modo Completo): sites online, certificado mais próximo de expirar, cópias de segurança de hoje, acessos bloqueados, disponibilidade em 30 dias.
4. **Cartões do momento** (só no modo Completo): o alerta mais importante, o túnel ativo com *Fechar*, e a última atividade relevante.
5. **Barra de pesquisa e comandos** (`⌃⌥V`): procurar um servidor ou escrever uma ação ("reiniciar nginx em prod-web-01", "abrir túnel para db-main").
6. **Legenda dos anéis** e a indicação "Cifrado ponta a ponta".

**Modos:** *Completo* mostra tudo; *Leve* mostra só os anéis e os ícones, com os números ao passar o rato. A gaveta transforma-se entre os dois com uma animação; com "reduzir movimento" ativo, apenas um fundido rápido.

#### Imagens das máquinas

Cada máquina tem uma imagem, para se reconhecer à primeira vista. O utilizador escolhe uma das ilustrações da biblioteca (**portátil, Mac mini, desktop, servidor em rack, VPS, placa** tipo Raspberry Pi) ou **carrega uma fotografia** sua, que é recortada automaticamente. O Vigil sugere a ilustração a partir do hardware detetado. A imagem aparece no notch aberto, na gaveta, na página da máquina, na análise da frota e no telemóvel. Fotografias ficam guardadas só nos dispositivos do utilizador, cifradas como o resto dos dados.

#### Página da máquina (dentro da gaveta)

Com "‹ Frota" para voltar.

**Cabeçalho:** anéis com a imagem da máquina, nome, estado, modelo e sistema, tipo de ligação, tempo ligado e temperatura. À direita, as ações principais:

- **Abrir Keel:** um clique abre um túnel cifrado e o painel do Keel no browser (`127.0.0.1`), sem portas abertas no servidor.
- **Túnel…:** lista de destinos permitidos pelo Keel (Keel, site de testes, base de dados, cache), com a permissão necessária para cada um. Cada túnel dura 30 min por omissão e fica visível no notch.
- **Terminal** (Administrador).

**Separadores:**

| Separador | Conteúdo |
|---|---|
| **Desempenho** | Gráficos de CPU, memória e rede (24 h) e tabela do sistema: modelo, sistema, kernel, memória, tempo ligado, carga, temperatura, ligação |
| **Discos** | Cada volume com espaço usado e livre, **previsão de quando enche** ao ritmo atual, leitura e escrita por segundo e saúde SMART |
| **Acessos** | Resumo do dia (acessos autorizados, tentativas bloqueadas, dispositivos com acesso) e lista dos últimos acessos: sessões no Keel, ações feitas pelo Vigil, SSH por chave, tentativas recusadas com o IP de origem e o bloqueio aplicado |
| **Serviços** | Serviços systemd e contentores Docker com estado, memória, tempo ligado e *Reiniciar* |
| **Ações** | Grelha de ações rápidas: Abrir Keel, reiniciar serviço, cópia agora, renovar HTTPS, limpar cache, ver logs, modo de manutenção (Administrador) e reiniciar servidor (crítica) |

A confirmação aparece na própria gaveta ("Reiniciar nginx em prod-web-01? Fica no registo de auditoria do Keel"). Ações normais pedem Touch ID ou Windows Hello; ações críticas pedem também o código 2FA do Keel. O resultado aparece logo a seguir.

#### Mac e PC sem Keel: o agente Vigil

Para computadores de trabalho (um Mac mini de estúdio, um PC Windows de renderização, um portátil) existe o **agente Vigil**, uma aplicação leve, assinada e notarizada (`.pkg` no macOS, `.msi` no Windows).

- Emparelha-se da mesma forma: o agente mostra um QR de uso único, lido pelo Vigil.
- Envia apenas métricas (CPU, GPU, memória, temperatura, discos, dispositivos ligados, aplicações que mais consomem), pelo mesmo canal cifrado.
- Ações limitadas a uma lista fixa e segura, sempre com pré-visualização e confirmação: libertar caches que se reconstroem sozinhas, esvaziar o lixo, ejetar um disco, reiniciar uma aplicação.
- Sem túneis, sem terminal, sem acesso a ficheiros. Na página da máquina os separadores *Serviços* passam a *Aplicações* e *Dispositivos ligados*.

#### Análise da frota (janela principal)

A janela principal abre por omissão em **Análise**, com período de 24 h, 7 d ou 30 d:

- **Indicadores:** disponibilidade, CPU médio e pico, tráfego, acessos bloqueados, alertas abertos.
- **Tabela comparativa** de todas as máquinas, com imagem, tipo de ligação (Keel ou agente), CPU, memória e disco em barras, temperatura, tempo ligado e estado. Clicar numa linha abre a máquina.
- **Tendências** de CPU das máquinas com mais carga.
- **Previsão de disco** de todas as máquinas, ordenada pela que enche primeiro.
- **Acessos:** autorizados e bloqueados por dia e os IPs com mais tentativas.
- **Alertas abertos** e **túneis em uso**, com o tempo que falta.
- **Exportar relatório PDF** do período.

Os dados históricos ficam cifrados no próprio dispositivo; nenhum servidor da X Delta Core os guarda.

#### Adicionar uma máquina

Assistente em seis passos, sempre sem escrever endereços:

1. **Tipo de máquina:** servidor com Keel, ou Mac/PC sem Keel (mostra os três passos para instalar o agente Vigil).
2. **Ler o QR code** com a câmara deste Mac ou com um telemóvel já emparelhado.
3. **Verificar:** a chave do servidor é confirmada; o utilizador escreve a password da conta Keel e o código 2FA.
4. **Personalizar:** nome, imagem (biblioteca ou fotografia), grupo ou cliente, e permissão deste dispositivo (Leitura, Operador, Administrador), com pré-visualização de como vai aparecer na gaveta.
5. **Confirmar no Keel:** o pedido só é aceite depois de autorizado no painel do próprio servidor.
6. **Concluído:** a máquina aparece de imediato como um novo ponto no notch.

#### Painel da barra de menus

Um ícone na barra de menus abre um painel com o mesmo desenho: a frota numa frase ("Tudo bem, exceto api-eu-01 com o disco a 86 %"), um mostrador de anéis pequeno por servidor, a lista "Precisa de si" e os atalhos (`⌘O` gaveta, `⌘,` Definições, `⌃⌥V` procurar).

#### Windows e Mac sem notch

A mesma fila de símbolos numa cápsula preta centrada no topo do ecrã, com a mesma legenda e a mesma gaveta. No Windows também há ícone na área de notificação. Atalho `Ctrl + Alt + V`.

#### Janela principal, Definições e primeiro uso

- **Janela principal** para tarefas longas: análise da frota, alertas, túneis, acessos, dispositivos e auditoria.
- **Definições** nativas: servidores, alertas e limites, aparência (cor de destaque, densidade, métricas dos anéis, comportamento do notch fechado: todos os sinais, só alertas ou nada), abrir ao passar o rato, som e atalho global, sempre com "repor predefinições".
- **Assistente de primeiro uso:** explica o emparelhamento por QR, pede as permissões necessárias (câmara, notificações) e escolhe entre Completo e Leve.
- **Modo demonstração** com dados fictícios, para apresentações e capturas de ecrã públicas sem expor servidores reais.

### 2.2 Mobile (Android primeiro, iOS depois)

| Separador | Conteúdo |
|---|---|
| **Frota** | A frota numa frase, o servidor que precisa de atenção em anéis grandes, os outros em anéis pequenos e os indicadores principais. Gesto de puxar para atualizar |
| **Alertas** | Lista cronológica com *Reconhecer*, *Silenciar* e *Abrir servidor* |
| **Túneis** | Túneis ativos e atalho para abrir o Keel dentro da app |
| **Conta** | Dispositivos, segurança, notificações, aparência |

**Detalhe do servidor (o "Keel no bolso")**
- Desempenho em tempo real: CPU, memória, disco, rede, carga, com gráficos de 1 h, 24 h e 7 d.
- Serviços systemd e contentores Docker com estado.
- Sites publicados, certificados HTTPS e dias até expirar.
- Última cópia de segurança.
- Ações rápidas (secção 4).
- **Abrir Keel completo:** abre o painel do servidor numa vista web segura dentro da app, através do túnel. Nunca pelo browser do sistema.

**Extras de plataforma**
- Widgets de ecrã principal (Android Glance, iOS WidgetKit), só de leitura: estado e número de alertas.
- Notificações push para alertas, sem dados sensíveis no texto por omissão.
- Bloqueio da app com biometria ou PIN.

---

## 3. Segurança

A segurança não é uma funcionalidade do Vigil: é a sua arquitetura. Princípios:

1. **Nenhuma porta aberta no servidor.** O Keel liga-se para fora; o servidor nunca aceita ligações novas por causa do Vigil.
2. **Cifra de ponta a ponta.** Só o servidor e o dispositivo conseguem ler o tráfego. O relay da X Delta Core apenas encaminha bytes cifrados.
3. **Confiança só por presença física ou sessão ativa no Keel.** Para adicionar um servidor é preciso ver o QR code dentro do Keel, saber a password e, se ativado, ter o 2FA.
4. **Chaves que não saem do dispositivo.** A identidade de cada dispositivo vive no chip de segurança: Secure Enclave (Mac e iPhone), StrongBox ou TEE (Android), TPM com Windows Hello (Windows).
5. **Nada é alterado sem confirmação.** Mantém-se o princípio do Keel.

### 3.1 Emparelhamento por QR code

```
 Keel (no servidor)                     Vigil (no dispositivo)
 ──────────────────                     ──────────────────────
 Definições › Vigil › Emparelhar
 gera token de uso único (120 s)
 mostra QR ───────────────────────────► lê o QR com a câmara
   · id do servidor                      valida a impressão digital da chave
   · impressão digital da chave           do servidor (pinning)
   · endereço do relay
   · token de uso único
                                        handshake cifrado (Noise IK) ◄──►
 pede password da conta Keel ◄───────── utilizador escreve a password
 pede código 2FA (se ativo) ◄────────── utilizador escreve o código TOTP
 mostra no Keel: "Autorizar iPhone de Leonardo?"  (confirmação no próprio painel)
 regista a chave pública do dispositivo ◄─ o dispositivo cria o par de chaves
 e o nível de permissão escolhido           no chip de segurança
 ───────────────── emparelhado ─────────────────
```

Regras:
- O token do QR é de **uso único** e expira em **120 s**. O QR muda a cada 30 s enquanto o ecrã estiver aberto.
- **Não existe** campo para escrever um endereço, IP ou token à mão. Sem QR não há emparelhamento.
- A password e o 2FA viajam dentro do canal cifrado e são validados pelo Keel. O Vigil nunca os guarda.
- O emparelhamento só fica concluído depois de **confirmado no ecrã do Keel**, o que impede que um QR fotografado por outra pessoa seja usado mais tarde.
- Cinco tentativas falhadas bloqueiam o emparelhamento durante 15 min e geram um alerta.

### 3.2 Níveis de permissão por dispositivo

Escolhidos no Keel no momento de autorizar, alteráveis a qualquer momento.

| Capacidade | Leitura | Operador | Administrador |
|---|:-:|:-:|:-:|
| Ver estado, métricas e alertas | Sim | Sim | Sim |
| Receber notificações | Sim | Sim | Sim |
| Reconhecer e silenciar alertas | Não | Sim | Sim |
| Abrir o Keel completo por túnel | Não | Sim | Sim |
| Reiniciar serviços e contentores | Não | Sim | Sim |
| Abrir túneis para outras portas | Não | Não | Sim |
| Terminal (só desktop) | Não | Não | Sim |
| Reiniciar o servidor, modo de manutenção | Não | Não | Sim |

### 3.3 Proteções em uso

| Situação | Proteção |
|---|---|
| Abrir a app | Biometria ou PIN. Bloqueio automático após 2 min em segundo plano (configurável) |
| Ação de Operador | Confirmação com biometria |
| Ação crítica (reiniciar servidor, terminal, túnel para base de dados) | Biometria **e** código 2FA do Keel, mais escrever o nome do servidor |
| Ecrãs sensíveis | Capturas de ecrã bloqueadas no Android (FLAG_SECURE) e conteúdo ocultado no seletor de apps |
| Notificações | Por omissão: "Alerta crítico num servidor". Nome do servidor e detalhe só se o utilizador ativar |
| Dispositivo com root ou jailbreak | Aviso e, por omissão, apenas modo Leitura |
| Dispositivo perdido | Revogar no Keel ou noutro dispositivo emparelhado. A chave deixa de ser aceite de imediato. Na próxima ligação, a app apaga as suas chaves |
| Sessão inativa | Sessão de túnel expira; nova ligação exige desbloqueio |

### 3.4 Transporte e túneis

- Protocolo: **Noise IK** (o mesmo princípio do WireGuard) sobre QUIC, com chaves X25519 e cifra ChaCha20-Poly1305. Chaves de sessão renovadas a cada 2 min ou 1 GB.
- **Ligação direta** quando o dispositivo e o servidor estão na mesma rede ou o NAT o permite; **via relay** caso contrário. Em ambos os casos o conteúdo está cifrado de ponta a ponta.
- **Vigil Relay:** serviço da X Delta Core alojado na UE, sem acesso ao conteúdo, que apenas liga as duas pontas. Pode ser auto-alojado por empresas (plano Equipas).
- **Túneis:**
  - Desktop: abre uma porta local em `127.0.0.1` (nunca noutra interface) que leva a um serviço do servidor, por exemplo o Keel, uma base de dados ou um site de testes.
  - Mobile: abre o Keel dentro da app; outros túneis só para apps no próprio dispositivo, com aviso.
  - Cada túnel tem **duração limitada** (30 min por omissão, máximo 8 h), é visível na cápsula e no painel, e pode ser fechado a qualquer momento.
  - Destinos permitidos definidos no Keel (lista de permissões por servidor). Por omissão, apenas o próprio Keel.
- **Auditoria:** cada ligação, túnel e ação fica registada no Keel com dispositivo, utilizador, hora e resultado. O registo é só de acréscimo e não pode ser editado.

### 3.5 Notificações push

O Keel envia o alerta cifrado com a chave do dispositivo → Vigil Relay → APNs (Apple) ou FCM (Google). O texto só é decifrado no próprio dispositivo (Notification Service Extension no iOS, serviço de mensagens no Android). A Apple, a Google e a X Delta Core veem apenas um envelope cifrado.

---

## 4. Ações rápidas

| Ação | Desktop | Mobile | Permissão | Confirmação |
|---|:-:|:-:|---|---|
| Abrir Keel (painel completo) | Sim | Sim | Operador | Biometria |
| Abrir túnel para porta | Sim | Limitado | Administrador | Biometria + 2FA |
| Reiniciar serviço systemd | Sim | Sim | Operador | Biometria |
| Reiniciar / parar contentor Docker | Sim | Sim | Operador | Biometria |
| Ver logs recentes (200 linhas) | Sim | Sim | Operador | Nenhuma |
| Fazer cópia de segurança agora | Sim | Sim | Operador | Biometria |
| Renovar certificado HTTPS | Sim | Sim | Operador | Biometria |
| Ativar modo de manutenção | Sim | Sim | Administrador | Biometria + 2FA |
| Terminal | Sim | Não | Administrador | Biometria + 2FA |
| Reiniciar servidor | Sim | Sim | Administrador | Biometria + 2FA + escrever o nome |

Todas as ações são executadas pelo Keel (o Vigil só pede). O Keel mostra o resultado e regista-o.

---

## 5. Arquitetura

```
 ┌──────────────── Servidor do cliente ────────────────┐
 │  Keel                                               │
 │   ├─ Módulo Vigil                                   │
 │   │    · emparelhamento e registo de dispositivos   │
 │   │    · permissões e auditoria                     │
 │   │    · túneis (lista de permissões)               │
 │   └─ Ligação de saída ──────────────┐               │
 └─────────────────────────────────────┼───────────────┘
                                       │ Noise IK / QUIC (cifrado ponta a ponta)
                         ┌─────────────▼─────────────┐
                         │  Vigil Relay (UE)         │──► APNs / FCM (push cifrado)
                         │  só encaminha bytes       │
                         └─────────────▲─────────────┘
                                       │
        ┌──────────────────────────────┼──────────────────────────────┐
  ┌─────┴──────┐                ┌──────┴──────┐                ┌──────┴──────┐
  │ Vigil macOS │                │Vigil Windows│                │Vigil Android│  (iOS depois)
  └─────────────┘                └─────────────┘                └─────────────┘
          (ligação direta sem relay quando a rede o permite)
```

### 5.1 Componentes e tecnologia proposta

| Componente | Responsabilidade | Tecnologia |
|---|---|---|
| **vigil-core** | Protocolo, cifra, túneis, armazenamento seguro, sincronização de estado. Partilhado por todas as plataformas | Rust (`snow` para Noise, `quinn` para QUIC), exposto às apps com UniFFI |
| **App macOS** | Notch, legenda, gaveta, barra de menus, janela principal, túneis locais | Nativa em Swift: SwiftUI para a interface e AppKit (`NSPanel` sem moldura, acima da barra de menus) para o notch, com Core Animation nas transições. É a única forma de a faixa ficar colada ao notch com fluidez |
| **App Windows** | Cápsula no topo, área de notificação, gaveta, janela principal | WinUI 3 (C#) ou Tauri 2 com React + TypeScript; janela sem moldura, sempre por cima, Windows Hello para confirmações |
| **App Android** | Interface, notificações, widgets, biometria | Kotlin + Jetpack Compose, BiometricPrompt, chaves no Android Keystore (StrongBox) |
| **App iOS** | Igual, numa fase posterior | SwiftUI, LocalAuthentication, Secure Enclave, WidgetKit |
| **Módulo Vigil no Keel** | Emparelhamento, dispositivos, permissões, execução de ações, auditoria, ligação ao relay | Python, no mesmo runtime do Keel (FastAPI) |
| **Vigil Relay** | Encontro entre pontas, encaminhamento cifrado, envio de push | Rust, sem estado persistente, várias regiões UE |

### 5.2 Dados no dispositivo

- Guardado: lista de servidores emparelhados (nome, impressão digital, permissões), preferências, cache das últimas métricas (24 h) para mostrar algo sem rede.
- Cifrado em repouso com chave do chip de segurança.
- Nunca guardado: passwords, códigos 2FA, conteúdo de ficheiros, variáveis de ambiente, credenciais de bases de dados.

### 5.3 Dados no Keel (módulo Vigil)

| Entidade | Campos essenciais |
|---|---|
| `vigil_device` | id, nome, plataforma, chave pública, permissão, emparelhado_em, último_contacto, revogado_em |
| `vigil_pairing` | token (hash), expira_em, tentativas, estado |
| `vigil_tunnel_rule` | id, destino (host:porta), descrição, permissão mínima |
| `vigil_session` | id, device_id, início, fim, origem (direta/relay) |
| `vigil_audit` | tempo, device_id, utilizador, ação, alvo, resultado |

### 5.4 Protocolo (mensagens principais)

| Mensagem | Sentido | Uso |
|---|---|---|
| `pair.begin` / `pair.auth` / `pair.confirm` | dispositivo ↔ Keel | Emparelhamento (QR, password, 2FA, confirmação no Keel) |
| `state.subscribe` | dispositivo → Keel | Recebe métricas a cada 2 s com o painel aberto, a cada 60 s em segundo plano |
| `alert.push` | Keel → dispositivo | Alerta novo (também via push) |
| `alert.ack` / `alert.silence` | dispositivo → Keel | Reconhecer ou silenciar |
| `action.request` | dispositivo → Keel | Pedido de ação com prova de biometria e, se exigido, 2FA |
| `tunnel.open` / `tunnel.close` | dispositivo ↔ Keel | Abrir ou fechar túnel |
| `device.revoke` | qualquer → Keel | Revogar um dispositivo |

---

## 6. Alertas

Regras por omissão, avaliadas pelo próprio Keel (não dependem do Vigil estar aberto):

| Regra | Condição | Severidade |
|---|---|---|
| Servidor sem contacto | Keel sem ligação ao relay durante 90 s | Crítica |
| Serviço parado | Serviço monitorizado inativo | Crítica |
| Site em baixo | Site publicado não responde 3 vezes seguidas | Crítica |
| Disco quase cheio | Uso acima de 90 % durante 10 min | Alta |
| Memória esgotada | Uso acima de 95 % durante 5 min | Alta |
| Certificado a expirar | Menos de 7 dias | Alta |
| Cópia de segurança falhada | Última cópia com erro ou com mais de 26 h | Média |
| CPU elevada | Acima de 90 % durante 15 min | Média |
| Keel desatualizado | Mais de 2 versões de atraso | Baixa |

"Servidor sem contacto" é detetado pelo relay (deixa de receber o sinal de vida) e enviado por push, porque o servidor pode estar desligado.

Modo **Não incomodar** por horário, com exceção configurável para alertas críticos.

---

## 7. Interface

Mesma identidade do Keel, de xdeltacore.com e do perfil Leonwardo:

| Token | Valor |
|---|---|
| Fundo | `#07090A` |
| Superfície | `#0D1113` / `#12171A` |
| Linhas | `#1E2529` |
| Texto | `#ECEFEC` (principal), `#8C9699` (secundário) |
| Destaque | Dourado `#DFBD72` |
| Estado operacional | Verde-salva `#9DC9B2` |
| Estado aviso | Âmbar `#E7B75F` |
| Estado crítico | Coral `#F4AFA3` |
| Manutenção | Azul-ardósia `#8FA8C8` |
| Tipografia | Manrope (interface), Fraunces itálico (títulos de destaque), JetBrains Mono (valores técnicos) |

- A faixa do notch e a gaveta são sempre pretas (`#000`) para se fundirem com o notch. Os anéis usam dourado (CPU), marfim (memória) e verde-salva (disco); âmbar e coral substituem qualquer cor quando há aviso ou falha.
- Movimento: abertura do painel com mola (≈ 320 ms), métricas com transições suaves; tudo respeita "reduzir movimento".
- Modo claro disponível no mobile; o desktop segue o sistema, mas a cápsula fica sempre preta.

---

## 8. Oferta comercial (proposta)

| Plano | Para quem | Inclui |
|---|---|---|
| **Vigil Free** | Uso pessoal | 1 servidor, 1 dispositivo, estado e alertas, só Leitura |
| **Vigil Pro** | Profissionais e pequenas empresas | Servidores e dispositivos ilimitados, ações rápidas, túneis, terminal no desktop, widgets |
| **Vigil Equipas** | Agências e equipas de TI | Tudo do Pro, utilizadores com papéis, escala de serviço, escalonamento de alertas, relay auto-alojado, relatórios de disponibilidade e SLA |

Incluído em todos os contratos de manutenção da X Delta Core.

---

## 9. Plano de entrega

| Fase | Duração | Entregas | Critério de conclusão |
|---|---|---|---|
| **0 · Protocolo** | 3 semanas | vigil-core (Noise + QUIC), Vigil Relay, módulo Vigil no Keel, emparelhamento por QR | Emparelhar e receber métricas num protótipo de linha de comandos, com auditoria no Keel |
| **1 · macOS** | 5 semanas | Notch com símbolos, legenda, gaveta com anéis, página do servidor, barra de menus, túnel para o Keel | Abrir o Keel de um servidor remoto em 2 cliques, sem portas abertas |
| **2 · Windows** | 2 semanas | Cápsula no topo, área de notificação, Windows Hello | Paridade com o macOS |
| **3 · Android** | 5 semanas | App completa, push cifrado, widgets, biometria, StrongBox | Reiniciar um serviço a partir do telemóvel com biometria, registado no Keel |
| **4 · Segurança** | 2 semanas | Auditoria externa de segurança e testes de intrusão ao protocolo e ao relay | Nenhuma falha crítica ou alta aberta |
| **5 · iOS** | 4 semanas | App iOS, WidgetKit, Notification Service Extension | Paridade com o Android, publicada na App Store |
| **6 · Equipas** | contínuo | Papéis, escalonamento, relatórios SLA, relay auto-alojado | Primeiro cliente de equipa em produção |

---

## 10. Indicadores de sucesso

- Do QR code ao primeiro gráfico: **menos de 60 s**.
- Alerta crítico no dispositivo: **menos de 10 s** depois de detetado pelo Keel.
- Abrir o Keel por túnel no desktop: **menos de 3 s**.
- **Zero** portas abertas nos servidores por causa do Vigil.
- **Zero** ações executadas sem confirmação e registo de auditoria.

---

## 11. Riscos e decisões em aberto

| Tema | Risco / pergunta | Proposta |
|---|---|---|
| Notch no macOS | A Apple não oferece uma API oficial para o notch | `NSPanel` nativo no nível acima da barra de menus, posicionado com `NSScreen.auxiliaryTopLeftArea` e `auxiliaryTopRightArea`; a app só redesenha quando chegam dados novos (consumo em repouso quase nulo). Recurso automático a uma cápsula normal em ecrãs sem notch |
| Revisão da App Store | Apps com terminal e túneis podem ser questionadas | Terminal só no desktop. No iOS, túneis apenas para a vista do Keel dentro da app |
| Custo do relay | Tráfego dos túneis passa pelo relay quando não há ligação direta | Ligação direta sempre que possível; limite de tráfego no plano Free |
| Perda de acesso | Utilizador perde o único dispositivo e a password | O Keel no servidor continua acessível pelo browser; recuperação feita aí |
| Servidores Linux sem Keel | Clientes com infraestrutura própria | O agente Vigil (já previsto para macOS e Windows) ganha uma versão Linux só de leitura; para ações, instalar o Keel |

---

<sub>X Delta Core · Estratégia, Design, Engenharia · Especificação de produto. Substitui o documento "XDC Sentinel" (v1.0).</sub>

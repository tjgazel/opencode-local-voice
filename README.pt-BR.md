# opencode-local-voice

![Os botões Talk e Voice acima da caixa de mensagem](docs/images/social-post-pt-BR.png)

[English](README.md) · **Português (Brasil)**

Conversa por voz com o **OpenCode Desktop**, **100% local e na CPU**: não usa a placa de vídeo e nada do áudio sai do seu computador.
Feito e testado em **português do Brasil**, mas o idioma e a voz são configuráveis.

- **Falar**: botão acima da caixa de mensagem, ou **segure o Alt direito**, fale e solte: o texto é colado onde está o cursor.
- **Resposta por voz**: botão **Voz: ligada/desligada**. Ligado, o OpenCode lê as respostas novas em voz alta, na **velocidade da fala** que você escolher (0,5 a 2,0).
- **MCP `voice`**: ferramentas `converse` (fala e já escuta a resposta, numa chamada só), `speak`, `listen` e `voice_state`, para o próprio agente conversar por voz.
- **Os textos dos botões seguem o idioma do OpenCode** (inglês por padrão; português e espanhol incluídos).

Voz: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx)), vozes pt-BR `pf_dora`, `pm_alex` e `pm_santa`.
Reconhecimento: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (modelo `small`, int8). O fim da sua fala é achado com o detector de fala [Silero VAD](https://github.com/snakers4/silero-vad), que já vem com ele.

> **Projeto experimental e independente.** Não tem relação com o OpenCode nem com a Anomaly.
> O plugin usa a API de plugins de GUI do OpenCode Desktop, que é experimental e pode mudar.
> Testado no Windows 11, com OpenCode Desktop 2.6.1 e teclado ABNT2. **O instalador do Linux ainda não foi testado e o suporte ao macOS é experimental** (ninguém rodou em um Mac ainda); relatos e correções são bem-vindos.

## Funciona no CLI do OpenCode?

Em parte. O **servidor MCP** (`converse`, `speak` / `listen`, para o agente conversar por voz), o **atalho de segurar para falar** (cola onde estiver o foco, inclusive no terminal) e os **comandos de barra `/voice`** (serviço, respostas por voz, velocidade da fala, voz, pronúncias, atualização: veja [abaixo](#comandos-de-barra-no-terminal-do-opencode-cli))
funcionam com o CLI. Os **botões** e a **leitura automática das respostas** fazem parte do plugin do Desktop, então exigem o OpenCode Desktop.

## Como fica

Os botões **Falar** e **Voz** ficam acima da caixa de mensagem (na imagem, com o OpenCode em inglês: **Talk** e **Voice**):

![Os botões Talk e Voice acima da caixa de mensagem](docs/images/composer-full.png)

Em **Configurações → Preferências**, a seção **Voz local** no fim da página tem o seletor de voz, o campo **Velocidade da fala** (de 0,5 a 2,0, com botão **Ouvir**), os botões **Iniciar / Parar / Reiniciar** do serviço de voz, o campo **Porta** e a linha **Versão do plugin** com a verificação de atualizações (na imagem, em inglês):

![A seção Local Voice em Preferências: voz, velocidade da fala, botões do serviço, porta, pronúncia e versão do plugin](docs/images/settings-voice.png)

## Requisitos

- Windows 10/11, Linux (X11 para o atalho global; no Wayland os botões e o MCP funcionam, o atalho não) ou macOS (experimental)
- OpenCode Desktop **2.6.1 ou mais novo** (para os botões)
- Python **3.10 a 3.14** (no Windows, com "Add to PATH"; no Debian/Ubuntu também `python3-venv`)
- Só no Linux: PortAudio (`libportaudio2`), mais `xdotool` e `xclip` para colar no X11 (`wl-clipboard` e `wtype` no Wayland)
- Só no macOS: Python do Homebrew ou do python.org. O macOS pede acesso ao **Microfone** e, para o atalho e a colagem, **Acessibilidade** e **Monitoramento de Entrada** (Ajustes do Sistema → Privacidade e Segurança). A tecla "Alt direito" é a tecla **Option direita**.
- Um microfone e alto-falantes
- Cerca de **1,2 GB** de disco e internet na instalação (modelos)

## Instalação

```powershell
git clone https://github.com/tjgazel/opencode-local-voice.git
cd opencode-local-voice
.\install.ps1          # Windows (PowerShell)
```

```bash
./install.sh           # Linux ou macOS (opções: --install-dir, --config, --no-register, --skip-models, --voice, --whisper)
```

O instalador:
1. cria uma pasta `local-voice` ao lado do seu `opencode.json`, ou seja, `%USERPROFILE%\.config\opencode\local-voice` (Linux: `~/.config/opencode/local-voice`),
   com um ambiente Python isolado, e instala os pacotes. Tudo fica nessa pasta única (scripts, plugin, configuração, log, modelos e o ambiente Python);
2. baixa os modelos: Kokoro (o modelo int8 de ~92 MB, do repositório `kokoro-onnx` no GitHub) e Whisper `small` (~460 MB, do Hugging Face);
3. registra o MCP `voice` e o plugin no `opencode.json` global (`%USERPROFILE%\.config\opencode\opencode.json`), com **backup** antes;
4. não altera mais nada no sistema.

Depois: feche e reabra o OpenCode Desktop e, em **Settings → Extensions → Plugins** (Configurações → Extensões → Plugins),
aprove **Local Voice** (ele pede `process`, para iniciar o serviço local, e `network`, para falar com `127.0.0.1`).

Se o seu `opencode.json` tiver comentários (JSONC), o instalador não o altera e mostra o trecho para colar à mão.
Opções: `-InstallDir`, `-ConfigPath`, `-NoRegister`, `-SkipModels`.

## Uso

| Ação | Como |
|---|---|
| Ditar pelo botão | Clique em **Falar**, fale, clique de novo: o texto é colado no prompt |
| Ditar de qualquer lugar | Segure o **Alt direito** (~0,4 s até o bipe agudo), fale, solte (bipe grave) |
| Ouvir as respostas | Clique em **Voz: desligada** para ligar |
| Parar de falar | Botão **Parar voz** (aparece enquanto fala) |

Os botões só aparecem em sessões já criadas (depois da primeira mensagem); o atalho do Alt direito funciona sempre.
Apertar outra tecla junto com o Alt cancela o ditado, então Alt+Tab e afins continuam normais.

## Escolher a voz e o idioma

O download do Kokoro já traz **todas as 54 vozes**, então trocar de voz nunca exige novo download.
O idioma da fala e o idioma da escuta (Whisper) acompanham a voz escolhida.

| Idioma | Vozes |
|---|---|
| Português (Brasil) `pt-br` | `pf_dora` (padrão), `pm_alex`, `pm_santa` |
| Inglês (EUA) `en-us` | `af_heart`, `af_bella`, `af_nicole`, `af_sarah`, `af_sky`, `af_alloy`, `af_aoede`, `af_jessica`, `af_kore`, `af_nova`, `af_river`, `am_adam`, `am_echo`, `am_eric`, `am_fenrir`, `am_liam`, `am_michael`, `am_onyx`, `am_puck`, `am_santa` |
| Inglês (Reino Unido) `en-gb` | `bf_alice`, `bf_emma`, `bf_isabella`, `bf_lily`, `bm_daniel`, `bm_fable`, `bm_george`, `bm_lewis` |
| Espanhol `es` | `ef_dora`, `em_alex`, `em_santa` |
| Francês `fr-fr` | `ff_siwis` |
| Italiano `it` | `if_sara`, `im_nicola` |
| Hindi `hi` | `hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi` |
| Japonês `ja` | `jf_alpha`, `jf_gongitsune`, `jf_nezumi`, `jf_tebukuro`, `jm_kumo` |
| Chinês (mandarim) `cmn` | `zf_xiaobei`, `zf_xiaoni`, `zf_xiaoxiao`, `zf_xiaoyi`, `zm_yunjian`, `zm_yunxi`, `zm_yunxia`, `zm_yunyang` |

(`f` = feminina, `m` = masculina. A qualidade varia por idioma; inglês e português têm mais dados de treino.)

**Na instalação**

```powershell
.\install.ps1 -Voice pm_alex -WhisperModel base       # Windows
```
```bash
./install.sh --voice pm_alex --whisper base           # Linux
```

`-WhisperModel` / `--whisper` é o tamanho do reconhecimento de fala: `tiny`, `base`, `small` (padrão, ~460 MB), `medium` ou `large-v3`.
Maior = mais preciso e mais lento na CPU.

**Depois, sem reinstalar**, com o serviço no ar (ele sobe sozinho quando você usa um botão):

```powershell
Invoke-RestMethod http://127.0.0.1:38217/voices                                   # lista as vozes
Invoke-RestMethod http://127.0.0.1:38217/state -Method Post -ContentType application/json -Body '{"voice":"pm_alex"}'
```

A escolha fica salva no `voice_config.json` (veja abaixo), que também pode ser editado à mão.

## Configuração

Arquivo `voice_config.json` na pasta de instalação, ou seja, `%USERPROFILE%\.config\opencode\local-voice\voice_config.json` (criado no primeiro ajuste):

```json
{
  "port": 38217,
  "auto_speak": false,
  "language": "pt-br",
  "voice": "pf_dora",
  "stt_language": "pt",
  "stt_prompt": "",
  "stt_corrections": {},
  "vad": true,
  "save_audio": false,
  "speed": 1.0,
  "input_device": null,
  "output_device": null,
  "whisper_model": "small",
  "max_chars": 1200,
  "pronunciations": {},
  "hotkey": { "enabled": true, "key": "ralt", "hold_ms": 400 }
}
```

- `pronunciations`: suas próprias grafias para palavras que a voz lê mal, ex.: `{"kubernetes": "cubernétis"}`. O jeito fácil é em **Configurações → Preferências → Voz local → Pronúncia**: digite a palavra, digite como ela deve soar (escreva do jeito que se fala), clique em **Adicionar** e use **Ouvir** para conferir. Vale na hora, sem reiniciar; as palavras que você adiciona aparecem numa lista com **Ouvir** e **Remover**. As suas palavras ganham da lista pronta (cerca de 40 termos técnicos em inglês para a voz em português). Palavras inteiras, sem diferenciar maiúsculas; as suas valem mais que a lista embutida e funcionam em qualquer idioma.
  Com voz em português, termos técnicos comuns em inglês (deploy, commit, push, branch, GitHub, API...) já têm uma grafia embutida; são aproximações feitas de ouvido, então corrija as que soarem estranhas.

  **Como escrever uma boa grafia** (como um brasileiro fala a palavra, escrita do jeito português): palavra que termina em consoante ganha um `i` (`push` → `púchi`, `log` → `lógui`); `ch` é `ch`, `j`/`ge` é `j`, c/k duro antes de e ou i é `qu`, g duro antes de e ou i é `gu`; *a* longo do inglês → `êi`, *i* longo → `ái`, *o* longo → `ôu`, *ow/ou* → `áu`, *u* longo → `iú`; `w` → `u`, `y` no início → `i`, `h` no início → `rr`; `-er` fica `er`, `-ing` → `in`. O acento marca a sílaba forte. Duas coisas que a voz erra: **nunca deixe uma letra acentuada sozinha** (`á pê í` é lido como "í agudo"; escreva `á pê i`), e escreva siglas pelos nomes das letras em português (`api` → `á pê i`). A lista completa das regras e as grafias extras estão em `src/pronunciations_pt.py`; ele é o último recurso, então toda outra lista e as suas próprias palavras valem mais.

- `language` / `voice`: idioma e voz do Kokoro. Português do Brasil: `pt-br` com `pf_dora`, `pm_alex` ou `pm_santa`.
- `speed`: quão rápido a voz fala, de `0.5` a `2.0` (`1.0` é o normal; de `1.1` a `1.25` soa natural; o Kokoro recusa valores fora dessa faixa). O jeito fácil é em **Configurações → Preferências → Voz local → Velocidade da fala** ou com `/voice speed 1.2`; vale na próxima fala, sem reiniciar.
- `stt_language`: código de idioma do Whisper (`pt`, `en`, `es`...) ou `null` para detectar sozinho.
- `stt_prompt`: palavras que o Whisper deve escrever certo, ex.: `"deploy, commit, kubectl, OpenCode"` (até ~400 caracteres). Ajuda com termos em inglês no meio da fala em português.
- `stt_corrections`: correções aplicadas ao que você falou, ex.: `{"cubernetes": "kubernetes"}`. Palavras inteiras, maiúsculas ou minúsculas; é o espelho de `pronunciations`.
- `vad`: `true` (padrão) usa o detector de fala Silero para decidir quando você parou de falar no `listen` / `converse`, o que lida melhor com ruído de fundo do que só o volume. `false` volta ao limiar de volume.
- `save_audio`: `true` guarda as últimas 30 gravações em WAV na pasta `audio` da pasta de instalação, para descobrir por que uma palavra foi ouvida errado. Desligado por padrão (nada é guardado).
- `input_device` / `output_device`: parte do nome do dispositivo (ex.: `"Realtek"`) ou o índice. `null` usa o padrão do Windows.
- `hotkey.key`: `lalt`, `ralt`, `lctrl`, `rctrl`, `lshift`, `rshift`, `f9` a `f12`, `capslock`. Para desligar: `"enabled": false`.
- Reinicie o serviço depois de editar o arquivo à mão: `Invoke-RestMethod http://127.0.0.1:38217/quit -Method Post`
  (ele é iniciado de novo sozinho quando você usa um botão).

## Como funciona

```
OpenCode Desktop ── plugin "Local Voice" (botões) ────────┐
OpenCode (agente) ── MCP "voice" (converse/speak/listen) ─┼─► serviço local  127.0.0.1:38217
Alt direito (atalho global) ──────────────────────────────┘      Kokoro (fala) + faster-whisper (escuta), na CPU
```

O serviço escuta **somente em 127.0.0.1**. Nada é enviado para fora; a internet só é usada na instalação, para baixar os modelos.
O log é o `voice.log` na pasta de instalação.

## Solução de problemas

- **Botões não aparecem**: confirme a aprovação em Settings → Extensions → Plugins e reabra o Desktop. Em sessão nova só aparecem após a primeira mensagem.
- **Atalho não grava**: veja o `voice.log` (cada etapa do atalho é registrada). Apps abertos como administrador podem bloquear o atalho global.
- **Microfone errado**: ajuste `input_device` no `voice_config.json`.
- **Uma palavra é lida errado**: ensine em **Configurações → Preferências → Voz local → Pronúncia** ou com `/voice pronunciation add <palavra> <como soa>` (veja as regras em [Configuração](#configuração)).
- **Uma palavra é ouvida errado**: coloque no `stt_prompt` (o Whisper passa a escrevê-la certo) ou corrija depois com `stt_corrections`. Ligue `save_audio` para guardar as últimas gravações e ouvir o que foi captado de verdade.
- **Ele corta a sua fala, ou nunca para de ouvir**: o fim da fala é achado por um detector de fala (`"vad": true`). Numa sala muito barulhenta tente `"vad": false`, e no `listen` / `converse` o agente pode passar um `silence_seconds` maior.
- **Voz travada ou muda**: abra **Configurações → Preferências → Voz local** e clique em **Reiniciar**. Se o serviço travar e não responder, o Reiniciar encerra o processo e o inicia de novo.
  O mesmo no terminal do OpenCode (CLI): `/voice server restart` (também `start`, `stop`), veja [Comandos de barra](#comandos-de-barra-no-terminal-do-opencode-cli).
- **Porta ocupada**: o serviço escuta na 38217 por padrão. Se outro programa usar essa porta, digite outra (1024 a 65535) em **Configurações → Preferências → Voz local → Porta** e clique em **Aplicar**.
  O serviço reinicia na porta nova; ela fica salva como `"port"` no `voice_config.json`, e o MCP e o plugin acompanham.

## Comandos de barra no terminal do OpenCode (CLI)

O Desktop tem uma tela de configurações; a interface de terminal (a CLI `opencode`) não tem. Por isso o instalador também coloca um pequeno plugin que dá à CLI os mesmos controles, como o comando de barra `/voice`, digitado dentro do próprio OpenCode. Nada é adicionado ao seu `PATH` e não há o que configurar. Ele mostra a resposta numa notificação, sem mandar nada para o modelo (então não gasta tokens).

| Digite | O que faz |
|---|---|
| `/voice status` (ou só `/voice`) | Serviço rodando ou não, porta, respostas por voz, voz, versão |
| `/voice server start` / `stop` / `restart` | O serviço de voz |
| `/voice server port 38300` | Troca a porta do serviço |
| `/voice replies on` / `off` | Liga ou desliga as respostas por voz |
| `/voice silence` | Para de falar agora (as respostas continuam ligadas) |
| `/voice speed` / `/voice speed 1.2` | Mostra / muda a velocidade da fala (0,5 a 2,0; 1,0 é o normal) |
| `/voice voice list` / `/voice voice set pm_alex` | Mostra / troca a voz |
| `/voice pronunciation list` | Suas pronúncias |
| `/voice pronunciation add deploy diplói` | Adiciona uma (use "aspas duplas" em volta de uma frase); `remove <palavra>` tira, `hear <texto>` fala um texto em voz alta |
| `/voice plugin check` / `update` | Procura uma versão nova / instala |
| `/voice help` | O que cada comando faz, com um exemplo, em português, inglês ou espanhol (acompanha o idioma do sistema; os comandos em si são sempre em inglês) |

As respostas dizem o que aconteceu (por exemplo, que as respostas por voz foram ligadas e serão lidas em voz alta), e um comando errado mostra um exemplo de como digitar. As mesmas ações estão na paleta de comandos (grupo **Voz local**), incluindo falar mais devagar, normal ou mais rápido, a lista de vozes e as suas pronúncias. O plugin fica em `~/.config/opencode/plugins/local-voice/` e é atualizado quando você atualiza; o desinstalador o remove. Ele precisa do [Bun](https://bun.sh), que a CLI do OpenCode usa para rodar plugins em TypeScript (veja a documentação de plugins do OpenCode se o `/voice` não aparecer). Feche e abra a CLI depois de instalar.

Para deixar o servidor MCP fora das sessões sem desinstalar nada, ponha `"disabled": true` na entrada `voice` de `mcp.servers` no `opencode.json` e reinicie o OpenCode (ou desligue por enquanto com a barra de espaço no diálogo `/mcps`). Os botões das configurações e o serviço continuam funcionando; `/voice server stop` encerra o serviço.

## Atualizar

**Pelo OpenCode:** em **Configurações → Preferências → Voz local**, a linha **Versão do plugin** mostra a versão instalada. Clique em **Verificar atualizações**; se houver uma versão mais nova, aparece o botão **Atualizar para X**, e nada é instalado até você clicar nele. Ele baixa essa versão (release) deste repositório no GitHub (só tags no formato `vX.Y.Z`), roda o instalador dela sobre a sua pasta de instalação (configurações e modelos são mantidos) e registra o que fez em `update.log`. Depois, feche e abra o OpenCode. Nada é verificado em segundo plano: o GitHub só é consultado quando você clica no botão.

**No terminal do OpenCode (CLI), sem precisar do Desktop:** digite `/voice plugin check` para ver se há versão mais nova (ele só consulta o GitHub) e `/voice plugin update` para instalar. É o mesmo que o botão: configurações e modelos são mantidos, o serviço de voz reinicia se estava rodando, e tudo é registrado em `update.log`. Depois, feche e abra o OpenCode.

**À mão:** baixe a versão mais nova e rode o instalador de novo. Ele mantém o seu `voice_config.json` e os modelos já baixados, para o serviço em execução para o código novo valer, e faz backup do `opencode.json` antes de registrar outra vez:

```powershell
cd opencode-local-voice
git pull
.\install.ps1          # Linux: ./install.sh
```

Depois reinicie o OpenCode Desktop. Se ele pedir para aprovar o plugin de novo, aprove.

## Desinstalar

```powershell
.\uninstall.ps1
```

Para o serviço, remove o MCP e o plugin do `opencode.json` (com backup) e apaga a pasta de instalação.
O modelo Whisper fica no cache do Hugging Face; `-RemoveWhisperCache` também o apaga.

## Créditos e licenças

Este repositório: MIT. Os modelos e bibliotecas têm licenças próprias (confira antes de redistribuir):
Kokoro-82M (hexgrad), kokoro-onnx (thewh1teagle), faster-whisper (SYSTRAN), Whisper (OpenAI) e Silero VAD (snakers4, MIT; vem junto com o faster-whisper).
Parte das grafias embutidas em português do Brasil vem do [tts-ptbr](https://github.com/peterwkdev-creator/tts-ptbr) (MIT) e do [dizione-ptbr](https://github.com/SemFence/dizione-ptbr) (Apache-2.0); ainda não foram conferidas de ouvido.
Os modelos não estão neste repositório: são baixados das fontes originais durante a instalação.

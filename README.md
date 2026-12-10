# YT Downloader

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-Powered-FF0000?style=flat-square&logo=youtube&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)

Aplicação web moderna e leve para baixar **vídeos do YouTube (16:9)** e **YouTube Shorts (9:16)** em todas as resoluções disponíveis ou extrair apenas o **áudio em MP3**, com acompanhamento de progresso em tempo real.

---

## Sumário

- [Visão Geral](#-visão-geral)
- [Funcionalidades](#-funcionalidades)
- [Arquitetura e Fluxo](#-arquitetura-e-fluxo)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação e Execução](#-instalação-e-execução)
- [Como Usar](#-como-usar)
- [Referência da API](#-referência-da-api)
- [Testes](#-testes)
- [Licença e Aviso Legal](#-licença-e-aviso-legal)

---

## Visão Geral

O **YT Downloader** combina um backend assíncrono em **FastAPI** com o motor de extração **`yt-dlp`** e pós-processamento via **FFmpeg**, servindo uma interface web **SPA (Single Page Application)** em dark mode sem necessidade de frameworks frontend externos ou etapas de build.

Ao informar a URL de um vídeo ou Short, o sistema consulta todos os formatos de vídeo e áudio disponíveis, agrupa as resoluções (incluindo taxas de quadros acima de 30 FPS, como `1080p60`), inicia downloads em segundo plano por meio de *jobs* e disponibiliza o arquivo final diretamente para download no navegador.

---

## Funcionalidades

- **Suporte completo a YouTube**: vídeos tradicionais (`16:9`), YouTube Shorts (`9:16`), lives e links curtos (`youtu.be`).
- **Listagem de todas as resoluções**: exibe todas as qualidades disponíveis para o vídeo (de `144p` até `4K`/`8K`, incluindo `60fps`), com estimativa de tamanho.
- **Melhor qualidade automática**: opção rápida para baixar e mesclar automaticamente o melhor stream de vídeo + melhor stream de áudio em `.mp4`.
- **Extração de áudio (MP3)**: converte e exporta apenas o áudio em `MP3` a `192 kbps`.
- **Progresso em tempo real**: acompanha percentual concluído, velocidade de download, tempo restante estimado (ETA) e bytes transferidos via polling.
- **Múltiplos downloads simultâneos**: fila de *jobs* assíncrona em memória que permite iniciar vários downloads ao mesmo tempo.
- **Interface Dark Mode responsiva**: visual inspirado no YouTube, com notificações toast, badges de formato (Shorts vs. 16:9) e gerenciamento de arquivos concluídos.
- **Execução com 1 clique no Windows**: inclui script `iniciar.bat` que sobe o servidor e abre o navegador automaticamente.

---

## Arquitetura e Fluxo

```mermaid
flowchart LR
    User["Navegador (SPA HTML/JS)"] -->|"POST /api/info"| API["FastAPI (app/api.py)"]
    API -->|"Thread Pool"| YDL["yt-dlp (app/downloader.py)"]
    User -->|"POST /api/download"| API
    API -->|"asyncio.create_task"| Job["Job em Memória (_jobs)"]
    Job -->|"Download + Progress Hook"| YDL
    YDL -->|"Mescla vídeo/áudio ou extrai MP3"| FFmpeg["FFmpeg"]
    FFmpeg -->|"Salva arquivo final"| Disk[("downloads/")]
    User -->|"Polling GET /api/jobs/{id}"| API
    User -->|"GET /api/file/{id}"| API
    API -->|"FileResponse"| Disk
```

### Como os módulos se dividem

| Camada | Arquivo | Responsabilidade |
| :--- | :--- | :--- |
| **Entrada** | [`main.py`](main.py) | Inicializa o servidor `uvicorn` na porta `8765`. |
| **API HTTP** | [`app/api.py`](app/api.py) | Expõe as rotas REST, serve o frontend estático e entrega/remove arquivos concluídos. |
| **Serviço de Download** | [`app/downloader.py`](app/downloader.py) | Integra com `yt_dlp`, descobre o FFmpeg, gerencia `_jobs` e atualiza o progresso via hooks. |
| **Frontend** | [`app/static/index.html`](app/static/index.html) | Interface SPA completa (HTML + CSS + JavaScript puro) com controle de estado e polling. |

---

## Estrutura do Projeto

```text
yt-downloader/
├── app/
│   ├── __init__.py          # Inicialização do pacote
│   ├── api.py               # Rotas FastAPI e entrega de arquivos
│   ├── downloader.py        # Lógica yt-dlp, detecção do FFmpeg e jobs
│   └── static/
│       └── index.html       # Frontend SPA (Dark Mode)
├── downloads/
│   └── .gitkeep             # Diretório de saída dos vídeos/áudios baixados
├── tests/
│   └── test_app.py          # Testes automatizados da API e helpers
├── .env.example             # Modelo de configuração (FFMPEG_LOCATION)
├── .gitignore               # Ignora mídia baixada, cache Python e .env
├── iniciar.bat              # Atalho Windows para iniciar servidor e navegador
├── LICENSE                  # Licença MIT
├── main.py                  # Ponto de entrada do servidor (porta 8765)
├── README.md                # Documentação do projeto
└── requirements.txt         # Dependências Python
```

---

## Pré-requisitos

1. **Python 3.10 ou superior**
2. **FFmpeg** (necessário para mesclar vídeo + áudio em resoluções acima de 720p e para converter áudio para MP3)

### Instalando o FFmpeg

- **Windows (winget)**:
  ```powershell
  winget install Gyan.FFmpeg
  ```
- **Windows (Chocolatey)**:
  ```powershell
  choco install ffmpeg
  ```
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
- **macOS (Homebrew)**:
  ```bash
  brew install ffmpeg
  ```

> **Dica:** Se o `ffmpeg` não estiver no `PATH` do sistema, copie `.env.example` para `.env` e defina o caminho na variável `FFMPEG_LOCATION`:
> ```env
> FFMPEG_LOCATION=C:\caminho\para\ffmpeg\bin
> ```

---

## Instalação e Execução

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/Reymiguelez/yt-downloader.git
   cd yt-downloader
   ```

2. **Crie e ative um ambiente virtual (recomendado):**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Linux / macOS
   source .venv/bin/activate
   ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Inicie a aplicação:**
   ```bash
   python main.py
   ```
   *(No Windows, você também pode dar duplo clique em `iniciar.bat` para subir o servidor e abrir o navegador automaticamente.)*

5. **Acesse no navegador:**
   ```text
   http://localhost:8765
   ```

---

## Como Usar

1. Cole o link do YouTube (vídeo normal, Short ou `youtu.be`) no campo de busca e clique em **Buscar**.
2. Confira os metadados carregados (miniatura, título, canal, duração, visualizações e tag **Shorts** / **Vídeo 16:9**).
3. Escolha a resolução desejada (`Melhor Qualidade`, `1080p60`, `720p`, ..., ou **Só Áudio MP3**).
4. Clique em **Baixar vídeo** e acompanhe o progresso em tempo real na seção **Downloads**.
5. Quando o status mudar para **Concluído**, clique em **Salvar arquivo** para baixar para a sua pasta padrão ou **Remover** para limpar do servidor.

---

## Referência da API

O backend também pode ser consumido diretamente via HTTP (documentação interativa disponível em `http://localhost:8765/docs`):

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/` | Retorna a interface web (`index.html`). |
| `GET` | `/api/health` | Verifica se o servidor está ativo (`{"status": "ok"}`). |
| `POST` | `/api/info` | Recebe `{"url": "..."}` e retorna metadados e resoluções disponíveis. |
| `POST` | `/api/download` | Inicia um *job* de download assíncrono e retorna `{"job_id": "..."}`. |
| `GET` | `/api/jobs` | Lista todos os *jobs* registrados na sessão atual. |
| `GET` | `/api/jobs/{job_id}` | Retorna status, progresso (`%`), velocidade, ETA e erros de um *job*. |
| `GET` | `/api/file/{job_id}` | Faz o download do arquivo final quando o *job* está com status `done`. |
| `DELETE` | `/api/file/{job_id}` | Remove o arquivo baixado do disco e marca o *job* como `deleted`. |

### Exemplo: consultar metadados

```bash
curl -X POST http://localhost:8765/api/info \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'
```

### Exemplo: iniciar download em 1080p

```bash
curl -X POST http://localhost:8765/api/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "height": 1080, "audio_only": false}'
```

---

## Testes

Para executar a suíte de testes unitários (com `yt-dlp` mockado, sem depender de conexão externa):

```bash
pip install pytest httpx
pytest -v
```

---

## Licença e Aviso Legal

Este projeto está licenciado sob a licença **MIT** — veja o arquivo [LICENSE](LICENSE) para mais detalhes.

> **Aviso:** Utilize esta ferramenta apenas para baixar conteúdos aos quais você possui direitos, permissão ou que estejam sob licenças que permitam o download, respeitando os Termos de Serviço da plataforma.

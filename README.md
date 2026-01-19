# ProDesktop Agent

**专业级桌面 AI Agent (POC)**

一个基于 Client-Server 分离架构的智能桌面自动化代理。

## Architecture

- **Client** (`client/`): Rust + Tauri 构建的跨平台原生客户端
- **Service** (`service/`): Dockerized Python 服务，作为 AI 推理大脑

## Quick Start

### 1. Start Service (Docker)

```bash
cd service
docker build -t pro-desktop-service .
docker run -p 8765:8765 pro-desktop-service
```

### 2. Start Client (Dev Mode)

```bash
cd client
pnpm install
pnpm tauri dev
```

## Protocol

See `proto/schema.json` for the communication protocol definition.

## Status

🚧 **POC Phase** - Basic connectivity only.

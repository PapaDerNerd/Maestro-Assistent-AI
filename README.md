# Maestro-Assistent-AI

A standalone, modular AI production assistant for planning and orchestrating music-video workflows with Maestro.

> **Status:** 0.2.0 · Offline project editor and read-only Maestro inspector. This repository is a new generation and does not modify or replace the existing `maestro-assistent` repository.

**Windows:** ZIP entpacken und START.bat doppelklicken. [Änderungen](CHANGELOG.md)

[Projektübergabe und Entwicklungsplan](docs/ENTWICKLUNGSPLAN.md)

[Desktop-App starten (Windows)](docs/DESKTOP.md) · [Operationskatalog und PowerShell-Anleitung](docs/LOCAL_MCP_SETUP.md#operationskatalog)

## Goals

- Plan music-video projects from a song, lyrics, characters, locations and visual direction.
- Coordinate Maestro through its supported local MCP interface.
- Use local Ollama models first, with optional interchangeable model providers.
- Keep project state, assets, jobs and workflow checkpoints persistent and recoverable.
- Make autonomous progress within explicit safety policies and approval gates.
- Support media analysis and editing through dedicated adapters (FFmpeg, optional Whisper).

## Design principles

1. **Local-first:** project data and media remain on the user's machine by default.
2. **Typed tools, not arbitrary commands:** the agent may only call explicitly registered and validated capabilities.
3. **Fail closed:** unknown Maestro state, missing capabilities or failed safety checks must block risky actions.
4. **Human approval for consequential actions:** rendering, destructive file operations, retakes that overwrite work, updates and external publishing require approval.
5. **Recoverable workflows:** long-running work is represented as persisted jobs and checkpoints.
6. **Modular monolith:** clear internal boundaries without premature distributed services.

## Planned architecture

```text
src/maestro_assistent_ai/
  domain/          Core project, shot, asset, approval and job models
  application/     Use cases and workflow orchestration
  agent/           Planner, tool registry, policies and checkpoints
  adapters/
    maestro_mcp/   Maestro MCP transport and typed capabilities
    llm/           Ollama and optional model providers
    media/         FFmpeg, audio/video analysis and optional Whisper
  storage/         SQLite metadata, migrations and backup handling
  api/             Local API and status/event delivery
  ui/              User interface
tests/
docs/
```

## Development status

The initial repository foundation is being established. The first implementation milestones are:

1. Define domain models, configuration and application boundaries.
2. Implement and contract-test the Maestro MCP adapter.
3. Add persistent SQLite project/job storage and resumable workflow checkpoints.
4. Migrate planning, prompts, characters and project workflows.
5. Add media processing, editing and export adapters.
6. Introduce the autonomous planner with strict tool policies and approval gates.

## Compatibility

The application is intended for Windows and a local Maestro/Pinokio installation. Exact Maestro MCP capabilities and version compatibility will be detected and validated at runtime rather than assumed.

## Security

- Bind the local service to loopback by default.
- Never expose credentials or private local paths through general status/configuration endpoints.
- Validate all tool arguments and file paths.
- Enforce request size limits and explicit approval policies.
- Treat prompts, imported project files and model output as untrusted input.

## License

No license has been selected yet. Until one is added, all rights are reserved by the repository owner.

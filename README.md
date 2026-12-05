# Dropbox Vision Bridge

A small FastAPI service that accepts a Dropbox image link, downloads the image in memory, and forwards it to the OpenAI API for visual analysis.

## Status

Initial repository setup. The application source and deployment configuration are not yet committed.

## Planned components

- FastAPI endpoint and lightweight Persian web interface
- Dropbox image download with redirect and content-type validation
- OpenAI Responses API image analysis
- Environment-based configuration for API credentials

## Security

Keep API keys in environment variables or deployment secrets. Do not commit `.env` files or temporary Dropbox download URLs.

## Important limitation

This service is independent of ChatGPT conversations. To use it from ChatGPT chats, it still needs to be deployed and exposed through a supported connector/MCP integration; uploading this repository alone does not connect it to ChatGPT.

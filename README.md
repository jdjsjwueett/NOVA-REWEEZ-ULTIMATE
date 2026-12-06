# NOVA REWEEZ

Windows GUI launcher for Minecraft Java.

## Features
- Catalog of Minecraft versions supported by Vanilla, Fabric, Forge, NeoForge and Quilt (including snapshots where the loader API provides them).
- Downloads game files and installs selected mod loader automatically.
- Launches the installed profile directly.
- Mod and resource-pack file manager.
- RAM and Java path settings.
- Basic Minecraft `options.txt` performance profiles.

## Build on GitHub
Push the repository contents to GitHub. The workflow in `.github/workflows/build.yml` builds a Windows EXE. Download it from the successful Actions run under Artifacts.

## Requirements / limitations
- Windows 10/11, internet for downloading game files, and a compatible Java runtime.
- The EXE does not bundle Minecraft or Java; game assets and libraries are downloaded on first install.
- Microsoft account authentication is not implemented. Offline username mode only works on servers that explicitly allow offline-mode.
- Loader availability depends on the upstream loader project and Minecraft version.
- FPS profiles adjust standard video options; they do not guarantee a fixed FPS increase and do not install third-party optimization mods automatically.
- This is an early community launcher project, not an official Mojang/Microsoft launcher.

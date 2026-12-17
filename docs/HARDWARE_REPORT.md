# Relatório de hardware

**Estado: NOT_STARTED — o diagnóstico ainda não foi executado no PC Windows do utilizador.**

Este ficheiro é gerado automaticamente por:

```powershell
.\language-studio.ps1 doctor
# ou diretamente
.\scripts\hardware-discovery.ps1
```

O script lê apenas informação local (CIM/WMI, registo para a VRAM real, `nvidia-smi` se existir,
versões de Python/Node/Git/Ollama/FFmpeg, dispositivos de áudio) e escreve também `reports/hardware.json`.
Não instala nem envia nada. O nome da máquina é guardado apenas como hash.

O script foi testado em PowerShell 7 num contentor Linux (sem GPU) durante o desenvolvimento; esses
resultados não descrevem o PC do utilizador e não foram guardados.

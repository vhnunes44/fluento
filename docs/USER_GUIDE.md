# Manual do utilizador (Marco 1)

1. Abrir o PowerShell na pasta do projeto e correr `.\language-studio.ps1 start`. O browser abre em http://127.0.0.1:8765.
2. Escolher idioma (com variante), nível e professor. Carregar em **Começar conversa**.
3. Escrever e **Enviar**, ou manter premido o botão do microfone (ou a barra de espaço com o botão focado) e largar para enviar.
4. **Conversa automática**: o microfone fica à escuta e envia quando deteta que acabou de falar. Não grava enquanto o professor fala.
5. **Interromper** pára a resposta; **Repetir** volta a tocar a última resposta; **Velocidade** ajusta a voz do professor.
6. Desmarcar **Mostrar transcrição** para treinar só a compreensão oral.
7. O painel **Estado dos modelos locais** mostra o que está instalado. Se a síntese de voz não estiver instalada, as respostas aparecem só em texto.
8. Terminar: botão **Terminar** e, no PowerShell, `.\language-studio.ps1 stop`.

Cópias de segurança: `.\language-studio.ps1 backup` (ficam em `data\backups`).

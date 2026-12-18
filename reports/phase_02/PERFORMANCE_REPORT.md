# Fase 2 — Local AI Engine

**Estado:** `VALIDATED` · 2026-12-18

Medido no PC alvo: i5-14600KF, 31,8 GB RAM, RTX 4070 SUPER 12 GB (perfil `balanced`), Windows 11,
Ollama 0.40.22, modelo `qwen3.5:9b-q4_K_M` (já carregado na GPU; `load_ms` ≈ 3 ms).
Comando: `.\language-studio.ps1 benchmark -Models qwen3.5:9b-q4_K_M` (2 execuções por idioma,
`max_tokens=120`, `temperature=0.3`). JSON bruto em `reports/benchmarks/` (não versionado).

| Idioma | TTFT mediana (ms) | tokens/s mediana | total mediana (ms) |
|---|---|---|---|
| es | 200,1 | 80,3 | 494,5 |
| en | 196,1 | 79,5 | 587,6 |
| fr | 193,8 | 80,1 | 444,9 |
| it | 197,2 | 80,3 | 447,6 |
| de | 191,5 | 81,7 | 389,3 |
| **Global (10 execuções)** | **195,1** | **80,3** | **453,3** |

Respostas (pedido A1 com erro típico, ex.: "yo tengo de Portugal"):

- es: "¡Hola! Es muy interesante que seas ingeniero y vengas de Portugal. ¿Te gusta tu nuevo trabajo en España?" / "¡Hola! Es muy interesante que seas ingeniero desde Portugal. ¿Cómo te llamas?"
- en: "Hello! It is very nice to meet you, and it sounds like your job as an engineer is interesting. What kind of engineering do you work in?" / "Hello! It is lovely to meet you, and it is impressive that you work as an engineer. How do you usually spend your free time?"
- fr: "Bonjour ! C'est très gentil de me présenter ainsi. Comment s'appelle votre prénom ?" / "Bonjour ! C'est très intéressant d'être ingénieur au Portugal. Comment s'appelle votre ville ?"
- it: "Benvenuto! È molto interessante che tu sia un ingegnere. Come ti chiami?" / "Benvenuto! È bello conoscere un ingegnere portoghese. Come ti chiami?"
- de: "Hallo! Das ist sehr interessant, dass Sie Ingenieur sind. Woher kommen Sie genau?" / "Hallo! Das ist sehr interessant. Wie heißt du?"

Leitura humana: idioma sempre correto, ≤2 frases e pergunta final em todas. Nenhuma corrige
explicitamente o erro do aluno; o francês tem frases pouco naturais ("Comment s'appelle votre
prénom ?") e o 2.º alemão muda de "Sie" para "du". A correção estruturada fica para a Fase 6.

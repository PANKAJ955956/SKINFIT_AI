# Copilot workflow

```mermaid
flowchart LR
  Request --> Ownership --> Permissions --> Supervisor
  Supervisor --> Safety
  Supervisor --> Profile
  Supervisor --> Capture
  Supervisor --> Reports
  Supervisor --> Retrieval
  Supervisor --> Ingredients
  Supervisor --> Routine
  Supervisor --> Wellness
  Supervisor --> Products
  Supervisor --> Progress
  Safety & Profile & Capture & Reports & Retrieval & Ingredients & Routine & Wellness & Products & Progress --> Gate
  Gate --> Answer
```

LangGraph compiles a typed state graph. The supervisor applies ordered multilingual patterns. Emergency and medical boundaries precede other intents. Short follow-ups can reuse the previous signed-in question locally. A 12-second deadline bounds graph waiting. Each response includes a route trace. The API persists signed-in exchanges and citations.

Graph nodes receive structured data or fixed functions. They cannot purchase, browse freely or change account settings. The profile node prompts for preferences. Quality gives capture guidance. The wellness node reads the latest permitted menu or directs the user to screening. Report, product and progress nodes summarize permitted account data. These are narrow handlers, with limited Hindi and Hinglish vocabulary. The graph does not perform autonomous clinical reasoning.

Optional Gemini and OpenAI calls use a server-side key and LLM_MODEL to select an excerpt index from multiple retrieved passages. Only an opted-in current question and reviewed text can leave the server. Prior-message follow-ups remain local. The adapter checks index bounds, logs token counts and falls back to the leading local passage on failure. English, Hindi and Hinglish educational answers come from reviewed text. There is no model-generated free-form advice.

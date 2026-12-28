# Free LLM Providers Guide

## 1. Mock (Zero Setup, Zero Cost)
```bash
python eval/run_suite.py --provider mock
```

## 2. Ollama (Local, No API Key)
```bash
ollama pull qwen2.5:7b-instruct
python eval/run_suite.py --provider ollama
```

## 3. OpenRouter Free Tier (Free API Key, 50 req/day)
```bash
set OPENROUTER_API_KEY=your_key_here
python eval/run_suite.py --provider openrouter --model prime-intellect/intellect-4:free
```

Other free tool-calling models:
- `google/gemma-4-31b-it:free`
- `nvidia/nemotron-3.5-super-vl:free`
- `z-ai/glm-5.3:free`
- `nvidia/nemotron-3-ultra-550b-a55b:free`

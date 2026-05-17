# 🍅 pomodoro-cli

Timer Pomodoro no terminal, feito em Python puro com interface `curses`.

## Uso

```bash
python3 pomodoro.py
```

### Opções

| Flag | Padrão | Descrição |
|------|--------|-----------|
| `--work N` | 25 | Minutos de foco |
| `--break N` | 5 | Pausa curta em minutos |
| `--long N` | 15 | Pausa longa em minutos |

```bash
# Exemplo: sessões de 50 min com pausa de 10
python3 pomodoro.py --work 50 --break 10
```

### Controles

| Tecla | Ação |
|-------|------|
| `q` | Sair |
| `s` | Pular fase atual |

## Requisitos

- Python 3.6+
- macOS (usa `afplay` para sons e `/System/Library/Sounds/`)

## Estatísticas

As sessões são salvas automaticamente em `.pomodoro_stats.json` na mesma pasta.

"""setup.bat: ask how to translate (remote API or local model) and write the answers to .env, so nobody edits the file."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNSET = ("", "sk-xxxxxxxxxxxxxxxx")  # the values .env.example ships with
PROVIDERS = {  # choice: (name, API base, default model); an empty base is asked for
    "1": ("DeepSeek", "https://api.deepseek.com/v1", "deepseek-chat"),
    "2": ("OpenRouter", "https://openrouter.ai/api/v1", "anthropic/claude-haiku-5.5"),
    "3": ("another OpenAI-compatible API", "", ""),
}
LOCAL_SERVERS = {  # choice: (name, default port, key the server expects, default model or "" to type it)
    "1": ("Ollama", "11434", "ollama", "qwen2.5:3b-instruct"),
    "2": ("LM Studio", "1234", "lm-studio", ""),
}
VISION = ("MVP_VISION_API_KEY", "OpenRouter API key, for guessing speakers on uploaded pages (optional)")


def get(text: str, name: str) -> str | None:
    line = re.search(rf"^{name}=(.*)$", text, re.M)
    return line[1].strip() if line else None


def put(text: str, name: str, value: str) -> str:
    line = re.search(rf"^{name}=.*$", text, re.M)
    if line:
        return text[:line.start()] + f"{name}={value}" + text[line.end():]
    return text.rstrip("\n") + f"\n{name}={value}\n"


def fill(env: Path, example: Path, ask=input, run=subprocess.run) -> None:
    """Asks only what is still unset, unless the user starts over (the old .env is kept as .env.old)."""
    def say(question: str, required: bool = False) -> str:
        try:
            return ask(question).strip().strip("\"'")
        except EOFError:
            if required:  # no input will ever come: asking again would loop forever
                raise SystemExit("\nNo input left to read. Run setup.bat again in a terminal.")
            return ""

    def choose(question: str, options: str) -> str:
        while (answer := say(question) or options[0]) not in options:
            pass
        return answer

    if env.exists() and choose("\n.env already exists.\n  1) keep it and ask only what is missing\n"
                               "  2) start over (the current file is renamed to .env.old)\nChoose 1 or 2 (Enter = 1): ",
                               "12") == "2":
        env.replace(env.with_name(".env.old"))
    text = (env if env.exists() else example).read_text(encoding="utf-8")

    if get(text, "MVP_TRANSLATOR") != "local" and (get(text, "MVP_API_KEY") or "") in UNSET:
        if choose("\nTranslate with:\n  1) a remote API (needs an API key)\n  2) a local model on this computer (Ollama or LM Studio)\n"
                  "Choose 1 or 2 (Enter = 1): ", "12") == "2":
            server, port, key, model = LOCAL_SERVERS[choose(
                "\nLocal model server:\n" + "".join(f"  {k}) {v[0]}\n" for k, v in LOCAL_SERVERS.items())
                + "Choose 1 or 2 (Enter = 1): ", "".join(LOCAL_SERVERS))]
            while not ((p := say(f"\n{server} port (Enter = {port}): ") or port).isdigit() and 0 < int(p) < 65536):
                pass
            while not (m := say(f"\nModel (Enter = {model}): " if model else
                                 f"\nModel name, as {server} shows it for the loaded model: ", True) or model):
                pass
            for name, value in (("MVP_TRANSLATOR", "local"), ("LOCALAI_LOCAL_BASE", f"http://127.0.0.1:{p}/v1"),
                                ("LOCALAI_LOCAL_KEY", key), ("LOCALAI_MODEL", m), ("MVP_API_KEY", "")):
                text = put(text, name, value)
            pull = [m]
            if choose(f"\nVision model for guessing speakers on uploaded pages:\n  1) skip, or use a remote one\n"
                      f"  2) a local one on {server}\nChoose 1 or 2 (Enter = 1): ", "12") == "2":
                v = say(f"\nVision model name (it must read images; Enter = {m}): ") or m
                for name, value in (("MVP_VISION_API_BASE", f"http://127.0.0.1:{p}/v1"),
                                    ("MVP_VISION_API_KEY", key), ("MVP_VISION_MODEL", v)):
                    text = put(text, name, value)
                pull += [v] if v != m else []
            if server == "Ollama":
                for x in pull:
                    if shutil.which("ollama"):
                        if (done := run(["ollama", "pull", x])) and done.returncode:
                            print(f"\nollama pull {x} failed (is Ollama running?). Run it yourself before start.bat.")
                    else:
                        print(f"\nInstall Ollama from https://ollama.com, then run: ollama pull {x}")
            else:
                print(f"\nIn LM Studio, load {' and '.join(pull)} with context length 16384 or more"
                      f" and start the server on port {p} before start.bat.")
        else:
            name, base, model = PROVIDERS[choose(
                "\nProvider:\n" + "".join(f"  {k}) {v[0]}\n" for k, v in PROVIDERS.items()) + "Choose 1-3 (Enter = 1): ",
                "".join(PROVIDERS))]
            while not base:
                base = say("\nAPI base URL (for example https://api.example.com/v1): ", True)
            while not (model := say(f"\nModel (Enter = {model}): " if model else "\nModel name: ", True) or model):
                pass
            key = say(f"\n{name} API key\nPaste it and press Enter (Enter alone skips): ")
            text = put(put(put(text, "MVP_API_BASE", base), "MVP_API_MODEL", model), "MVP_API_KEY", key)
            if name == "OpenRouter":
                slow = choose("\nModel reasoning:\n  1) off: about 3x faster per page\n"
                              "  2) on: slightly better address terms\nChoose 1 or 2 (Enter = 1): ", "12") == "2"
                text = put(text, "MVP_API_REASONING", "on" if slow else "off")
                if key and (get(text, VISION[0]) or "") in UNSET:
                    text = put(text, VISION[0], key)  # the same OpenRouter key reads the pages

    if (get(text, VISION[0]) or "") in UNSET:
        key = say(f"\n{VISION[1]}\nPaste it and press Enter (Enter alone skips): ")
        if key:
            text = put(text, VISION[0], key)
    if get(text, "INPAINT_DEVICE") is None:  # also sets OCR_DEVICE (redraw/server/src/ocr.ts)
        gpu = choose("\nRead and erase text on uploaded pages with:\n  1) the CPU\n"
                     "  2) a separate graphics card (DirectML; OCR about 3x faster)\nChoose 1 or 2 (Enter = 1): ", "12")
        text = put(text, "INPAINT_DEVICE", "dml" if gpu == "2" else "cpu")
    env.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    fill(ROOT / ".env", ROOT / ".env.example")

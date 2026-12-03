import os

import pytest

from scripts.setup_env import ROOT, fill
from src.localai.config import load_dotenv

EXAMPLE = ROOT / ".env.example"


def answers(*xs):
    it = iter(xs)
    return lambda _: next(it)


def test_remote_deepseek_then_rerun_asks_only_what_is_unset(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    # remote, DeepSeek, default model, key pasted with quotes, vision skipped
    fill(env, EXAMPLE, answers("1", "1", "", ' "sk-real" ', "", ""))
    text = env.read_text(encoding="utf-8")
    assert "\nMVP_API_KEY=sk-real\n" in text and "\nMVP_VISION_API_KEY=\n" in text
    assert "\nMVP_API_BASE=https://api.deepseek.com/v1\n" in text and "\nMVP_API_MODEL=deepseek-chat\n" in text

    asked = []
    fill(env, EXAMPLE, lambda q: asked.append(q) or ("1" if len(asked) == 1 else "or-key"))  # keep .env
    assert len(asked) == 2 and "OpenRouter" in asked[1]

    for name in ("MVP_API_KEY", "MVP_VISION_API_KEY"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    load_dotenv(env)
    assert (os.environ["MVP_API_KEY"], os.environ["MVP_VISION_API_KEY"]) == ("sk-real", "or-key")


def test_openrouter_sets_reasoning_and_reuses_the_key_for_vision(tmp_path):
    env = tmp_path / ".env"
    fill(env, EXAMPLE, answers("1", "x", "2", "", "or-key", "2", "2"))  # "x" is not a choice: asked again
    text = env.read_text(encoding="utf-8")
    for line in ("MVP_API_BASE=https://openrouter.ai/api/v1", "MVP_API_KEY=or-key",
                 "MVP_API_REASONING=on", "MVP_VISION_API_KEY=or-key", "INPAINT_DEVICE=dml"):
        assert f"\n{line}\n" in text


def test_local_ollama_writes_port_and_model_and_pulls_it(tmp_path, monkeypatch):
    env, pulled = tmp_path / ".env", []
    monkeypatch.setattr("scripts.setup_env.shutil.which", lambda _: "ollama")
    fill(env, EXAMPLE, answers("2", "1", "", "qwen2.5:7b-instruct", "", "", ""), run=pulled.append)  # no local vision, CPU
    text = env.read_text(encoding="utf-8")
    for line in ("MVP_TRANSLATOR=local", "LOCALAI_LOCAL_BASE=http://127.0.0.1:11434/v1",
                 "LOCALAI_MODEL=qwen2.5:7b-instruct",
                 "MVP_API_KEY=", "INPAINT_DEVICE=cpu"):  # no fake key: the gateway keeps the local answer instead of a failing fallback
        assert f"\n{line}\n" in text
    assert pulled == [["ollama", "pull", "qwen2.5:7b-instruct"]]
    fill(env, EXAMPLE, answers("", ""), run=pulled.append)  # rerun, keep .env: only the vision key is asked
    assert len(pulled) == 1


def test_local_lm_studio_needs_a_valid_port_and_a_model_name(tmp_path):
    env = tmp_path / ".env"
    # bad port, then 5000; empty model name asked again
    fill(env, EXAMPLE, answers("2", "2", "99999", "5000", "", "qwen2.5-3b-instruct", "", "", ""), run=None)
    text = env.read_text(encoding="utf-8")
    for line in ("LOCALAI_LOCAL_BASE=http://127.0.0.1:5000/v1", "LOCALAI_LOCAL_KEY=lm-studio",
                 "LOCALAI_MODEL=qwen2.5-3b-instruct"):
        assert f"\n{line}\n" in text


def test_eof_on_a_required_answer_exits_and_failed_pull_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("scripts.setup_env.shutil.which", lambda _: "ollama")
    it = iter(["2", "2", "", ""])  # local, LM Studio, default port, then the model name hits EOF

    def ask(_):
        try:
            return next(it)
        except StopIteration:
            raise EOFError
    with pytest.raises(SystemExit):
        fill(tmp_path / ".env", EXAMPLE, ask, run=None)
    fill(tmp_path / ".env2", EXAMPLE, answers("2", "1", "", "m", "", "", ""),
         run=lambda cmd: type("R", (), {"returncode": 1})())
    assert "ollama pull m failed" in capsys.readouterr().out


def test_local_vision_model_uses_the_same_server_and_is_pulled(tmp_path, monkeypatch):
    env, pulled = tmp_path / ".env", []
    monkeypatch.setattr("scripts.setup_env.shutil.which", lambda _: "ollama")
    fill(env, EXAMPLE, answers("2", "1", "", "qwen2.5:3b-instruct", "2", "qwen2.5vl:3b", ""), run=pulled.append)
    text = env.read_text(encoding="utf-8")
    for line in ("MVP_VISION_API_BASE=http://127.0.0.1:11434/v1", "MVP_VISION_API_KEY=ollama",
                 "MVP_VISION_MODEL=qwen2.5vl:3b"):
        assert f"\n{line}\n" in text
    assert pulled == [["ollama", "pull", "qwen2.5:3b-instruct"], ["ollama", "pull", "qwen2.5vl:3b"]]
    # LM Studio, Enter reuses the translation model (a VL model can do both); the remote vision key is not asked
    fill(env, EXAMPLE, answers("2", "2", "2", "", "qwen/qwen3-vl-4b", "2", "", ""), run=None)
    assert "\nMVP_VISION_MODEL=qwen/qwen3-vl-4b\n" in env.read_text(encoding="utf-8")


def test_start_over_renames_the_old_env(tmp_path):
    env = tmp_path / ".env"
    env.write_text("MVP_API_KEY=sk-old\n", encoding="utf-8")
    fill(env, EXAMPLE, answers("2", "1", "1", "", "sk-new", "", ""))
    assert (tmp_path / ".env.old").read_text(encoding="utf-8") == "MVP_API_KEY=sk-old\n"
    assert "\nMVP_API_KEY=sk-new\n" in env.read_text(encoding="utf-8")

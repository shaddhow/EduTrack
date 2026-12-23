"""EduTrack Embedded Offline Generative LLM Engine.

Directly drives standalone llama-cli binary with local GGUF models:
- 100% On-Device AVX2 multithreaded CPU inference (AMD Ryzen 12-thread optimized)
- Zero external software dependencies (Self-contained in d:/EduTrack/bin and d:/EduTrack/models)
- Generates intelligent, real-time responses for ANY coding, theory, or academic query
"""

from __future__ import annotations

import atexit
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Mapping, Sequence


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _resolve_root_dir() -> Path:
    """Locate the directory containing bin/ and models/ in both dev and frozen EXE modes."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.extend([exe_dir, exe_dir.parent, exe_dir.parent.parent])
    candidates.append(Path(__file__).resolve().parent.parent)
    for cand in candidates:
        if (cand / "bin").exists() and (cand / "models").exists():
            return cand
    return candidates[0]


class EmbeddedOfflineLLM:
    """Self-contained on-device generative LLM runner for EduTrack."""

    _instance: EmbeddedOfflineLLM | None = None

    def __init__(self) -> None:
        self.root_dir = _resolve_root_dir()
        self.bin_dir = self.root_dir / "bin"
        self.models_dir = self.root_dir / "models"
        self.cli_exe = self.bin_dir / "llama-cli.exe"
        self.server_exe = self.bin_dir / "llama-server.exe"
        self.qwen_model = self.models_dir / "qwen2.5-3b-instruct-q4_k_m.gguf"
        self.llama_model = self.models_dir / "llama-3.2-1b-instruct-q4_k_m.gguf"
        self._server_proc: subprocess.Popen[bytes] | None = None
        self._server_port: int | None = None
        self._server_lock = threading.Lock()
        self._warmup_started = False
        atexit.register(self.shutdown)

    @classmethod
    def get_instance(cls) -> EmbeddedOfflineLLM:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def is_available(self) -> bool:
        """Check if a runner binary (server or cli) and GGUF model exist and are ready."""
        if not self.server_exe.exists() and not self.cli_exe.exists():
            return False
        model = self.get_model_path()
        return model is not None and model.exists() and os.path.getsize(model) > 50 * 1024 * 1024

    def shutdown(self) -> None:
        """Terminate the background llama-server process if running."""
        proc = self._server_proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._server_proc = None
        self._server_port = None

    def warmup(self) -> None:
        """Pre-load the GGUF model in a background llama-server thread."""
        if self._warmup_started or not self.server_exe.exists() or not self.get_model_path():
            return
        self._warmup_started = True
        threading.Thread(target=self._ensure_server, daemon=True).start()

    def _ensure_server(self) -> int | None:
        """Start persistent llama-server.exe if not already running; return port."""
        model_path = self.get_model_path()
        if not model_path or not self.server_exe.exists():
            return None

        with self._server_lock:
            if self._server_proc is not None and self._server_proc.poll() is None and self._server_port:
                return self._server_port

            port = _find_free_port()
            threads = min(10, max(4, (os.cpu_count() or 8) - 2))
            cmd = [
                str(self.server_exe),
                "-m", str(model_path),
                "--host", "127.0.0.1",
                "--port", str(port),
                "-c", "2048",
                "-t", str(threads),
                "-fa", "on",
                "--no-webui",
                "--cache-prompt",
            ]
            env = os.environ.copy()
            env["PATH"] = str(self.bin_dir) + os.pathsep + env.get("PATH", "")
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(self.bin_dir),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                )
            except Exception:
                return None

            deadline = time.time() + 25.0
            health_url = f"http://127.0.0.1:{port}/health"
            while time.time() < deadline:
                if proc.poll() is not None:
                    return None
                try:
                    with urllib.request.urlopen(health_url, timeout=1.0) as resp:
                        if resp.status == 200:
                            self._server_proc = proc
                            self._server_port = port
                            return port
                except Exception:
                    time.sleep(0.25)

            try:
                proc.terminate()
            except Exception:
                pass
            return None

    def _generate_via_server(
        self,
        prompt: str,
        system_instruction: str,
        max_tokens: int,
        temperature: float,
    ) -> str | None:
        port = self._ensure_server()
        if not port:
            return None
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = json.dumps({
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "repeat_penalty": 1.2,
            "stream": False,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = data["choices"][0]["message"]["content"]
                return self._clean_output(content)
        except Exception:
            return None

    def get_model_path(self) -> Path | None:
        """Prefers high-IQ multilingual Qwen 2.5 3B; gracefully falls back to Llama 3.2 1B."""
        if self.qwen_model.exists() and os.path.getsize(self.qwen_model) > 500 * 1024 * 1024:
            return self.qwen_model
        if self.llama_model.exists() and os.path.getsize(self.llama_model) > 500 * 1024 * 1024:
            return self.llama_model
        ggufs = sorted(list(self.models_dir.glob("*.gguf")), key=lambda p: os.path.getsize(p), reverse=True)
        if ggufs and os.path.getsize(ggufs[0]) > 50 * 1024 * 1024:
            return ggufs[0]
        return None

    @staticmethod
    def _clean_output(parsed: str) -> str | None:
        for token in ("<|eot_id|>", "<|end_of_text|>", "<|start_header_id|>", "<|begin_of_text|>", "<|im_end|>"):
            parsed = parsed.replace(token, "")
        clean_text = parsed.strip()
        if len(clean_text) <= 5:
            return None
        raw_lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
        if len(raw_lines) >= 4:
            unique_lines = set(raw_lines)
            if len(unique_lines) / len(raw_lines) < 0.55:
                return None
        return clean_text

    def generate(
        self,
        prompt: str,
        system_instruction: str = "",
        max_tokens: int = 240,
        temperature: float = 0.7,
        threads: int = 8
    ) -> str | None:
        """Run on-device inference via persistent llama-server (fast), falling back to llama-cli."""
        if self.server_exe.exists():
            server_out = self._generate_via_server(prompt, system_instruction, max_tokens, temperature)
            if server_out:
                return server_out

        model_path = self.get_model_path()
        if not model_path or not self.cli_exe.exists():
            return None

        cmd = [
            str(self.cli_exe),
            "-m", str(model_path),
            "-p", prompt,
            "-n", str(max_tokens),
            "--temp", str(temperature),
            "--repeat-penalty", "1.25",
            "--repeat-last-n", "128",
            "-t", str(threads),
            "-st",
            "--no-display-prompt",
        ]

        # Model-specific chat templates
        m_name = model_path.name.lower()
        if "qwen" in m_name:
            cmd.extend(["--chat-template", "chatml"])
        elif "llama" in m_name:
            cmd.extend(["--chat-template", "llama3"])

        if system_instruction:
            cmd.extend(["-sys", system_instruction])

        env = os.environ.copy()
        env["PATH"] = str(self.bin_dir) + os.pathsep + env.get("PATH", "")

        try:
            res = subprocess.run(
                cmd,
                cwd=str(self.bin_dir),
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=45,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )

            raw_output = res.stdout.strip()
            if not raw_output:
                return None

            lines = raw_output.splitlines()
            content_lines = []
            capturing = False

            for line in lines:
                if line.startswith("> "):
                    capturing = True
                    continue
                if capturing:
                    if line.startswith("[ Prompt:") or line.strip() == "Exiting...":
                        break
                    content_lines.append(line)

            parsed = "\n".join(content_lines).strip()
            if not parsed:
                # Fallback: strip header keywords
                filtered = [
                    l for l in lines
                    if not any(l.startswith(k) for k in (
                        "Loading model", "build", "model", "ftype", "modalities",
                        "available commands", "/exit", "/regen", "/clear", "/read", "/glob",
                        "[ Prompt:", "Exiting", "▄", "█", "using custom system prompt"
                    ))
                ]
                parsed = "\n".join(filtered).strip()

            return self._clean_output(parsed)

        except Exception:
            return None

import typer
from typing import Optional
from rich.console import Console
from pathlib import Path
from .pipeline import run_pipeline
from .config import Config
from .utils.env_store import set_env_key, get_env_key

app = typer.Typer(add_completion=False)
console = Console()


@app.command()
def configure(
    api_key: Optional[str] = typer.Option(None, "--api-key", prompt=True, hide_input=True, confirmation_prompt=True, help="OpenAI API key to save to .env"),
    env_path: Optional[str] = typer.Option(None, help="Path to .env (default: project root .env)"),
):
    """Configure and save credentials/settings to .env."""
    env_file = Path(env_path) if env_path else Path(".env")
    env_file.parent.mkdir(parents=True, exist_ok=True)
    set_env_key(env_file, "OPENAI_API_KEY", api_key or "")
    console.print(f"Saved OPENAI_API_KEY to {env_file}")


@app.command()
def process(
    input_path_or_url: str = typer.Argument(..., help="Local file path or video URL (YouTube/direct)"),
    target_language: Optional[str] = typer.Option(None, "-t", "--target-language", help="Target language code (e.g., th, en)"),
    tts_engine: Optional[str] = typer.Option(None, help="TTS engine: edge (default) or openai"),
    diarization: bool = typer.Option(False, "--diarization/--no-diarization", help="Enable speaker diarization (optional)"),
    keep_music: bool = typer.Option(False, help="Try to keep/mix original music (basic in MVP)"),
    output: Optional[str] = typer.Option(None, "--output", help="Explicit output video path"),
    api_key: Optional[str] = typer.Option(None, "--api-key", help="OpenAI API key for this run (overrides env)"),
    save_api_key: bool = typer.Option(False, "--save-api-key", help="Save provided --api-key into .env for future runs"),
):
    """Translate a video file/URL and render new voiceover while keeping timestamps."""
    cfg = Config.load()
    if target_language:
        cfg.target_language = target_language
    if tts_engine:
        cfg.tts_engine = tts_engine
    cfg.enable_diarization = diarization
    cfg.keep_music = keep_music
    if output:
        cfg.output_path = output

    if api_key:
        cfg.openai_api_key = api_key
        if save_api_key:
            set_env_key(Path(".env"), "OPENAI_API_KEY", api_key)
            console.print("Saved OPENAI_API_KEY to .env")

    run_pipeline(input_path_or_url, cfg)


def main():
    typer.run(process) 
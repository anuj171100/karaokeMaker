import stable_whisper


def force_align_audio(audio_path, lyrics_text, language="hi"):
    """Uses stable-ts to force the text onto the audio track."""
    print("⏳ Loading stable-ts 'base' model...")
    model = stable_whisper.load_model("base")

    print("🎙️ Forcing alignment... (This maps your exact text to the audio)")
    result = model.align(audio_path, lyrics_text, language=language)

    return result

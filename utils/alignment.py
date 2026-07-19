try:
    import stable_whisper
except ImportError:
    print("stable-ts is not installed. Please install it using `pip install stable-ts`")
    exit(1)


def force_align_audio(audio_path, lyrics_text=None, language="hi"):
    """Transcribe audio, or force-align when lyrics_text is provided."""
    print("⏳ Loading stable-ts model...")
    model = stable_whisper.load_model("base")

    if lyrics_text:
        print("🎙️ Forcing alignment... (This maps your exact text to the audio)")
        return model.align(audio_path, lyrics_text, language=language)

    print("🎙️ Transcribing audio...")
    return model.transcribe(audio_path, language=language, word_timestamps=True)


if __name__ == "__main__":
    audio_path = "/Users/vanshaj/work/karaokeMaker/resources/songs/DEEWANIYAT Title Track - Ek Deewane Ki Deewaniyat ｜ Harshvardhan Sonam ｜ Vishal ,KaushikGuddu,Kunaal.webm"
    lyrics_text = "हर्षवर्धन सोनम विशल, गुडडू, कुनाल"
    language = "hi"
    result = force_align_audio(audio_path, lyrics_text, language)
    print(result)
"""Audio maker package for KaraokeMaker."""

__all__ = ["cached_stem_paths", "separate_audio", "validate_stems"]


def __getattr__(name: str):
    if name in __all__:
        from audio import separator

        return getattr(separator, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

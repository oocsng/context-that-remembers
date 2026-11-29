"""Tier 2 keeps a vision model's proposed speaker apart from an annotation."""
from src.data_model import Bubble
from src.tiers.t2_speaker import assign_speakers


def test_vision_source_passes_through():
    b = Bubble("b1", 0, 0, 10, 10, "x", speaker="A", speaker_source="vision", speaker_confidence=0.75)
    [a] = assign_speakers([b])
    assert (a.source, a.confidence) == ("vision", 0.75)


def test_annotation_source_unchanged():
    [a] = assign_speakers([Bubble("b1", 0, 0, 10, 10, "x", speaker="A")])
    assert (a.source, a.confidence) == ("annotation", 1.0)


def test_upload_bubble_without_a_speaker_gets_no_guess():
    b = Bubble("b1", 0, 0, 10, 10, "x", speaker_source="upload", bubble_type="speech")
    [a] = assign_speakers([b])
    assert (a.speaker, a.confidence, a.source) == (None, 0.0, "none")


def test_annotation_bubble_without_a_speaker_still_guesses_narrator():
    [a] = assign_speakers([Bubble("b1", 0, 0, 10, 10, "x", bubble_type="speech")])
    assert (a.speaker, a.confidence, a.source) == ("narrator", 0.3, "heuristic")


def test_upload_narration_after_a_known_speaker_is_still_narrator():
    spoken = Bubble("b1", 0, 0, 10, 10, "x", speaker="A", speaker_source="vision")
    caption = Bubble("b2", 0, 0, 10, 10, "x", speaker_source="upload", bubble_type="narration")
    a = assign_speakers([spoken, caption])[1]
    assert (a.speaker, a.confidence, a.source) == ("narrator", 0.3, "heuristic")


def test_upload_narration_is_still_told_to_the_translator_as_narrator():
    b = Bubble("b1", 0, 0, 10, 10, "x", speaker_source="upload", bubble_type="narration")
    [a] = assign_speakers([b])
    assert (a.speaker, a.source) == ("narrator", "heuristic")

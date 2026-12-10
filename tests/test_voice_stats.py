from app.services.voice import speech_stats

def test_filler_count_and_speaking_pace():
    result = speech_stats("Um, I would basically use SQL, like a join.", 6)
    assert result["filler_count"] == 3
    assert result["word_count"] == 9
    assert result["words_per_minute"] == 90

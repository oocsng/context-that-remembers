"""A pause that opens a Japanese line goes after the first phrase in Vietnamese."""
import pytest

from src.mt.delivery import pause_after_phrase


@pytest.mark.parametrize("vi, want", [
    ("...Được thôi!", "Được thôi...!"),           # ・・・いいわ！
    ("...Yuki?", "Yuki...?"),
    ("...Rõ.", "Rõ..."),                           # a full stop becomes the pause
    ("...Nhưng mà", "Nhưng mà..."),
    ("……Chịu rồi", "Chịu rồi……"),                  # the same dots, as many of them
    ("・・・Ý cậu\nlà sao?\nNghe đáng sợ ghê", "Ý cậu\nlà sao...?\nNghe đáng sợ ghê"),
    ("・・・Được rồi\nVậy về đi", "Được rồi...\nVậy về đi"),  # a capital on the next line: a new sentence
    ("…Tớ cũng đoán\nlà thế rồi", "Tớ cũng đoán\nlà thế rồi…"),
    ("...Ừ thì, chắc là may thật.", "Ừ thì... chắc là may thật."),
    ("...Không có gì đâu!!", "Không có gì đâu...!!"),
    ("... Gì thế ", "Gì thế... "),
    ("...Còn 1.5 giây!", "Còn 1.5 giây...!"),
])
def test_moves_the_pause_after_the_first_phrase(vi, want):
    assert pause_after_phrase(vi) == want


@pytest.mark.parametrize("vi", [
    "...",                          # silence
    "...!? Trượt rồi!!",            # the pause runs into !?
    "......\nĐúng là kẻ lạnh nhạt mà",  # a beat of its own on its own line
    "...mà",                        # lowercase: the sentence goes on from the balloon before
    "...tôi cảm thấy có thể làm được rồi...",
    "...Tớ... xin lỗi",             # two pauses would merge into one
    "...Đúng thế thật——",           # a drawn-out sound ends the phrase
    "Được thôi...!",
    "“...Được”",
    "",
])
def test_leaves_the_rest(vi):
    assert pause_after_phrase(vi) == vi


def test_the_reader_gets_the_moved_pause_and_the_model_its_own_words():
    """The next pages must ask the model the same thing as before the rule, or every cached answer is lost."""
    from src.chapter import ChapterRunner
    from src.data_model import TranslationResult

    class PauseFirst:
        name = "pause-first"

        def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
            return [TranslationResult(bubble_id=b, vi_c1="...Được thôi!", vi_c0="", chosen_pronouns=None, source="api")
                    for b in order]

    runner = ChapterRunner("dataset/demo_flashback/annotations.json", "dataset", translator=PauseFirst())
    seq = runner.sequence
    first = runner.process_page(seq[0])
    assert first.translations and {t.vi_c1 for t in first.translations} == {"Được thôi...!"}
    second = runner.process_page(seq[1])
    assert second.context_pack.buffer_recent
    assert all(line.endswith("...Được thôi!") for line in second.context_pack.buffer_recent)

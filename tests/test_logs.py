from pipeline_doctor import logs


def test_timestamps_are_stripped_and_lines_numbered_from_one():
    parsed = logs.parse("2026-12-01T14:00:00.0000000Z first\n2026-12-01T14:00:00.1370000Z second")
    assert [(line.number, line.text) for line in parsed] == [(1, "first"), (2, "second")]


def test_lines_without_timestamps_are_kept_as_is():
    assert logs.parse("plain line")[0].text == "plain line"


def test_tail_window_keeps_the_end():
    lines = logs.parse("\n".join(str(i) for i in range(1000)))
    window = logs.tail_window(lines, max_lines=10)
    assert window[0].number == 991 and window[-1].text == "999"

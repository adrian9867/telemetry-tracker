from src.launcher import CHECK_EVERY, RETRY_AFTER, should_check

NOW = 100_000.0
DUE = NOW - CHECK_EVERY


def test_checks_when_active_and_due():
    assert should_check(NOW, DUE, False, None, True)


def test_waits_between_checks():
    assert not should_check(NOW, DUE + 1, False, None, True)


def test_not_while_popup_open():
    assert not should_check(NOW, DUE, True, None, True)


def test_not_when_idle_or_locked():
    assert not should_check(NOW, DUE, False, None, False)


def test_backs_off_after_closing():
    assert not should_check(NOW, DUE, False, NOW - RETRY_AFTER + 1, True)
    assert should_check(NOW, DUE, False, NOW - RETRY_AFTER, True)
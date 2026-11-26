from server import alerts


def test_registration_alerts_once_per_application():
    new = {"status": "applied", "uni": "University of Derby"}
    subject, text = alerts.registration_message("scholarships/derby", {"status": "doing"}, new)
    assert "University of Derby" in subject and "دو استاد ایرانی" in text
    assert alerts.registration_message("scholarships/derby", None, new)
    assert alerts.registration_message("scholarships/derby", new, {**new, "note": "x"}) is None


def test_other_writes_do_not_alert():
    assert alerts.registration_message("scholarships/derby", None, {"status": "doing"}) is None
    assert alerts.registration_message("tasks/t1", None, {"status": "applied"}) is None

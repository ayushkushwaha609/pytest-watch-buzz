def login(username, password):
    return username == "ayush" and password == "secret"


def test_login():
    # Deliberately wrong password. Change it to "secret" to make this pass.
    assert login("ayush", "wrong")

from thermostat import Thermostat


def test_heating_starts_just_below_the_target():
    assert Thermostat(20).update(19.7) is True

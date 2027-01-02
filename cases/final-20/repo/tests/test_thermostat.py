from thermostat import Thermostat


def test_cold_room_is_heated():
    assert Thermostat(20).update(17) is True


def test_warm_room_is_not_heated():
    assert Thermostat(20).update(22) is False


def test_heating_stops_at_the_target():
    thermostat = Thermostat(20)
    thermostat.update(17)
    assert thermostat.update(20) is False

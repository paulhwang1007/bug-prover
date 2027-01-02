"""Controls the heating in one room. Temperatures are in degrees Celsius."""

MARGIN = 0.5


class Thermostat:
    """Keeps a room close to a target temperature."""

    def __init__(self, target):
        self.target = target
        self.heating = False

    def update(self, temperature):
        """Take a new room temperature and return True if the heating is on."""
        if temperature >= self.target:
            self.heating = False
        elif temperature < self.target - MARGIN:
            self.heating = True
        return self.heating

"""Settings for talking to the payment provider."""

# How many times a payment is tried again before we give up.
MAX_RETRIES = 8

# The provider forgets a payment that is not retried within 30 seconds, so a
# wait is never longer than this.
LONGEST_WAIT = 30
